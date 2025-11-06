#!/usr/bin/env python3
"""
Parallel Flag Processor - Process multiple files simultaneously with priority queue
Maximizes throughput for rapid flag discovery
"""

import asyncio
from pathlib import Path
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import time
from queue import PriorityQueue
import heapq

from .orchestrator import IntelligentOrchestrator
from .base import FlagResult


class Priority(Enum):
    """Task priority levels"""
    CRITICAL = 1   # Process immediately
    HIGH = 2       # Process soon
    NORMAL = 3     # Standard priority
    LOW = 4        # Process when idle


@dataclass(order=True)
class ScanTask:
    """A prioritized scan task"""
    priority: int
    filepath: Path = field(compare=False)
    content: Optional[bytes] = field(default=None, compare=False)
    callback: Optional[Callable] = field(default=None, compare=False)
    added_time: float = field(default_factory=time.time, compare=False)
    metadata: Dict = field(default_factory=dict, compare=False)


class ParallelProcessor:
    """
    Process multiple files in parallel with intelligent prioritization
    """
    
    def __init__(
        self,
        max_workers: int = 8,
        min_confidence: float = 0.65,
        result_callback: Optional[Callable] = None
    ):
        self.max_workers = max_workers
        self.min_confidence = min_confidence
        self.result_callback = result_callback
        
        # Create orchestrator per worker (each maintains own stats)
        self.orchestrators = [
            IntelligentOrchestrator()
            for _ in range(max_workers)
        ]
        
        # Priority queue for tasks
        self.task_queue: List[ScanTask] = []
        self.queue_lock = asyncio.Lock()
        
        # Worker management
        self.workers: List[asyncio.Task] = []
        self.running = False
        
        # Statistics
        self.stats = {
            'tasks_queued': 0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'flags_found': 0,
            'total_scan_time': 0.0,
            'start_time': None,
        }
    
    async def add_task(
        self,
        filepath: Path,
        priority: Priority = Priority.NORMAL,
        content: Optional[bytes] = None,
        callback: Optional[Callable] = None,
        metadata: Optional[Dict] = None
    ):
        """Add a scan task to the queue"""
        task = ScanTask(
            priority=priority.value,
            filepath=filepath,
            content=content,
            callback=callback or self.result_callback,
            metadata=metadata or {}
        )
        
        async with self.queue_lock:
            heapq.heappush(self.task_queue, task)
            self.stats['tasks_queued'] += 1
        
        print(f"[Processor] Queued: {filepath.name} (priority: {priority.name})")
    
    async def add_batch(
        self,
        filepaths: List[Path],
        priority: Priority = Priority.NORMAL
    ):
        """Add multiple files as a batch"""
        print(f"[Processor] Adding batch of {len(filepaths)} files...")
        
        for filepath in filepaths:
            await self.add_task(filepath, priority)
    
    async def add_directory(
        self,
        directory: Path,
        priority: Priority = Priority.NORMAL,
        recursive: bool = True,
        pattern: str = "*"
    ):
        """Add all files in a directory"""
        if not directory.exists() or not directory.is_dir():
            print(f"[Processor] Error: {directory} is not a valid directory")
            return
        
        # Get all matching files
        if recursive:
            files = list(directory.rglob(pattern))
        else:
            files = list(directory.glob(pattern))
        
        # Filter to actual files
        files = [f for f in files if f.is_file()]
        
        print(f"[Processor] Found {len(files)} files in {directory}")
        await self.add_batch(files, priority)
    
    def start(self):
        """Start parallel processing"""
        if not self.running:
            self.running = True
            self.stats['start_time'] = time.time()
            
            # Start worker tasks
            for i in range(self.max_workers):
                worker = asyncio.create_task(self._worker(i))
                self.workers.append(worker)
            
            print(f"\n{'='*60}")
            print(f"🚀 PARALLEL PROCESSOR STARTED")
            print(f"{'='*60}")
            print(f"Workers: {self.max_workers}")
            print(f"Min confidence: {self.min_confidence:.0%}")
            print(f"{'='*60}\n")
    
    async def stop(self):
        """Stop all workers"""
        if self.running:
            self.running = False
            
            # Cancel all workers
            for worker in self.workers:
                worker.cancel()
            
            # Wait for workers to finish
            await asyncio.gather(*self.workers, return_exceptions=True)
            
            self.workers.clear()
            
            print(f"\n{'='*60}")
            print("🛑 PROCESSOR STOPPED")
            print(f"{'='*60}")
            self._print_stats()
            print(f"{'='*60}\n")
    
    async def _worker(self, worker_id: int):
        """Worker coroutine that processes tasks"""
        print(f"[Worker-{worker_id}] Started")
        orchestrator = self.orchestrators[worker_id]
        
        while self.running:
            task = None
            
            try:
                # Get next task from priority queue
                async with self.queue_lock:
                    if self.task_queue:
                        task = heapq.heappop(self.task_queue)
                
                if not task:
                    # No tasks available, wait a bit
                    await asyncio.sleep(0.1)
                    continue
                
                # Process task
                await self._process_task(task, orchestrator, worker_id)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[Worker-{worker_id}] Error: {e}")
                if task:
                    self.stats['tasks_failed'] += 1
        
        print(f"[Worker-{worker_id}] Stopped")
    
    async def _process_task(
        self,
        task: ScanTask,
        orchestrator: IntelligentOrchestrator,
        worker_id: int
    ):
        """Process a single scan task"""
        start_time = time.time()
        
        try:
            # Read content if not provided
            if task.content is None:
                if not task.filepath.exists():
                    print(f"[Worker-{worker_id}] File not found: {task.filepath}")
                    self.stats['tasks_failed'] += 1
                    return
                
                task.content = task.filepath.read_bytes()
            
            # Scan file
            print(f"[Worker-{worker_id}] Scanning: {task.filepath.name}")
            
            results = await orchestrator.adaptive_scan(
                task.filepath,
                task.content,
                min_confidence=self.min_confidence
            )
            
            scan_time = time.time() - start_time
            queue_time = start_time - task.added_time
            
            self.stats['tasks_completed'] += 1
            self.stats['total_scan_time'] += scan_time
            
            if results:
                self.stats['flags_found'] += len(results)
                
                print(f"\n{'='*60}")
                print(f"[Worker-{worker_id}] 🎯 FOUND {len(results)} FLAG(S)")
                print(f"File: {task.filepath.name}")
                print(f"Queue time: {queue_time:.2f}s | Scan time: {scan_time:.2f}s")
                print(f"{'='*60}")
                
                for i, result in enumerate(results, 1):
                    print(f"{i}. {result.flag} (confidence: {result.confidence:.2%})")
                
                print(f"{'='*60}\n")
                
                # Execute callback if provided
                if task.callback:
                    await task.callback(task.filepath, results, task.metadata)
            else:
                print(f"[Worker-{worker_id}] No flags in {task.filepath.name} ({scan_time:.2f}s)")
        
        except Exception as e:
            print(f"[Worker-{worker_id}] Error processing {task.filepath}: {e}")
            self.stats['tasks_failed'] += 1
    
    def get_stats(self) -> Dict:
        """Get processor statistics"""
        stats = self.stats.copy()
        
        if stats['start_time']:
            uptime = time.time() - stats['start_time']
            stats['uptime_seconds'] = uptime
            stats['tasks_per_minute'] = (
                stats['tasks_completed'] / (uptime / 60)
                if uptime > 0 else 0
            )
            stats['flags_per_hour'] = (
                stats['flags_found'] / (uptime / 3600)
                if uptime > 0 else 0
            )
            stats['avg_scan_time'] = (
                stats['total_scan_time'] / stats['tasks_completed']
                if stats['tasks_completed'] > 0 else 0
            )
        
        stats['queue_size'] = len(self.task_queue)
        stats['active_workers'] = len(self.workers)
        
        return stats
    
    def _print_stats(self):
        """Print current statistics"""
        stats = self.get_stats()
        
        print(f"Tasks queued:    {stats['tasks_queued']}")
        print(f"Tasks completed: {stats['tasks_completed']}")
        print(f"Tasks failed:    {stats['tasks_failed']}")
        print(f"Flags found:     {stats['flags_found']}")
        
        if 'uptime_seconds' in stats:
            print(f"Uptime:          {stats['uptime_seconds']:.0f}s")
            print(f"Throughput:      {stats['tasks_per_minute']:.1f} tasks/min")
            print(f"Flag rate:       {stats['flags_per_hour']:.1f} flags/hour")
            print(f"Avg scan time:   {stats['avg_scan_time']:.2f}s")
    
    async def wait_completion(self):
        """Wait for all tasks to complete"""
        while True:
            async with self.queue_lock:
                if not self.task_queue:
                    # Check if any workers are still processing
                    await asyncio.sleep(1)
                    if not self.task_queue:
                        break
            
            await asyncio.sleep(0.5)
        
        print("[Processor] All tasks completed")


