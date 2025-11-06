#!/usr/bin/env python3
"""
OT-DefRec CTF - MCP (Model Context Protocol) Server
Exposes CTF tools and resources for automation and integration
Enhanced with advanced CTF capabilities
"""

import json
import sqlite3
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import hashlib
import sys
import difflib
import re

# MCP protocol implementation
class MCPServer:
    """MCP Server for CTF registration and management"""

    def __init__(self, db_path: str = "../web/backend/ctf.db"):
        self.db_path = db_path
        self.tools = {}
        self.resources = {}
        self.prompts = {}
        self._register_tools()
        self._register_resources()
        self._register_prompts()

    def _register_tools(self):
        """Register available MCP tools"""
        self.tools = {
            "register_ctf": {
                "name": "register_ctf",
                "description": "Register for a CTF competition automatically",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "ctf_name": {"type": "string", "description": "Name of CTF (e.g., 'BuckeyeCTF 2025')"},
                        "registration_url": {"type": "string", "description": "Registration URL"},
                        "team_name": {"type": "string", "description": "Team name"},
                        "email": {"type": "string", "description": "Team email"},
                        "password": {"type": "string", "description": "Account password"}
                    },
                    "required": ["ctf_name", "registration_url", "team_name", "email", "password"]
                }
            },
            "submit_solution": {
                "name": "submit_solution",
                "description": "Submit a CTF solution for auto-grading",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "team_id": {"type": "integer", "description": "Team ID"},
                        "challenge": {"type": "string", "enum": ["p1", "p2", "p3", "p4", "p5", "bonus"]},
                        "file_path": {"type": "string", "description": "Path to solution file"}
                    },
                    "required": ["team_id", "challenge", "file_path"]
                }
            },
            "grade_submission": {
                "name": "grade_submission",
                "description": "Grade a submission manually or trigger auto-grading",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "submission_id": {"type": "integer", "description": "Submission ID"},
                        "manual_score": {"type": "integer", "description": "Manual score (0-200, optional)"},
                        "notes": {"type": "string", "description": "Grading notes"}
                    },
                    "required": ["submission_id"]
                }
            },
            "get_scoreboard": {
                "name": "get_scoreboard",
                "description": "Retrieve current CTF scoreboard",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "description": "Number of teams to return", "default": 50}
                    }
                }
            },
            "detect_duplicates": {
                "name": "detect_duplicates",
                "description": "Detect duplicate or similar submissions across teams",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "challenge": {"type": "string", "enum": ["p1", "p2", "p3", "p4", "p5", "bonus"]},
                        "threshold": {"type": "number", "description": "Similarity threshold (0.0-1.0)", "default": 0.85}
                    },
                    "required": ["challenge"]
                }
            },
            "export_results": {
                "name": "export_results",
                "description": "Export CTF results to CSV/JSON",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "format": {"type": "string", "enum": ["csv", "json"], "default": "json"},
                        "include_submissions": {"type": "boolean", "default": True}
                    }
                }
            },
            "analyze_team_progress": {
                "name": "analyze_team_progress",
                "description": "Analyze a team's progress and provide insights",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "team_id": {"type": "integer", "description": "Team ID"}
                    },
                    "required": ["team_id"]
                }
            },
            "get_challenge_stats": {
                "name": "get_challenge_stats",
                "description": "Get statistics for a specific challenge",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "challenge": {"type": "string", "enum": ["p1", "p2", "p3", "p4", "p5", "bonus"]}
                    },
                    "required": ["challenge"]
                }
            },
            "flag_suspicious_activity": {
                "name": "flag_suspicious_activity",
                "description": "Flag suspicious activity (rapid submissions, identical solutions, etc.)",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "auto_detect": {"type": "boolean", "default": True},
                        "team_id": {"type": "integer", "description": "Specific team to check (optional)"}
                    }
                }
            },
            "generate_hints": {
                "name": "generate_hints",
                "description": "Generate progressive hints for a challenge based on common mistakes",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "challenge": {"type": "string", "enum": ["p1", "p2", "p3", "p4", "p5", "bonus"]},
                        "difficulty_level": {"type": "integer", "description": "Hint difficulty (1=easy, 3=hard)", "default": 1}
                    },
                    "required": ["challenge"]
                }
            },
            "bulk_regrade": {
                "name": "bulk_regrade",
                "description": "Regrade all submissions for a challenge (useful after grader updates)",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "challenge": {"type": "string", "enum": ["p1", "p2", "p3", "p4", "p5", "bonus"]}
                    },
                    "required": ["challenge"]
                }
            },
            "create_team": {
                "name": "create_team",
                "description": "Create a new team programmatically",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Team name"},
                        "email": {"type": "string", "description": "Team email"},
                        "password": {"type": "string", "description": "Team password"}
                    },
                    "required": ["name", "email", "password"]
                }
            },
            "scan_for_flags": {
                "name": "scan_for_flags",
                "description": "Scan a file for CTF flags using 40 intelligent finders (includes AI/prompt injection detection)",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to file to scan"},
                        "min_confidence": {"type": "number", "description": "Minimum confidence threshold (0.0-1.0)", "default": 0.65},
                        "max_finders": {"type": "integer", "description": "Maximum finders to use (adaptive selection)", "default": 15}
                    },
                    "required": ["file_path"]
                }
            },
            "batch_scan_flags": {
                "name": "batch_scan_flags",
                "description": "Scan multiple files in parallel for flags",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "directory": {"type": "string", "description": "Directory to scan"},
                        "workers": {"type": "integer", "description": "Number of parallel workers", "default": 8},
                        "recursive": {"type": "boolean", "description": "Scan subdirectories", "default": True},
                        "priority": {"type": "string", "enum": ["critical", "high", "normal", "low"], "default": "normal"}
                    },
                    "required": ["directory"]
                }
            },
            "start_flag_watcher": {
                "name": "start_flag_watcher",
                "description": "Start automated file watcher for real-time flag detection",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "watch_paths": {"type": "array", "items": {"type": "string"}, "description": "Directories to watch"},
                        "auto_submit": {"type": "boolean", "description": "Auto-submit high-confidence flags", "default": False},
                        "min_confidence": {"type": "number", "default": 0.65}
                    },
                    "required": ["watch_paths"]
                }
            },
            "get_finder_performance": {
                "name": "get_finder_performance",
                "description": "Get performance analytics for all 39 flag finders",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "detailed": {"type": "boolean", "description": "Include detailed stats", "default": False}
                    }
                }
            },
            "check_container_security": {
                "name": "check_container_security",
                "description": "Check for container escape vulnerabilities (cloud security)",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "active_mode": {"type": "boolean", "description": "Run active tests (CTF only!)", "default": False},
                        "output_file": {"type": "string", "description": "Save report to file (optional)"}
                    }
                }
            },
            "scan_cloud_config": {
                "name": "scan_cloud_config",
                "description": "Scan Kubernetes/Docker configs for security issues and flags",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to K8s/Docker config"},
                        "check_escape_vectors": {"type": "boolean", "description": "Check for container escape paths", "default": True}
                    },
                    "required": ["file_path"]
                }
            },
            "export_flag_cache": {
                "name": "export_flag_cache",
                "description": "Export flag scanning cache and deduplication data",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "format": {"type": "string", "enum": ["json", "csv"], "default": "json"}
                    }
                }
            }
        }

    def _register_resources(self):
        """Register available MCP resources"""
        self.resources = {
            "ctf://teams": {
                "uri": "ctf://teams",
                "name": "CTF Teams",
                "description": "List of all registered teams",
                "mimeType": "application/json"
            },
            "ctf://submissions": {
                "uri": "ctf://submissions",
                "name": "CTF Submissions",
                "description": "All submissions across all teams",
                "mimeType": "application/json"
            },
            "ctf://scoreboard": {
                "uri": "ctf://scoreboard",
                "name": "Live Scoreboard",
                "description": "Current scoreboard rankings",
                "mimeType": "application/json"
            },
            "ctf://challenges": {
                "uri": "ctf://challenges",
                "name": "Challenge Definitions",
                "description": "All CTF challenges (P1-P5 + Bonus)",
                "mimeType": "application/json"
            },
            "ctf://events": {
                "uri": "ctf://events",
                "name": "Event Log",
                "description": "Audit trail of all CTF events",
                "mimeType": "application/json"
            },
            "ctf://analytics": {
                "uri": "ctf://analytics",
                "name": "CTF Analytics",
                "description": "Competition analytics and insights",
                "mimeType": "application/json"
            },
            "ctf://leaderboard-history": {
                "uri": "ctf://leaderboard-history",
                "name": "Leaderboard History",
                "description": "Historical leaderboard snapshots",
                "mimeType": "application/json"
            }
        }

    def _register_prompts(self):
        """Register MCP prompts for common CTF tasks"""
        self.prompts = {
            "analyze-submission": {
                "name": "analyze-submission",
                "description": "Analyze a CTF submission and provide detailed feedback",
                "arguments": [
                    {"name": "submission_id", "description": "Submission ID to analyze", "required": True}
                ]
            },
            "create-writeup": {
                "name": "create-writeup",
                "description": "Generate a writeup template for a challenge",
                "arguments": [
                    {"name": "challenge", "description": "Challenge ID (p1-p5, bonus)", "required": True},
                    {"name": "team_id", "description": "Team ID (optional)", "required": False}
                ]
            },
            "debug-solution": {
                "name": "debug-solution",
                "description": "Help debug a solution that's not scoring well",
                "arguments": [
                    {"name": "challenge", "description": "Challenge ID", "required": True},
                    {"name": "file_path", "description": "Path to solution file", "required": True}
                ]
            }
        }

    # Database helpers
    def _get_db(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # Tool implementations
    async def register_ctf(self, ctf_name: str, registration_url: str,
                          team_name: str, email: str, password: str) -> Dict:
        """Register for a CTF using browser automation"""
        try:
            # Use playwright/selenium for automation
            from playwright.async_api import async_playwright  # pyright: ignore[reportMissingImports]

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=False)
                page = await browser.new_page()

                await page.goto(registration_url)

                # Common CTFd registration patterns
                # Try to detect and fill forms
                try:
                    # Wait for registration form
                    await page.wait_for_selector('input[name="name"], input[name="team_name"], input[name="username"]', timeout=5000)

                    # Fill team/username
                    if await page.locator('input[name="team_name"]').count() > 0:
                        await page.fill('input[name="team_name"]', team_name)
                    elif await page.locator('input[name="name"]').count() > 0:
                        await page.fill('input[name="name"]', team_name)
                    elif await page.locator('input[name="username"]').count() > 0:
                        await page.fill('input[name="username"]', team_name)

                    # Fill email
                    await page.fill('input[name="email"], input[type="email"]', email)

                    # Fill password
                    password_fields = await page.locator('input[type="password"]').all()
                    for field in password_fields:
                        await field.fill(password)

                    # Submit
                    await page.click('button[type="submit"], input[type="submit"]')

                    # Wait for success
                    await page.wait_for_timeout(3000)

                    success = True
                    message = f"Successfully registered for {ctf_name}"

                except Exception as form_error:
                    success = False
                    message = f"Could not auto-fill form: {str(form_error)}"

                await browser.close()

                return {
                    "success": success,
                    "ctf_name": ctf_name,
                    "team_name": team_name,
                    "email": email,
                    "message": message,
                    "timestamp": datetime.now().isoformat()
                }

        except ImportError:
            # Fallback: Just open the browser
            import webbrowser
            webbrowser.open(registration_url)
            return {
                "success": False,
                "message": f"Playwright not installed. Opened {registration_url} in browser. Please install: pip install playwright && playwright install chromium",
                "ctf_name": ctf_name,
                "registration_url": registration_url,
                "timestamp": datetime.now().isoformat()
            }

    async def submit_solution(self, team_id: int, challenge: str, file_path: str) -> Dict:
        """Submit a solution for grading"""
        file_path = Path(file_path)
        if not file_path.exists():
            return {"success": False, "error": f"File not found: {file_path}"}

        # Calculate file hash
        file_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()

        # Check for duplicate submission
        conn = self._get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, score FROM submissions
            WHERE team_id = ? AND challenge = ? AND file_hash = ?
        ''', (team_id, challenge, file_hash))
        existing = cursor.fetchone()
        
        if existing:
            conn.close()
            return {
                "success": False,
                "error": "Duplicate submission detected",
                "previous_submission_id": existing['id'],
                "previous_score": existing['score']
            }

        # Grade submission
        try:
            from web.backend.graders import grade_p1, grade_p2, grade_p3, grade_p4, grade_p5, grade_bonus

            graders = {
                "p1": grade_p1.grade,
                "p2": grade_p2.grade,
                "p3": grade_p3.grade,
                "p4": grade_p4.grade,
                "p5": grade_p5.grade,
                "bonus": grade_bonus.grade
            }

            if challenge not in graders:
                conn.close()
                return {"success": False, "error": f"Unknown challenge: {challenge}"}

            result = graders[challenge](str(file_path))
        except Exception as e:
            conn.close()
            return {"success": False, "error": f"Grading error: {str(e)}"}

        # Store in database
        cursor.execute('''
            INSERT INTO submissions
            (team_id, challenge, filename, file_hash, score, max_score, details, submitted_at, graded)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            team_id, challenge, file_path.name, file_hash,
            result['score'], result['max_score'], json.dumps(result['details']),
            datetime.now().isoformat(), True
        ))

        submission_id = cursor.lastrowid

        # Update scores table - get current best score for this challenge
        cursor.execute(f'''
            SELECT COALESCE(MAX(score), 0) as best_score
            FROM submissions
            WHERE team_id = ? AND challenge = ? AND graded = 1
        ''', (team_id, challenge))
        best_score = cursor.fetchone()['best_score']

        # Calculate total score
        cursor.execute('''
            SELECT
                COALESCE(MAX(CASE WHEN challenge = 'p1' THEN score END), 0) as p1,
                COALESCE(MAX(CASE WHEN challenge = 'p2' THEN score END), 0) as p2,
                COALESCE(MAX(CASE WHEN challenge = 'p3' THEN score END), 0) as p3,
                COALESCE(MAX(CASE WHEN challenge = 'p4' THEN score END), 0) as p4,
                COALESCE(MAX(CASE WHEN challenge = 'p5' THEN score END), 0) as p5,
                COALESCE(MAX(CASE WHEN challenge = 'bonus' THEN score END), 0) as bonus
            FROM submissions
            WHERE team_id = ? AND graded = 1
        ''', (team_id,))
        scores = cursor.fetchone()
        total = sum([scores['p1'], scores['p2'], scores['p3'], scores['p4'], scores['p5'], scores['bonus']])

        cursor.execute(f'''
            INSERT OR REPLACE INTO scores (team_id, {challenge}_score, total_score, last_submission)
            VALUES (?, ?, ?, ?)
        ''', (team_id, best_score, total, datetime.now().isoformat()))

        # Log event
        cursor.execute('''
            INSERT INTO events (event_type, team_id, challenge, message, timestamp)
            VALUES (?, ?, ?, ?, ?)
        ''', ('submission', team_id, challenge, f"Scored {result['score']}/{result['max_score']}",
              datetime.now().isoformat()))

        conn.commit()
        conn.close()

        return {
            "success": True,
            "submission_id": submission_id,
            "score": result['score'],
            "max_score": result['max_score'],
            "details": result['details'],
            "is_best_score": result['score'] == best_score,
            "total_score": total
        }

    async def get_scoreboard(self, limit: int = 50) -> List[Dict]:
        """Get current scoreboard"""
        conn = self._get_db()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                t.id, t.name,
                COALESCE(s.p1_score, 0) as p1,
                COALESCE(s.p2_score, 0) as p2,
                COALESCE(s.p3_score, 0) as p3,
                COALESCE(s.p4_score, 0) as p4,
                COALESCE(s.p5_score, 0) as p5,
                COALESCE(s.bonus_score, 0) as bonus,
                COALESCE(s.total_score, 0) as total,
                s.last_submission
            FROM teams t
            LEFT JOIN scores s ON t.id = s.team_id
            ORDER BY total DESC, last_submission ASC
            LIMIT ?
        ''', (limit,))

        rows = cursor.fetchall()
        conn.close()

        scoreboard = []
        for rank, row in enumerate(rows, 1):
            scoreboard.append({
                "rank": rank,
                "team_id": row['id'],
                "team": row['name'],
                "p1": row['p1'],
                "p2": row['p2'],
                "p3": row['p3'],
                "p4": row['p4'],
                "p5": row['p5'],
                "bonus": row['bonus'],
                "total": row['total'],
                "last_submission": row['last_submission']
            })

        return scoreboard

    async def detect_duplicates(self, challenge: str, threshold: float = 0.85) -> List[Dict]:
        """Detect duplicate/similar submissions"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Get all submissions for this challenge
        cursor.execute('''
            SELECT s.id, s.team_id, s.file_hash, s.filename, s.submitted_at, t.name as team_name
            FROM submissions s
            JOIN teams t ON s.team_id = t.id
            WHERE s.challenge = ? AND s.graded = 1
            ORDER BY s.submitted_at
        ''', (challenge,))

        submissions = cursor.fetchall()
        conn.close()

        # Detect exact hash matches
        duplicates = []
        hash_map = {}

        for sub in submissions:
            file_hash = sub['file_hash']
            if file_hash in hash_map:
                duplicates.append({
                    "type": "exact_match",
                    "similarity": 1.0,
                    "submission_1": {
                        "id": hash_map[file_hash]['id'],
                        "team": hash_map[file_hash]['team_name'],
                        "filename": hash_map[file_hash]['filename'],
                        "submitted_at": hash_map[file_hash]['submitted_at']
                    },
                    "submission_2": {
                        "id": sub['id'],
                        "team": sub['team_name'],
                        "filename": sub['filename'],
                        "submitted_at": sub['submitted_at']
                    }
                })
            else:
                hash_map[file_hash] = sub

        return duplicates

    async def export_results(self, format: str = "json", include_submissions: bool = True) -> str:
        """Export CTF results"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Get scoreboard
        cursor.execute('''
            SELECT
                t.id, t.name, t.email, t.created_at,
                COALESCE(s.p1_score, 0) as p1,
                COALESCE(s.p2_score, 0) as p2,
                COALESCE(s.p3_score, 0) as p3,
                COALESCE(s.p4_score, 0) as p4,
                COALESCE(s.p5_score, 0) as p5,
                COALESCE(s.bonus_score, 0) as bonus,
                COALESCE(s.total_score, 0) as total,
                s.last_submission
            FROM teams t
            LEFT JOIN scores s ON t.id = s.team_id
            ORDER BY total DESC, last_submission ASC
        ''')

        results = [dict(row) for row in cursor.fetchall()]

        if include_submissions:
            for result in results:
                cursor.execute('''
                    SELECT challenge, score, max_score, submitted_at
                    FROM submissions
                    WHERE team_id = ? AND graded = 1
                    ORDER BY submitted_at DESC
                ''', (result['id'],))
                result['submissions'] = [dict(row) for row in cursor.fetchall()]

        conn.close()

        if format == "json":
            return json.dumps(results, indent=2)
        elif format == "csv":
            import csv
            import io

            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=['id', 'name', 'email', 'p1', 'p2', 'p3', 'p4', 'p5', 'bonus', 'total', 'last_submission'])
            writer.writeheader()
            for row in results:
                row_clean = {k: v for k, v in row.items() if k != 'submissions' and k != 'created_at'}
                writer.writerow(row_clean)
            return output.getvalue()

    async def analyze_team_progress(self, team_id: int) -> Dict:
        """Analyze a team's progress and provide insights"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Get team info
        cursor.execute('SELECT name, email, created_at FROM teams WHERE id = ?', (team_id,))
        team = cursor.fetchone()
        if not team:
            conn.close()
            return {"error": "Team not found"}

        # Get all submissions
        cursor.execute('''
            SELECT challenge, score, max_score, submitted_at, details
            FROM submissions
            WHERE team_id = ? AND graded = 1
            ORDER BY submitted_at
        ''', (team_id,))
        submissions = [dict(row) for row in cursor.fetchall()]

        # Calculate statistics
        challenges_attempted = set(s['challenge'] for s in submissions)
        challenges_completed = set(s['challenge'] for s in submissions if s['score'] == s['max_score'])
        total_submissions = len(submissions)
        
        # Calculate average score per challenge
        challenge_stats = {}
        for challenge in ['p1', 'p2', 'p3', 'p4', 'p5', 'bonus']:
            challenge_subs = [s for s in submissions if s['challenge'] == challenge]
            if challenge_subs:
                best_score = max(s['score'] for s in challenge_subs)
                attempts = len(challenge_subs)
                challenge_stats[challenge] = {
                    "attempts": attempts,
                    "best_score": best_score,
                    "max_score": challenge_subs[0]['max_score'],
                    "completed": best_score == challenge_subs[0]['max_score']
                }

        # Get current rank
        cursor.execute('''
            SELECT COUNT(*) + 1 as rank
            FROM scores s1
            JOIN scores s2 ON s2.team_id = ?
            WHERE s1.total_score > s2.total_score
            OR (s1.total_score = s2.total_score AND s1.last_submission < s2.last_submission)
        ''', (team_id,))
        rank = cursor.fetchone()['rank']

        conn.close()

        return {
            "team_id": team_id,
            "team_name": team['name'],
            "current_rank": rank,
            "challenges_attempted": len(challenges_attempted),
            "challenges_completed": len(challenges_completed),
            "total_submissions": total_submissions,
            "challenge_stats": challenge_stats,
            "recent_submissions": submissions[-5:] if submissions else [],
            "recommendations": self._generate_recommendations(challenge_stats, submissions)
        }

    def _generate_recommendations(self, challenge_stats: Dict, submissions: List[Dict]) -> List[str]:
        """Generate recommendations based on team progress"""
        recommendations = []
        
        # Check for incomplete challenges
        incomplete = [c for c, stats in challenge_stats.items() if not stats['completed']]
        if incomplete:
            recommendations.append(f"Focus on completing: {', '.join(incomplete)}")
        
        # Check for challenges not attempted
        all_challenges = {'p1', 'p2', 'p3', 'p4', 'p5', 'bonus'}
        not_attempted = all_challenges - set(challenge_stats.keys())
        if not_attempted:
            recommendations.append(f"Consider attempting: {', '.join(not_attempted)}")
        
        # Check for challenges with many attempts
        high_attempts = [c for c, stats in challenge_stats.items() if stats['attempts'] > 5 and not stats['completed']]
        if high_attempts:
            recommendations.append(f"Seek help or hints for: {', '.join(high_attempts)}")
        
        return recommendations

    async def get_challenge_stats(self, challenge: str) -> Dict:
        """Get statistics for a specific challenge"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Get all submissions for this challenge
        cursor.execute('''
            SELECT score, max_score, submitted_at
            FROM submissions
            WHERE challenge = ? AND graded = 1
        ''', (challenge,))
        submissions = cursor.fetchall()

        if not submissions:
            conn.close()
            return {"challenge": challenge, "error": "No submissions yet"}

        scores = [s['score'] for s in submissions]
        max_score = submissions[0]['max_score']
        
        # Calculate statistics
        total_submissions = len(submissions)
        unique_teams = cursor.execute('''
            SELECT COUNT(DISTINCT team_id) as count
            FROM submissions
            WHERE challenge = ? AND graded = 1
        ''', (challenge,)).fetchone()['count']
        
        perfect_scores = sum(1 for s in scores if s == max_score)
        avg_score = sum(scores) / len(scores)
        
        # Score distribution
        score_ranges = {
            "0-25%": sum(1 for s in scores if s < max_score * 0.25),
            "25-50%": sum(1 for s in scores if max_score * 0.25 <= s < max_score * 0.5),
            "50-75%": sum(1 for s in scores if max_score * 0.5 <= s < max_score * 0.75),
            "75-99%": sum(1 for s in scores if max_score * 0.75 <= s < max_score),
            "100%": perfect_scores
        }

        conn.close()

        return {
            "challenge": challenge,
            "max_score": max_score,
            "total_submissions": total_submissions,
            "unique_teams": unique_teams,
            "perfect_scores": perfect_scores,
            "completion_rate": f"{(perfect_scores / unique_teams * 100):.1f}%",
            "average_score": f"{avg_score:.1f}",
            "score_distribution": score_ranges
        }

    async def flag_suspicious_activity(self, auto_detect: bool = True, team_id: Optional[int] = None) -> List[Dict]:
        """Flag suspicious activity"""
        conn = self._get_db()
        cursor = conn.cursor()
        
        suspicious = []

        # Check for rapid submissions (more than 5 in 5 minutes)
        if auto_detect or team_id:
            query = '''
                SELECT team_id, COUNT(*) as count, MIN(submitted_at) as first, MAX(submitted_at) as last
                FROM submissions
                WHERE graded = 1
            '''
            params = []
            if team_id:
                query += ' AND team_id = ?'
                params.append(team_id)
            query += ' GROUP BY team_id'
            
            cursor.execute(query, params)
            for row in cursor.fetchall():
                # Simple check - more sophisticated time-based analysis could be added
                if row['count'] > 10:
                    suspicious.append({
                        "type": "high_submission_rate",
                        "team_id": row['team_id'],
                        "submission_count": row['count'],
                        "severity": "medium"
                    })

        # Check for identical file hashes across different teams
        cursor.execute('''
            SELECT file_hash, COUNT(DISTINCT team_id) as team_count, GROUP_CONCAT(DISTINCT team_id) as teams
            FROM submissions
            WHERE graded = 1
            GROUP BY file_hash
            HAVING team_count > 1
        ''')
        for row in cursor.fetchall():
            suspicious.append({
                "type": "identical_submissions",
                "file_hash": row['file_hash'],
                "team_count": row['team_count'],
                "teams": row['teams'].split(','),
                "severity": "high"
            })

        conn.close()
        return suspicious

    async def generate_hints(self, challenge: str, difficulty_level: int = 1) -> Dict:
        """Generate progressive hints for a challenge"""
        hints = {
            "p1": {
                1: "Start by reviewing the NIST Cybersecurity Framework documentation structure.",
                2: "Focus on the five core functions: Identify, Protect, Detect, Respond, Recover.",
                3: "Each function has specific categories and subcategories that need to be documented."
            },
            "p2": {
                1: "Begin by identifying all systems and their relationships in the infrastructure.",
                2: "Consider both internal and external connections, including third-party services.",
                3: "Document data flows and trust boundaries between different security zones."
            },
            "p3": {
                1: "Review common risk assessment methodologies like NIST 800-30.",
                2: "Consider likelihood and impact when calculating risk scores.",
                3: "Don't forget to include both technical and business risks."
            },
            "p4": {
                1: "Start with a clear network topology showing all segments.",
                2: "Identify critical assets and their network locations.",
                3: "Document firewall rules, VLANs, and security zones."
            },
            "p5": {
                1: "Review the principle of least privilege and role-based access control.",
                2: "Consider both authentication and authorization mechanisms.",
                3: "Document access policies for different user roles and resources."
            },
            "bonus": {
                1: "SBOM stands for Software Bill of Materials - it's an inventory of components.",
                2: "Include both direct and transitive dependencies.",
                3: "Use standard formats like SPDX or CycloneDX."
            }
        }

        return {
            "challenge": challenge,
            "difficulty_level": difficulty_level,
            "hint": hints.get(challenge, {}).get(difficulty_level, "No hint available"),
            "max_difficulty": 3
        }

    async def bulk_regrade(self, challenge: str) -> Dict:
        """Regrade all submissions for a challenge"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Get all submissions for this challenge
        cursor.execute('''
            SELECT id, team_id, filename
            FROM submissions
            WHERE challenge = ? AND graded = 1
        ''', (challenge,))
        submissions = cursor.fetchall()

        if not submissions:
            conn.close()
            return {"success": False, "error": "No submissions found"}

        # Import grader
        try:
            from web.backend.graders import grade_p1, grade_p2, grade_p3, grade_p4, grade_p5, grade_bonus
            graders = {
                "p1": grade_p1.grade,
                "p2": grade_p2.grade,
                "p3": grade_p3.grade,
                "p4": grade_p4.grade,
                "p5": grade_p5.grade,
                "bonus": grade_bonus.grade
            }
            grader = graders.get(challenge)
            if not grader:
                conn.close()
                return {"success": False, "error": f"No grader for {challenge}"}
        except Exception as e:
            conn.close()
            return {"success": False, "error": f"Failed to load grader: {str(e)}"}

        regraded = 0
        errors = []

        for sub in submissions:
            try:
                # Regrade
                result = grader(f"../web/backend/uploads/{sub['filename']}")
                
                # Update database
                cursor.execute('''
                    UPDATE submissions
                    SET score = ?, details = ?
                    WHERE id = ?
                ''', (result['score'], json.dumps(result['details']), sub['id']))
                
                regraded += 1
            except Exception as e:
                errors.append({"submission_id": sub['id'], "error": str(e)})

        conn.commit()
        conn.close()

        return {
            "success": True,
            "challenge": challenge,
            "total_submissions": len(submissions),
            "regraded": regraded,
            "errors": errors
        }

    async def create_team(self, name: str, email: str, password: str) -> Dict:
        """Create a new team programmatically"""
        conn = self._get_db()
        cursor = conn.cursor()

        # Check if team already exists
        cursor.execute('SELECT id FROM teams WHERE email = ?', (email,))
        if cursor.fetchone():
            conn.close()
            return {"success": False, "error": "Team with this email already exists"}

        # Hash password
        password_hash = hashlib.sha256(password.encode()).hexdigest()

        # Create team
        cursor.execute('''
            INSERT INTO teams (name, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
        ''', (name, email, password_hash, datetime.now().isoformat()))

        team_id = cursor.lastrowid

        # Initialize scores
        cursor.execute('''
            INSERT INTO scores (team_id, p1_score, p2_score, p3_score, p4_score, p5_score, bonus_score, total_score)
            VALUES (?, 0, 0, 0, 0, 0, 0, 0)
        ''', (team_id,))

        # Log event
        cursor.execute('''
            INSERT INTO events (event_type, team_id, message, timestamp)
            VALUES (?, ?, ?, ?)
        ''', ('registration', team_id, f"Team '{name}' created", datetime.now().isoformat()))

        conn.commit()
        conn.close()

        return {
            "success": True,
            "team_id": team_id,
            "name": name,
            "email": email
        }

    # Resource implementations
    async def get_resource(self, uri: str) -> Dict:
        """Get a resource by URI"""
        conn = self._get_db()
        cursor = conn.cursor()

        if uri == "ctf://teams":
            cursor.execute('SELECT id, name, email, created_at FROM teams ORDER BY created_at')
            data = [dict(row) for row in cursor.fetchall()]

        elif uri == "ctf://submissions":
            cursor.execute('''
                SELECT s.*, t.name as team_name
                FROM submissions s
                JOIN teams t ON s.team_id = t.id
                ORDER BY s.submitted_at DESC
            ''')
            data = [dict(row) for row in cursor.fetchall()]

        elif uri == "ctf://scoreboard":
            conn.close()
            data = await self.get_scoreboard()
            return {"uri": uri, "mimeType": "application/json", "text": json.dumps(data, indent=2)}

        elif uri == "ctf://challenges":
            data = [
                {"id": "p1", "name": "Build the Record", "points": 200, "category": "Documentation"},
                {"id": "p2", "name": "Map the Matrix", "points": 200, "category": "InfoSec"},
                {"id": "p3", "name": "Classify the Risk", "points": 200, "category": "Risk"},
                {"id": "p4", "name": "Draw the Line", "points": 200, "category": "Network"},
                {"id": "p5", "name": "Trust but Verify", "points": 200, "category": "Access Control"},
                {"id": "bonus", "name": "Name the Dependencies", "points": 100, "category": "SBOM"}
            ]

        elif uri == "ctf://events":
            cursor.execute('SELECT * FROM events ORDER BY timestamp DESC LIMIT 100')
            data = [dict(row) for row in cursor.fetchall()]

        elif uri == "ctf://analytics":
            # Generate analytics
            cursor.execute('SELECT COUNT(*) as total_teams FROM teams')
            total_teams = cursor.fetchone()['total_teams']
            
            cursor.execute('SELECT COUNT(*) as total_submissions FROM submissions WHERE graded = 1')
            total_submissions = cursor.fetchone()['total_submissions']
            
            cursor.execute('''
                SELECT challenge, COUNT(*) as count
                FROM submissions
                WHERE graded = 1
                GROUP BY challenge
            ''')
            submissions_by_challenge = {row['challenge']: row['count'] for row in cursor.fetchall()}
            
            data = {
                "total_teams": total_teams,
                "total_submissions": total_submissions,
                "submissions_by_challenge": submissions_by_challenge,
                "generated_at": datetime.now().isoformat()
            }

        elif uri == "ctf://leaderboard-history":
            # This would require a separate table to track historical snapshots
            # For now, return current state
            conn.close()
            data = {
                "message": "Historical tracking not yet implemented",
                "current_scoreboard": await self.get_scoreboard()
            }
            return {"uri": uri, "mimeType": "application/json", "text": json.dumps(data, indent=2)}

        else:
            conn.close()
            return {"error": f"Unknown resource URI: {uri}"}

        conn.close()

        return {
            "uri": uri,
            "mimeType": "application/json",
            "text": json.dumps(data, indent=2)
        }

    # MCP protocol handlers
    async def handle_request(self, request: Dict) -> Dict:
        """Handle MCP protocol request"""
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {},
                    "resources": {},
                    "prompts": {}
                },
                "serverInfo": {
                    "name": "ot-defrec-ctf-server",
                    "version": "1.0.0"
                }
            }

        elif method == "tools/list":
            return {"tools": list(self.tools.values())}

        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})

            if tool_name == "register_ctf":
                result = await self.register_ctf(**arguments)
            elif tool_name == "submit_solution":
                result = await self.submit_solution(**arguments)
            elif tool_name == "get_scoreboard":
                result = await self.get_scoreboard(**arguments)
            elif tool_name == "detect_duplicates":
                result = await self.detect_duplicates(**arguments)
            elif tool_name == "export_results":
                result = await self.export_results(**arguments)
            elif tool_name == "analyze_team_progress":
                result = await self.analyze_team_progress(**arguments)
            elif tool_name == "get_challenge_stats":
                result = await self.get_challenge_stats(**arguments)
            elif tool_name == "flag_suspicious_activity":
                result = await self.flag_suspicious_activity(**arguments)
            elif tool_name == "generate_hints":
                result = await self.generate_hints(**arguments)
            elif tool_name == "bulk_regrade":
                result = await self.bulk_regrade(**arguments)
            elif tool_name == "create_team":
                result = await self.create_team(**arguments)
            else:
                return {"error": f"Unknown tool: {tool_name}"}

            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}

        elif method == "resources/list":
            return {"resources": list(self.resources.values())}

        elif method == "resources/read":
            uri = params.get("uri")
            result = await self.get_resource(uri)
            return {"contents": [result]}

        elif method == "prompts/list":
            return {"prompts": list(self.prompts.values())}

        elif method == "prompts/get":
            prompt_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if prompt_name == "analyze-submission":
                submission_id = arguments.get("submission_id")
                # Generate analysis prompt
                prompt_text = f"Analyze submission {submission_id} and provide detailed feedback on scoring, common mistakes, and improvement suggestions."
            elif prompt_name == "create-writeup":
                challenge = arguments.get("challenge")
                prompt_text = f"Create a writeup template for challenge {challenge}, including sections for approach, tools used, challenges faced, and solution."
            elif prompt_name == "debug-solution":
                challenge = arguments.get("challenge")
                file_path = arguments.get("file_path")
                prompt_text = f"Debug the solution file at {file_path} for challenge {challenge}. Identify issues and suggest fixes."
            else:
                return {"error": f"Unknown prompt: {prompt_name}"}
            
            return {
                "description": self.prompts[prompt_name]["description"],
                "messages": [
                    {"role": "user", "content": {"type": "text", "text": prompt_text}}
                ]
            }

        else:
            return {"error": f"Unknown method: {method}"}

    async def run_stdio(self):
        """Run MCP server over stdio (for Claude Desktop integration)"""
        while True:
            try:
                line = await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)
                if not line:
                    break

                request = json.loads(line)
                response = await self.handle_request(request)

                print(json.dumps(response), flush=True)

            except Exception as e:
                error_response = {"error": str(e)}
                print(json.dumps(error_response), flush=True)


async def main():
    """Main entry point"""
    server = MCPServer()

    # Run stdio server
    print("OT-DefRec CTF MCP Server started (Enhanced)", file=sys.stderr)
    await server.run_stdio()


if __name__ == "__main__":
    asyncio.run(main())
