#!/usr/bin/env python3
"""
P2: Map the Matrix - InfoSec Matrix Auto-Grader
Validates the security controls matrix mapping Purdue levels to CIA requirements
"""

import yaml
from pathlib import Path
from typing import Dict, List, Tuple


class InfoSecMatrixGrader:
    """Auto-grader for P2 challenge submissions"""

    def __init__(self):
        self.max_score = 200
        self.scores = {
            'structure': 0,  # 40 points
            'completeness': 0,  # 60 points
            'correctness': 0,  # 70 points
            'documentation': 0  # 30 points
        }
        self.errors = []
        self.warnings = []

        # Expected Purdue model levels
        self.purdue_levels = [0, 1, 2, 3, 3.5, 4, 5]

        # Expected security control categories
        self.control_categories = [
            'access_control',
            'encryption',
            'monitoring',
            'patching',
            'backup',
            'network_segmentation',
            'authentication',
            'authorization'
        ]

        # CIA triad requirements
        self.cia_requirements = ['confidentiality', 'integrity', 'availability']

    def grade(self, submission_path: str) -> Dict:
        """Grade a P2 submission"""
        try:
            submission_path = Path(submission_path)
            with open(submission_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            # Grade structure
            self._grade_structure(data)

            # Grade completeness
            self._grade_completeness(data)

            # Grade correctness
            self._grade_correctness(data)

            # Grade documentation
            self._grade_documentation(data)

            total = sum(self.scores.values())

            return {
                'score': total,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': self.errors,
                    'warnings': self.warnings
                }
            }

        except yaml.YAMLError as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': [f"YAML parsing error: {str(e)}"],
                    'warnings': []
                }
            }
        except Exception as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': [f"Grading error: {str(e)}"],
                    'warnings': []
                }
            }

    def _grade_structure(self, data: Dict):
        """Grade the overall structure (40 points)"""
        points = 0

        # Check top-level keys
        required_keys = ['version', 'matrix', 'methodology', 'references']
        for key in required_keys:
            if key in data:
                points += 5
            else:
                self.errors.append(f"Missing required key: {key}")

        # Check matrix structure
        if 'matrix' in data:
            if isinstance(data['matrix'], dict):
                points += 10
            else:
                self.errors.append("'matrix' must be a dictionary")

            # Check if matrix has purdue_levels
            if 'purdue_levels' in data['matrix']:
                points += 10
            else:
                self.errors.append("Missing 'purdue_levels' in matrix")
        else:
            self.errors.append("Missing 'matrix' section")

        self.scores['structure'] = min(points, 40)

    def _grade_completeness(self, data: Dict):
        """Grade completeness of the matrix (60 points)"""
        points = 0

        if 'matrix' not in data or 'purdue_levels' not in data['matrix']:
            self.scores['completeness'] = 0
            return

        purdue_levels = data['matrix']['purdue_levels']

        # Check coverage of Purdue levels (30 points - 4.3 per level)
        covered_levels = set()
        for level_entry in purdue_levels:
            if 'level' in level_entry:
                covered_levels.add(level_entry['level'])

        coverage_score = (len(covered_levels) / len(self.purdue_levels)) * 30
        points += coverage_score

        if len(covered_levels) < len(self.purdue_levels):
            missing = set(self.purdue_levels) - covered_levels
            self.warnings.append(f"Missing Purdue levels: {sorted(missing)}")

        # Check security controls per level (30 points)
        total_controls = 0
        for level_entry in purdue_levels:
            if 'controls' in level_entry:
                controls = level_entry['controls']
                if isinstance(controls, list):
                    total_controls += len(controls)

        # Expect at least 5 controls per level (35 total minimum)
        control_score = min((total_controls / 35) * 30, 30)
        points += control_score

        if total_controls < 35:
            self.warnings.append(f"Only {total_controls} controls defined (expected at least 35)")

        self.scores['completeness'] = int(points)

    def _grade_correctness(self, data: Dict):
        """Grade correctness of control mappings (70 points)"""
        points = 0

        if 'matrix' not in data or 'purdue_levels' not in data['matrix']:
            self.scores['correctness'] = 0
            return

        purdue_levels = data['matrix']['purdue_levels']

        # Check CIA mappings (40 points)
        cia_mappings_found = 0
        for level_entry in purdue_levels:
            if 'controls' not in level_entry:
                continue

            for control in level_entry['controls']:
                if not isinstance(control, dict):
                    continue

                # Check if control has CIA triad mapping
                if 'cia_impact' in control:
                    cia = control['cia_impact']
                    if isinstance(cia, dict):
                        # Validate CIA keys
                        valid_cia = all(k in self.cia_requirements for k in cia.keys())
                        if valid_cia:
                            cia_mappings_found += 1

        # Award points based on CIA mappings (at least 20 controls should have CIA)
        cia_score = min((cia_mappings_found / 20) * 40, 40)
        points += cia_score

        if cia_mappings_found < 20:
            self.warnings.append(f"Only {cia_mappings_found} controls have CIA mappings (expected at least 20)")

        # Check control categories (30 points)
        categories_used = set()
        for level_entry in purdue_levels:
            if 'controls' not in level_entry:
                continue

            for control in level_entry['controls']:
                if isinstance(control, dict) and 'category' in control:
                    categories_used.add(control['category'])

        category_score = (len(categories_used) / len(self.control_categories)) * 30
        points += category_score

        missing_categories = set(self.control_categories) - categories_used
        if missing_categories:
            self.warnings.append(f"Missing control categories: {sorted(missing_categories)}")

        self.scores['correctness'] = int(points)

    def _grade_documentation(self, data: Dict):
        """Grade documentation quality (30 points)"""
        points = 0

        # Check methodology (15 points)
        if 'methodology' in data:
            methodology = data['methodology']
            if isinstance(methodology, str) and len(methodology) > 100:
                points += 15
            elif isinstance(methodology, str):
                points += 10
                self.warnings.append("Methodology description is too brief (< 100 chars)")
            else:
                self.errors.append("'methodology' should be a string description")

        # Check references (15 points)
        if 'references' in data:
            references = data['references']
            if isinstance(references, list):
                if len(references) >= 5:
                    points += 15
                elif len(references) >= 3:
                    points += 10
                    self.warnings.append(f"Only {len(references)} references (expected at least 5)")
                else:
                    points += 5
                    self.warnings.append(f"Only {len(references)} references (expected at least 5)")

                # Check reference quality
                for ref in references:
                    if isinstance(ref, dict):
                        if 'url' not in ref and 'title' not in ref:
                            self.warnings.append("References should include 'title' and/or 'url'")
                            break
            else:
                self.errors.append("'references' should be a list")

        self.scores['documentation'] = min(points, 30)


def grade(submission_path: str) -> Dict:
    """Grade a P2 submission (function interface for MCP)"""
    grader = InfoSecMatrixGrader()
    return grader.grade(submission_path)


if __name__ == "__main__":
    # Test grader
    import sys
    if len(sys.argv) > 1:
        result = grade(sys.argv[1])
        print(yaml.dump(result, default_flow_style=False))
    else:
        print("Usage: python grade_p2.py <submission.yaml>")
