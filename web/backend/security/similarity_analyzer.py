#!/usr/bin/env python3
"""
Similarity Analyzer - Detect duplicate/similar CTF submissions
Generates cluster maps and similarity matrices
"""

import hashlib
import json
import difflib
from pathlib import Path
from typing import List, Dict, Tuple
import sqlite3


class SimilarityAnalyzer:
    """Analyze similarity between CTF submissions"""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def get_submissions(self, challenge: str) -> List[Dict]:
        """Get all submissions for a challenge"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        c.execute('''
            SELECT s.id, s.team_id, s.filename, s.file_hash, t.name as team_name
            FROM submissions s
            JOIN teams t ON s.team_id = t.id
            WHERE s.challenge = ? AND s.graded = 1
            ORDER BY s.submitted_at
        ''', (challenge,))

        rows = c.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def detect_exact_duplicates(self, challenge: str) -> List[Dict]:
        """Detect exact file hash matches"""
        submissions = self.get_submissions(challenge)
        duplicates = []
        hash_map = {}

        for sub in submissions:
            file_hash = sub['file_hash']
            if file_hash in hash_map:
                duplicates.append({
                    'type': 'exact_match',
                    'similarity': 1.0,
                    'submission_1': {
                        'id': hash_map[file_hash]['id'],
                        'team': hash_map[file_hash]['team_name'],
                        'filename': hash_map[file_hash]['filename']
                    },
                    'submission_2': {
                        'id': sub['id'],
                        'team': sub['team_name'],
                        'filename': sub['filename']
                    }
                })
            else:
                hash_map[file_hash] = sub

        return duplicates

    def compute_text_similarity(self, file1: Path, file2: Path) -> float:
        """Compute similarity between two text files"""
        try:
            with open(file1, 'r', encoding='utf-8', errors='ignore') as f1:
                text1 = f1.read()
            with open(file2, 'r', encoding='utf-8', errors='ignore') as f2:
                text2 = f2.read()

            # Use SequenceMatcher for similarity
            matcher = difflib.SequenceMatcher(None, text1, text2)
            return matcher.ratio()

        except Exception as e:
            print(f"Error computing similarity: {e}")
            return 0.0

    def detect_similar_submissions(self, challenge: str, threshold: float = 0.85,
                                   upload_folder: Path = None) -> List[Dict]:
        """Detect similar submissions above threshold"""
        submissions = self.get_submissions(challenge)
        similar_pairs = []

        # First check exact duplicates
        exact_dupes = self.detect_exact_duplicates(challenge)
        similar_pairs.extend(exact_dupes)

        # If upload folder provided, do content comparison
        if upload_folder:
            for i, sub1 in enumerate(submissions):
                for sub2 in submissions[i+1:]:
                    # Skip if already found as exact match
                    if sub1['file_hash'] == sub2['file_hash']:
                        continue

                    file1 = upload_folder / sub1['filename']
                    file2 = upload_folder / sub2['filename']

                    if file1.exists() and file2.exists():
                        similarity = self.compute_text_similarity(file1, file2)

                        if similarity >= threshold:
                            similar_pairs.append({
                                'type': 'similar_content',
                                'similarity': similarity,
                                'submission_1': {
                                    'id': sub1['id'],
                                    'team': sub1['team_name'],
                                    'filename': sub1['filename']
                                },
                                'submission_2': {
                                    'id': sub2['id'],
                                    'team': sub2['team_name'],
                                    'filename': sub2['filename']
                                }
                            })

        return similar_pairs

    def generate_similarity_matrix(self, challenge: str, upload_folder: Path) -> Dict:
        """Generate full similarity matrix for all submissions"""
        submissions = self.get_submissions(challenge)
        n = len(submissions)

        # Initialize matrix
        matrix = [[0.0 for _ in range(n)] for _ in range(n)]

        # Compute pairwise similarities
        for i, sub1 in enumerate(submissions):
            matrix[i][i] = 1.0  # Self-similarity

            for j, sub2 in enumerate(submissions[i+1:], start=i+1):
                if sub1['file_hash'] == sub2['file_hash']:
                    similarity = 1.0
                else:
                    file1 = upload_folder / sub1['filename']
                    file2 = upload_folder / sub2['filename']

                    if file1.exists() and file2.exists():
                        similarity = self.compute_text_similarity(file1, file2)
                    else:
                        similarity = 0.0

                matrix[i][j] = similarity
                matrix[j][i] = similarity  # Symmetric

        return {
            'challenge': challenge,
            'teams': [sub['team_name'] for sub in submissions],
            'submission_ids': [sub['id'] for sub in submissions],
            'matrix': matrix
        }

    def generate_cluster_map_html(self, matrix_data: Dict) -> str:
        """Generate HTML visualization of similarity matrix"""
        teams = matrix_data['teams']
        matrix = matrix_data['matrix']
        n = len(teams)

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Similarity Cluster Map - {matrix_data['challenge'].upper()}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            text-align: center;
            color: #333;
        }}
        .matrix {{
            display: grid;
            grid-template-columns: 150px repeat({n}, 40px);
            gap: 2px;
            margin: 20px 0;
        }}
        .cell {{
            padding: 8px;
            text-align: center;
            font-size: 11px;
            border: 1px solid #ddd;
        }}
        .header {{
            font-weight: bold;
            background: #2563eb;
            color: white;
        }}
        .team-name {{
            text-align: left;
            background: #f3f4f6;
            font-weight: bold;
        }}
        .legend {{
            margin: 20px 0;
            padding: 15px;
            background: #f9fafb;
            border-radius: 6px;
        }}
        .legend-item {{
            display: inline-block;
            margin-right: 20px;
        }}
        .color-box {{
            display: inline-block;
            width: 20px;
            height: 20px;
            vertical-align: middle;
            margin-right: 5px;
            border: 1px solid #ccc;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Similarity Cluster Map: {matrix_data['challenge'].upper()}</h1>

        <div class="legend">
            <strong>Similarity Scale:</strong>
            <div class="legend-item">
                <span class="color-box" style="background: #dc2626;"></span>
                Exact Match (1.0)
            </div>
            <div class="legend-item">
                <span class="color-box" style="background: #f59e0b;"></span>
                Very Similar (0.85-0.99)
            </div>
            <div class="legend-item">
                <span class="color-box" style="background: #fbbf24;"></span>
                Similar (0.7-0.84)
            </div>
            <div class="legend-item">
                <span class="color-box" style="background: #10b981;"></span>
                Low Similarity (0.5-0.69)
            </div>
            <div class="legend-item">
                <span class="color-box" style="background: #e5e7eb;"></span>
                Different (&lt;0.5)
            </div>
        </div>

        <div class="matrix">
            <div class="cell header"></div>
"""

        # Column headers
        for i, team in enumerate(teams):
            html += f'<div class="cell header" title="{team}">T{i+1}</div>\n'

        # Matrix rows
        for i, team in enumerate(teams):
            html += f'<div class="cell team-name" title="{team}">{team[:20]}</div>\n'

            for j in range(n):
                similarity = matrix[i][j]

                # Color based on similarity
                if similarity >= 0.99:
                    color = '#dc2626'  # Red - exact
                    text_color = 'white'
                elif similarity >= 0.85:
                    color = '#f59e0b'  # Orange - very similar
                    text_color = 'white'
                elif similarity >= 0.7:
                    color = '#fbbf24'  # Yellow - similar
                    text_color = 'black'
                elif similarity >= 0.5:
                    color = '#10b981'  # Green - low similarity
                    text_color = 'white'
                else:
                    color = '#e5e7eb'  # Gray - different
                    text_color = 'black'

                html += f'<div class="cell" style="background: {color}; color: {text_color};" title="{teams[i]} vs {teams[j]}: {similarity:.2f}">{similarity:.2f}</div>\n'

        html += """
        </div>

        <div style="margin-top: 30px; padding: 15px; background: #fef3c7; border-left: 4px solid #f59e0b;">
            <strong>⚠️ Note:</strong> Submissions with similarity ≥ 0.85 should be manually reviewed for potential plagiarism.
        </div>
    </div>
</body>
</html>
"""

        return html


