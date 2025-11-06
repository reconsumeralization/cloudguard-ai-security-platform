#!/usr/bin/env python3
"""
Background Task Queue
Async grading using RQ (Redis Queue)
"""

import os
import sys
from pathlib import Path
import json
import sqlite3

# Try to import RQ
try:
    from rq import Queue
    from redis import Redis
    RQ_AVAILABLE = True
except ImportError:
    RQ_AVAILABLE = False
    print("[Tasks] Warning: RQ/Redis not available. Install with: pip install redis rq")

# Add graders to path
sys.path.insert(0, str(Path(__file__).parent / "graders"))
from graders import get_grader

# Database path
DB_PATH = Path(__file__).parent / 'ctf.db'

# Redis connection
if RQ_AVAILABLE:
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    try:
        redis_conn = Redis.from_url(REDIS_URL)
        grading_queue = Queue('ctf-grading', connection=redis_conn)
    except Exception as e:
        print(f"[Tasks] Warning: Redis connection failed: {e}")
        grading_queue = None
else:
    redis_conn = None
    grading_queue = None


def grade_submission_async(submission_id: int, filepath: str, challenge: str, team_id: int) -> dict:
    """
    Background task to grade a submission

    Args:
        submission_id: Submission DB ID
        filepath: Path to uploaded file
        challenge: Challenge name (p1, p2, etc.)
        team_id: Team ID for updating scores

    Returns:
        Result dict with score and details
    """
    print(f"[Task] Grading submission {submission_id} for challenge {challenge}")

    # Get grader function
    grader_func = get_grader(challenge)

    if not grader_func:
        return {
            'success': False,
            'error': f'No grader found for {challenge}',
            'submission_id': submission_id
        }

    try:
        # Run the grader
        score_data = grader_func(filepath)

        # Update database
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        # Update submission with score
        c.execute('''UPDATE submissions
                     SET score = ?, details = ?, graded = TRUE
                     WHERE id = ?''',
                  (score_data['score'], json.dumps(score_data['details']), submission_id))

        # Update team scores
        challenge_col = f"{challenge}_score"
        c.execute(f'''UPDATE scores
                      SET {challenge_col} = ?, last_submission = CURRENT_TIMESTAMP
                      WHERE team_id = ?''',
                  (score_data['score'], team_id))

        # Recalculate total
        c.execute('''UPDATE scores
                     SET total_score = p1_score + p2_score + p3_score + p4_score + p5_score + bonus_score
                     WHERE team_id = ?''',
                  (team_id,))

        # Log event
        c.execute('''INSERT INTO events (event_type, team_id, challenge, message)
                     VALUES (?, ?, ?, ?)''',
                  ('grading_complete', team_id, challenge,
                   f'Scored {score_data["score"]}/{score_data["max_score"]}'))

        conn.commit()
        conn.close()

        print(f"[Task] Completed grading submission {submission_id}: {score_data['score']}/{score_data['max_score']}")

        return {
            'success': True,
            'submission_id': submission_id,
            'score': score_data['score'],
            'max_score': score_data['max_score'],
            'details': score_data['details']
        }

    except Exception as e:
        print(f"[Task] Error grading submission {submission_id}: {e}")

        # Update submission with error
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        error_details = {
            'error': str(e),
            'breakdown': {},
            'errors': [str(e)],
            'warnings': []
        }

        c.execute('''UPDATE submissions
                     SET score = 0, details = ?, graded = TRUE
                     WHERE id = ?''',
                  (json.dumps(error_details), submission_id))

        conn.commit()
        conn.close()

        return {
            'success': False,
            'submission_id': submission_id,
            'error': str(e)
        }


def enqueue_grading(submission_id: int, filepath: str, challenge: str, team_id: int) -> dict:
    """
    Enqueue a grading job

    Returns:
        {
            'job_id': str,
            'status': 'queued',
            'submission_id': int
        }
    """
    if not RQ_AVAILABLE or not grading_queue:
        # Fallback: grade synchronously
        result = grade_submission_async(submission_id, filepath, challenge, team_id)
        return {
            'job_id': None,
            'status': 'completed',
            'submission_id': submission_id,
            'result': result
        }

    try:
        # Enqueue the job
        job = grading_queue.enqueue(
            grade_submission_async,
            submission_id,
            filepath,
            challenge,
            team_id,
            job_timeout='5m'  # 5 minute timeout
        )

        return {
            'job_id': job.id,
            'status': 'queued',
            'submission_id': submission_id
        }

    except Exception as e:
        print(f"[Tasks] Error enqueueing job: {e}")
        # Fallback: grade synchronously
        result = grade_submission_async(submission_id, filepath, challenge, team_id)
        return {
            'job_id': None,
            'status': 'completed',
            'submission_id': submission_id,
            'result': result
        }


def get_job_status(job_id: str) -> dict:
    """Get status of a grading job"""
    if not RQ_AVAILABLE or not grading_queue or not job_id:
        return {'status': 'unknown'}

    try:
        from rq.job import Job
        job = Job.fetch(job_id, connection=redis_conn)

        return {
            'job_id': job_id,
            'status': job.get_status(),
            'result': job.result if job.is_finished else None,
            'error': job.exc_info if job.is_failed else None
        }

    except Exception as e:
        return {
            'status': 'error',
            'error': str(e)
        }


def is_queue_available() -> bool:
    """Check if async queue is available"""
    return RQ_AVAILABLE and grading_queue is not None