async def main():
    """CLI for parallel processor"""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Parallel Flag Processor - Process files rapidly"
    )
    parser.add_argument(
        'paths',
        nargs='+',
        help='Files or directories to process'
    )
    parser.add_argument(
        '--workers',
        type=int,
        default=8,
        help='Number of parallel workers (default: 8)'
    )
    parser.add_argument(
        '--confidence',
        type=float,
        default=0.65,
        help='Minimum confidence threshold (default: 0.65)'
    )
    parser.add_argument(
        '--priority',
        choices=['critical', 'high', 'normal', 'low'],
        default='normal',
        help='Task priority (default: normal)'
    )
    parser.add_argument(
        '--recursive',
        action='store_true',
        help='Recursively process directories'
    )
    
    args = parser.parse_args()
    
    # Map priority string to enum
    priority_map = {
        'critical': Priority.CRITICAL,
        'high': Priority.HIGH,
        'normal': Priority.NORMAL,
        'low': Priority.LOW,
    }
    priority = priority_map[args.priority]
    
    # Create processor
    processor = ParallelProcessor(
        max_workers=args.workers,
        min_confidence=args.confidence
    )
    
    # Start processor
    processor.start()
    
    # Add paths
    for path_str in args.paths:
        path = Path(path_str)
        
        if path.is_file():
            await processor.add_task(path, priority)
        elif path.is_dir():
            await processor.add_directory(path, priority, recursive=args.recursive)
        else:
            print(f"[Processor] Warning: {path} does not exist")
    
    # Wait for completion
    try:
        await processor.wait_completion()
    except KeyboardInterrupt:
        print("\n[Processor] Interrupted by user")
    finally:
        await processor.stop()


if __name__ == '__main__':
    asyncio.run(main())