def generate_similarity_report(db_path: str, challenge: str, upload_folder: Path,
                              threshold: float = 0.85) -> Tuple[List[Dict], str]:
    """
    Generate complete similarity report

    Returns:
        (similar_pairs, html_report)
    """
    analyzer = SimilarityAnalyzer(db_path)

    # Detect similar pairs
    similar_pairs = analyzer.detect_similar_submissions(challenge, threshold, upload_folder)

    # Generate matrix
    matrix_data = analyzer.generate_similarity_matrix(challenge, upload_folder)

    # Generate HTML visualization
    html_report = analyzer.generate_cluster_map_html(matrix_data)

    return similar_pairs, html_report


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) >= 3:
        db_path = sys.argv[1]
        challenge = sys.argv[2]
        upload_folder = Path(sys.argv[3]) if len(sys.argv) > 3 else Path('uploads')

        analyzer = SimilarityAnalyzer(db_path)

        # Detect similar submissions
        similar = analyzer.detect_similar_submissions(challenge, 0.85, upload_folder)

        print(f"\nSimilarity Report for {challenge.upper()}:")
        print(f"Found {len(similar)} similar pairs\n")

        for pair in similar:
            print(f"  {pair['type']}: {pair['similarity']:.2%}")
            print(f"    {pair['submission_1']['team']} vs {pair['submission_2']['team']}")
            print()

        # Generate HTML report
        matrix_data = analyzer.generate_similarity_matrix(challenge, upload_folder)
        html = analyzer.generate_cluster_map_html(matrix_data)

        output_file = f"similarity_report_{challenge}.html"
        with open(output_file, 'w') as f:
            f.write(html)

        print(f"HTML report saved to: {output_file}")

    else:
        print("Usage: python similarity_analyzer.py <db_path> <challenge> [upload_folder]")
        print("Example: python similarity_analyzer.py ctf.db p1 uploads/")
