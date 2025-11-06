#!/usr/bin/env python3
"""
Background Job Queue System
Uses Redis Queue (RQ) for async grading and heavy tasks
"""

import os
from typing import Optional, Dict
from pathlib import Path

try:
    import redis
    from rq import Queue, Worker, Connection
    from rq.job import Job
    RQ_AVAILABLE = True
except ImportError:
    RQ_AVAILABLE = False
    print("⚠️  Redis Queue not available (install redis and rq packages)")


class JobQueue:
    """Manage background jobs with RQ"""
    
    def __init__(self, redis_url: str = None):
        if not RQ_AVAILABLE:
            raise ImportError("Redis and RQ required for job queue")
        
        self.redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.conn = redis.from_url(self.redis_url)
        
        # Create queues with different priorities
        self.high_queue = Queue('high', connection=self.conn)
        self.default_queue = Queue('default', connection=self.conn)
        self.low_queue = Queue('low', connection=self.conn)
    
    def enqueue_grading(self, challenge: str, filepath: str, team_id: int, contest_id: int = 1) -> str:
        """
        Enqueue a grading job (high priority)
        
        Returns:
            job_id: Unique job identifier for polling
        """
        job = self.high_queue.enqueue(
            'grader_plugin.grade_submission',
            challenge,
            filepath,
            team_id,
            contest_id,
            job_timeout='5m',
            result_ttl=3600  # Keep result for 1 hour
        )
        
        return job.id
    
    def enqueue_pcap_parsing(self, pcap_path: str, output_csv_path: str) -> str:
        """
        Enqueue PCAP parsing job (medium priority)
        
        Returns:
            job_id: Job identifier
        """
        job = self.default_queue.enqueue(
            'pcap_parser.parse_pcap_to_csv',
            pcap_path,
            output_csv_path,
            job_timeout='10m',
            result_ttl=3600
        )
        
        return job.id
    
    def enqueue_similarity_check(self, challenge: str, uploads_dir: Path) -> str:
        """
        Enqueue similarity detection (low priority)
        
        Returns:
            job_id: Job identifier
        """
        job = self.low_queue.enqueue(
            'similarity_analyzer.detect_similar_submissions',
            challenge,
            uploads_dir,
            job_timeout='15m',
            result_ttl=7200
        )
        
        return job.id
    
    def get_job_status(self, job_id: str) -> Dict:
        """
        Get status of a background job
        
        Returns:
            {
                'id': 'job-123',
                'status': 'queued'|'started'|'finished'|'failed',
                'result': {...}  # if finished
                'error': '...'   # if failed
            }
        """
        try:
            job = Job.fetch(job_id, connection=self.conn)
            
            status_map = {
                'queued': 'queued',
                'started': 'started',
                'finished': 'finished',
                'failed': 'failed',
                'deferred': 'queued',
                'scheduled': 'queued'
            }
            
            return {
                'id': job.id,
                'status': status_map.get(job.get_status(), 'unknown'),
                'result': job.result if job.is_finished else None,
                'error': str(job.exc_info) if job.is_failed else None,
                'created_at': job.created_at.isoformat() if job.created_at else None,
                'started_at': job.started_at.isoformat() if job.started_at else None,
                'ended_at': job.ended_at.isoformat() if job.ended_at else None
            }
        
        except Exception as e:
            return {
                'id': job_id,
                'status': 'unknown',
                'error': str(e)
            }
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a queued or running job"""
        try:
            job = Job.fetch(job_id, connection=self.conn)
            job.cancel()
            return True
        except Exception:
            return False
    
    def get_queue_stats(self) -> Dict:
        """Get statistics about job queues"""
        return {
            'high': {
                'count': len(self.high_queue),
                'workers': Worker.count(queue=self.high_queue, connection=self.conn)
            },
            'default': {
                'count': len(self.default_queue),
                'workers': Worker.count(queue=self.default_queue, connection=self.conn)
            },
            'low': {
                'count': len(self.low_queue),
                'workers': Worker.count(queue=self.low_queue, connection=self.conn)
            }
        }


# Worker functions (called by RQ workers)

def grade_submission_worker(challenge: str, filepath: str, team_id: int, contest_id: int) -> Dict:
    """Worker function for grading submissions"""
    from grader_plugin import grade_submission
    return grade_submission(challenge, filepath, team_id, contest_id)


def parse_pcap_to_csv_worker(pcap_path: str, output_csv_path: str) -> Dict:
    """
    Worker function to parse PCAP to CSV using tshark
    
    Extracts: src_ip, dst_ip, protocol, dst_port
    """
    import subprocess
    import csv
    from pathlib import Path
    
    try:
        # Run tshark
        cmd = [
            'tshark',
            '-r', pcap_path,
            '-T', 'fields',
            '-e', 'ip.src',
            '-e', 'ip.dst',
            '-e', '_ws.col.Protocol',
            '-e', 'tcp.dstport',
            '-e', 'udp.dstport',
            '-E', 'header=y',
            '-E', 'separator=,'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode != 0:
            return {
                'success': False,
                'error': f'tshark failed: {result.stderr}'
            }
        
        # Parse and normalize output
        flows = []
        for line in result.stdout.strip().split('\n')[1:]:  # Skip header
            parts = line.split(',')
            if len(parts) >= 3:
                src, dst, proto = parts[0], parts[1], parts[2]
                port = parts[3] if len(parts) > 3 and parts[3] else (parts[4] if len(parts) > 4 else '')
                
                if src and dst:  # Valid flow
                    flows.append({
                        'src': src,
                        'dst': dst,
                        'proto': proto,
                        'port': port
                    })
        
        # Write to CSV
        output_path = Path(output_csv_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['src', 'dst', 'proto', 'port'])
            writer.writeheader()
            writer.writerows(flows)
        
        return {
            'success': True,
            'flows_count': len(flows),
            'output_path': str(output_path)
        }
    
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'error': 'PCAP parsing timed out (>5min)'
        }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


# Global queue instance (initialized by app)
job_queue: Optional[JobQueue] = None


def init_queue(redis_url: str = None):
    """Initialize job queue"""
    global job_queue
    if RQ_AVAILABLE:
        try:
            job_queue = JobQueue(redis_url)
            print(f"✅ Job queue initialized: {redis_url or 'redis://localhost:6379/0'}")
            return job_queue
        except Exception as e:
            print(f"⚠️  Failed to initialize job queue: {e}")
            return None
    else:
        print("⚠️  Job queue disabled (Redis/RQ not available)")
        return None


def get_queue() -> Optional[JobQueue]:
    """Get job queue instance"""
    return job_queue

