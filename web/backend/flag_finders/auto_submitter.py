#!/usr/bin/env python3
"""
Automated Flag Submitter - Submits flags to CTF platform automatically
Includes rate limiting, deduplication, and retry logic
"""

import asyncio
from typing import List, Dict, Optional, Set
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime
import json
import aiohttp
from collections import deque
import time

from .base import FlagResult


@dataclass
class SubmissionResult:
    """Result of a flag submission attempt"""
    flag: str
    success: bool
    timestamp: float
    response: Optional[Dict] = None
    error: Optional[str] = None
    attempts: int = 1


class FlagSubmitter:
    """
    Automated flag submission system with:
    - Rate limiting
    - Deduplication
    - Retry logic
    - Success tracking
    - Queue management
    """
    
    def __init__(
        self,
        api_url: str,
        api_token: str,
        team_id: Optional[str] = None,
        max_retries: int = 3,
        rate_limit_per_minute: int = 10,
        min_confidence: float = 0.85
    ):
        self.api_url = api_url
        self.api_token = api_token
        self.team_id = team_id
        self.max_retries = max_retries
        self.rate_limit_per_minute = rate_limit_per_minute
        self.min_confidence = min_confidence
        
        # Tracking
        self.submitted_flags: Set[str] = set()
        self.submission_history: List[SubmissionResult] = []
        self.submission_queue: asyncio.Queue = asyncio.Queue()
        
        # Rate limiting
        self.recent_submissions: deque = deque(maxlen=rate_limit_per_minute)
        
        # Statistics
        self.stats = {
            'total_submitted': 0,
            'successful': 0,
            'failed': 0,
            'duplicates_skipped': 0,
            'low_confidence_skipped': 0,
        }
    
    async def submit_flag(
        self,
        flag: str,
        confidence: float,
        source: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> SubmissionResult:
        """Submit a single flag with retry logic"""
        
        # Check if already submitted
        if flag in self.submitted_flags:
            self.stats['duplicates_skipped'] += 1
            print(f"[Submitter] Skipping duplicate: {flag}")
            return SubmissionResult(
                flag=flag,
                success=False,
                timestamp=time.time(),
                error="Duplicate flag"
            )
        
        # Check confidence threshold
        if confidence < self.min_confidence:
            self.stats['low_confidence_skipped'] += 1
            print(f"[Submitter] Skipping low confidence ({confidence:.2%}): {flag}")
            return SubmissionResult(
                flag=flag,
                success=False,
                timestamp=time.time(),
                error=f"Confidence {confidence:.2%} below threshold {self.min_confidence:.2%}"
            )
        
        # Apply rate limiting
        await self._apply_rate_limit()
        
        # Attempt submission with retries
        attempts = 0
        last_error = None
        
        while attempts < self.max_retries:
            attempts += 1
            
            try:
                result = await self._submit_to_api(flag, source, metadata)
                
                if result['success']:
                    self.submitted_flags.add(flag)
                    self.stats['total_submitted'] += 1
                    self.stats['successful'] += 1
                    
                    submission_result = SubmissionResult(
                        flag=flag,
                        success=True,
                        timestamp=time.time(),
                        response=result,
                        attempts=attempts
                    )
                    
                    self.submission_history.append(submission_result)
                    
                    print(f"[Submitter] ✓ Submitted successfully: {flag}")
                    return submission_result
                else:
                    last_error = result.get('error', 'Unknown error')
                    
                    # Don't retry if it's a duplicate or already solved
                    if 'duplicate' in last_error.lower() or 'already' in last_error.lower():
                        self.submitted_flags.add(flag)
                        break
            
            except Exception as e:
                last_error = str(e)
                print(f"[Submitter] Attempt {attempts} failed: {e}")
            
            if attempts < self.max_retries:
                await asyncio.sleep(2 ** attempts)  # Exponential backoff
        
        # All attempts failed
        self.stats['total_submitted'] += 1
        self.stats['failed'] += 1
        
        submission_result = SubmissionResult(
            flag=flag,
            success=False,
            timestamp=time.time(),
            error=last_error,
            attempts=attempts
        )
        
        self.submission_history.append(submission_result)
        
        print(f"[Submitter] ✗ Failed to submit after {attempts} attempts: {flag}")
        print(f"            Error: {last_error}")
        
        return submission_result
    
    async def _submit_to_api(
        self,
        flag: str,
        source: Optional[str],
        metadata: Optional[Dict]
    ) -> Dict:
        """Submit flag to CTF platform API"""
        headers = {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'flag': flag,
            'timestamp': datetime.now().isoformat(),
        }
        
        if self.team_id:
            payload['team_id'] = self.team_id
        
        if source:
            payload['source'] = source
        
        if metadata:
            payload['metadata'] = metadata
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                result = await response.json()
                result['success'] = response.status == 200
                return result
    
    async def _apply_rate_limit(self):
        """Apply rate limiting before submission"""
        now = time.time()
        
        # Remove old submissions (older than 1 minute)
        while self.recent_submissions and now - self.recent_submissions[0] > 60:
            self.recent_submissions.popleft()
        
        # If at limit, wait
        if len(self.recent_submissions) >= self.rate_limit_per_minute:
            wait_time = 60 - (now - self.recent_submissions[0])
            if wait_time > 0:
                print(f"[Submitter] Rate limit reached, waiting {wait_time:.1f}s...")
                await asyncio.sleep(wait_time)
        
        # Record this submission
        self.recent_submissions.append(now)
    
    async def submit_batch(self, results: List[FlagResult]) -> List[SubmissionResult]:
        """Submit multiple flags as a batch"""
        print(f"[Submitter] Submitting batch of {len(results)} flags...")
        
        # Sort by confidence (highest first)
        sorted_results = sorted(results, key=lambda r: r.confidence, reverse=True)
        
        # Submit each flag
        submission_results = []
        for result in sorted_results:
            submission = await self.submit_flag(
                flag=result.flag,
                confidence=result.confidence,
                source=result.finder,
                metadata={
                    'location': result.location,
                    'context': result.context
                }
            )
            submission_results.append(submission)
        
        return submission_results
    
    def get_stats(self) -> Dict:
        """Get submission statistics"""
        return {
            **self.stats,
            'success_rate': (
                self.stats['successful'] / self.stats['total_submitted']
                if self.stats['total_submitted'] > 0
                else 0.0
            ),
            'queue_size': self.submission_queue.qsize(),
            'unique_flags_submitted': len(self.submitted_flags),
        }
    
    def export_history(self, filepath: Path):
        """Export submission history to JSON"""
        history_data = [asdict(s) for s in self.submission_history]
        
        with open(filepath, 'w') as f:
            json.dump({
                'stats': self.get_stats(),
                'history': history_data,
                'export_time': datetime.now().isoformat()
            }, f, indent=2)
        
        print(f"[Submitter] History exported to {filepath}")


class QueuedSubmitter(FlagSubmitter):
    """
    Submitter with background queue processing
    Allows non-blocking flag submission
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.worker_task: Optional[asyncio.Task] = None
        self.running = False
    
    def start_worker(self):
        """Start background worker"""
        if not self.running:
            self.running = True
            self.worker_task = asyncio.create_task(self._process_queue())
            print("[Submitter] Background worker started")
    
    def stop_worker(self):
        """Stop background worker"""
        if self.running:
            self.running = False
            if self.worker_task:
                self.worker_task.cancel()
            print("[Submitter] Background worker stopped")
    
    async def queue_flag(self, result: FlagResult):
        """Add flag to submission queue"""
        await self.submission_queue.put(result)
        print(f"[Submitter] Queued flag: {result.flag} (confidence: {result.confidence:.2%})")
    
    async def _process_queue(self):
        """Process flags from queue"""
        print("[Submitter] Queue processor started")
        
        while self.running:
            try:
                # Get flag from queue (with timeout)
                try:
                    result = await asyncio.wait_for(
                        self.submission_queue.get(),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue
                
                # Submit flag
                await self.submit_flag(
                    flag=result.flag,
                    confidence=result.confidence,
                    source=result.finder,
                    metadata={
                        'location': result.location,
                        'context': result.context
                    }
                )
                
                self.submission_queue.task_done()
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Submitter] Queue processor error: {e}")
        
        print("[Submitter] Queue processor stopped")


async def main():
    """CLI for testing submitter"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Automated Flag Submitter"
    )
    parser.add_argument('--api-url', required=True, help='CTF API URL')
    parser.add_argument('--token', required=True, help='API token')
    parser.add_argument('--team-id', help='Team ID')
    parser.add_argument('--test', action='store_true', help='Test mode (dry run)')
    
    args = parser.parse_args()
    
    if args.test:
        print("Running in TEST MODE (no actual submissions)")
        args.api_url = "http://localhost:5000/api/test"
    
    # Create submitter
    submitter = QueuedSubmitter(
        api_url=args.api_url,
        api_token=args.token,
        team_id=args.team_id,
        min_confidence=0.85
    )
    
    # Test submission
    result = await submitter.submit_flag(
        flag="flag{test_submission}",
        confidence=0.95,
        source="test",
        metadata={'test': True}
    )
    
    print(f"\nSubmission result: {result}")
    print(f"Stats: {submitter.get_stats()}")


if __name__ == '__main__':
    asyncio.run(main())

