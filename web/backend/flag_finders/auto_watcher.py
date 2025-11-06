#!/usr/bin/env python3
"""
Automated File Watcher - Triggers flag finding on new files
Monitors directories and automatically scans new/modified files
"""

import asyncio
from pathlib import Path
from typing import Set, Dict, List, Optional, Callable
import time
import hashlib
import json
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from .orchestrator import IntelligentOrchestrator
from .base import FlagResult


class FlagFileHandler(FileSystemEventHandler):
    """Handles file system events and triggers scans"""
    
    def __init__(
        self,
        orchestrator: IntelligentOrchestrator,
        callback: Optional[Callable] = None,
        min_confidence: float = 0.65,
        auto_submit: bool = False,
        ignore_patterns: Optional[List[str]] = None
    ):
        super().__init__()
        self.orchestrator = orchestrator
        self.callback = callback
        self.min_confidence = min_confidence
        self.auto_submit = auto_submit
        self.ignore_patterns = ignore_patterns or [
            '*.log', '*.tmp', '*~', '.git/*', '__pycache__/*',
            '*.pyc', '.DS_Store', 'Thumbs.db'
        ]
        
        # Track processed files to avoid duplicates
        self.processed_hashes: Set[str] = set()
        self.processing_queue: asyncio.Queue = asyncio.Queue()
        
        # Statistics
        self.stats = {
            'files_scanned': 0,
            'flags_found': 0,
            'start_time': time.time(),
            'last_flag_time': None,
        }
    
    def on_created(self, event: FileSystemEvent):
        """Triggered when a new file is created"""
        if not event.is_directory and self._should_process(event.src_path):
            print(f"[Watcher] New file detected: {event.src_path}")
            asyncio.create_task(self._scan_file(Path(event.src_path)))
    
    def on_modified(self, event: FileSystemEvent):
        """Triggered when a file is modified"""
        if not event.is_directory and self._should_process(event.src_path):
            print(f"[Watcher] File modified: {event.src_path}")
            asyncio.create_task(self._scan_file(Path(event.src_path)))
    
    def _should_process(self, filepath: str) -> bool:
        """Check if file should be processed"""
        path = Path(filepath)
        
        # Check ignore patterns
        for pattern in self.ignore_patterns:
            if path.match(pattern):
                return False
        
        # Check if file exists and is readable
        if not path.exists() or not path.is_file():
            return False
        
        # Check minimum size (avoid empty files)
        try:
            if path.stat().st_size < 10:  # Less than 10 bytes
                return False
        except:
            return False
        
        return True
    
    async def _scan_file(self, filepath: Path):
        """Scan a file for flags"""
        try:
            # Read file content
            content = filepath.read_bytes()
            
            # Calculate hash to avoid re-processing
            file_hash = hashlib.sha256(content).hexdigest()
            
            if file_hash in self.processed_hashes:
                print(f"[Watcher] Skipping already processed file: {filepath}")
                return
            
            self.processed_hashes.add(file_hash)
            
            # Scan with intelligent orchestrator
            start_time = time.time()
            results = await self.orchestrator.adaptive_scan(
                filepath,
                content,
                min_confidence=self.min_confidence
            )
            
            scan_time = time.time() - start_time
            self.stats['files_scanned'] += 1
            
            if results:
                self.stats['flags_found'] += len(results)
                self.stats['last_flag_time'] = time.time()
                
                print(f"\n{'='*60}")
                print(f"🎯 FOUND {len(results)} FLAG(S) in {filepath.name}")
                print(f"   Scan time: {scan_time:.2f}s")
                print(f"{'='*60}")
                
                for i, result in enumerate(results, 1):
                    print(f"{i}. {result.flag}")
                    print(f"   Confidence: {result.confidence:.2%} | Finder: {result.finder}")
                    print(f"   Context: {result.context}")
                
                print(f"{'='*60}\n")
                
                # Execute callback if provided
                if self.callback:
                    await self.callback(filepath, results)
                
                # Auto-submit if enabled
                if self.auto_submit:
                    await self._auto_submit_flags(filepath, results)
            else:
                print(f"[Watcher] No flags found in {filepath.name} ({scan_time:.2f}s)")
        
        except Exception as e:
            print(f"[Watcher] Error scanning {filepath}: {e}")
    
    async def _auto_submit_flags(self, filepath: Path, results: List[FlagResult]):
        """Automatically submit high-confidence flags"""
        for result in results:
            if result.confidence >= 0.85:  # Only auto-submit high confidence
                print(f"[Auto-Submit] Submitting flag: {result.flag}")
                # TODO: Integrate with CTF platform API
                # await submit_flag_to_platform(result.flag)
    
    def get_stats(self) -> Dict:
        """Get watcher statistics"""
        uptime = time.time() - self.stats['start_time']
        
        return {
            'files_scanned': self.stats['files_scanned'],
            'flags_found': self.stats['flags_found'],
            'uptime_seconds': uptime,
            'uptime_formatted': self._format_uptime(uptime),
            'flags_per_hour': (self.stats['flags_found'] / (uptime / 3600)) if uptime > 0 else 0,
            'last_flag': self._format_last_flag_time(),
        }
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime as human-readable string"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours}h {minutes}m {secs}s"
    
    def _format_last_flag_time(self) -> str:
        """Format last flag time"""
        if not self.stats['last_flag_time']:
            return "Never"
        
        elapsed = time.time() - self.stats['last_flag_time']
        if elapsed < 60:
            return f"{int(elapsed)}s ago"
        elif elapsed < 3600:
            return f"{int(elapsed / 60)}m ago"
        else:
            return f"{int(elapsed / 3600)}h ago"


class AutoWatcher:
    """
    Automated file watcher for CTF flag hunting
    Monitors directories and triggers intelligent scans
    """
    
    def __init__(
        self,
        watch_paths: List[Path],
        min_confidence: float = 0.65,
        auto_submit: bool = False,
        callback: Optional[Callable] = None
    ):
        self.watch_paths = [Path(p) for p in watch_paths]
        self.min_confidence = min_confidence
        self.auto_submit = auto_submit
        self.callback = callback
        
        self.orchestrator = IntelligentOrchestrator()
        self.observer = Observer()
        self.handler = None
        self.running = False
    
    def start(self):
        """Start watching directories"""
        self.handler = FlagFileHandler(
            self.orchestrator,
            callback=self.callback,
            min_confidence=self.min_confidence,
            auto_submit=self.auto_submit
        )
        
        # Schedule observers for each watch path
        for path in self.watch_paths:
            if path.exists():
                self.observer.schedule(self.handler, str(path), recursive=True)
                print(f"[Watcher] Monitoring: {path}")
            else:
                print(f"[Watcher] Warning: Path does not exist: {path}")
        
        self.observer.start()
        self.running = True
        
        print(f"\n{'='*60}")
        print("🔍 AUTOMATED FLAG WATCHER STARTED")
        print(f"{'='*60}")
        print(f"Watching {len(self.watch_paths)} director{'y' if len(self.watch_paths) == 1 else 'ies'}")
        print(f"Min confidence: {self.min_confidence:.0%}")
        print(f"Auto-submit: {'✓ Enabled' if self.auto_submit else '✗ Disabled'}")
        print(f"{'='*60}\n")
    
    def stop(self):
        """Stop watching"""
        if self.running:
            self.observer.stop()
            self.observer.join()
            self.running = False
            
            print(f"\n{'='*60}")
            print("🛑 WATCHER STOPPED")
            print(f"{'='*60}")
            
            if self.handler:
                stats = self.handler.get_stats()
                print(f"Files scanned: {stats['files_scanned']}")
                print(f"Flags found: {stats['flags_found']}")
                print(f"Uptime: {stats['uptime_formatted']}")
                print(f"{'='*60}\n")
    
    def get_stats(self) -> Dict:
        """Get current statistics"""
        if self.handler:
            return self.handler.get_stats()
        return {}
    
    async def scan_existing_files(self):
        """Scan existing files in watch directories"""
        print("[Watcher] Scanning existing files...")
        
        all_files = []
        for path in self.watch_paths:
            if path.is_dir():
                all_files.extend(path.rglob('*'))
            elif path.is_file():
                all_files.append(path)
        
        # Filter to actual files
        files = [f for f in all_files if f.is_file()]
        
        print(f"[Watcher] Found {len(files)} existing files to scan")
        
        # Scan each file
        for filepath in files:
            if self.handler and self.handler._should_process(str(filepath)):
                await self.handler._scan_file(filepath)
    
    def run_forever(self):
        """Run watcher indefinitely"""
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[Watcher] Received interrupt signal")
            self.stop()


async def main():
    """CLI for automated watcher"""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Automated Flag Watcher - Monitor directories for new CTF files"
    )
    parser.add_argument(
        'paths',
        nargs='+',
        help='Directories or files to watch'
    )
    parser.add_argument(
        '--confidence',
        type=float,
        default=0.65,
        help='Minimum confidence threshold (default: 0.65)'
    )
    parser.add_argument(
        '--auto-submit',
        action='store_true',
        help='Automatically submit high-confidence flags'
    )
    parser.add_argument(
        '--scan-existing',
        action='store_true',
        help='Scan existing files before watching'
    )
    parser.add_argument(
        '--stats-interval',
        type=int,
        default=300,
        help='Print stats every N seconds (default: 300)'
    )
    
    args = parser.parse_args()
    
    # Create watcher
    watcher = AutoWatcher(
        watch_paths=args.paths,
        min_confidence=args.confidence,
        auto_submit=args.auto_submit
    )
    
    # Scan existing files if requested
    if args.scan_existing:
        await watcher.scan_existing_files()
    
    # Start watching
    watcher.start()
    
    # Print stats periodically
    async def print_stats():
        while watcher.running:
            await asyncio.sleep(args.stats_interval)
            if watcher.running:
                stats = watcher.get_stats()
                print(f"\n[Stats] Files: {stats['files_scanned']} | "
                      f"Flags: {stats['flags_found']} | "
                      f"Rate: {stats['flags_per_hour']:.1f}/hr | "
                      f"Uptime: {stats['uptime_formatted']}")
    
    # Run stats task
    stats_task = asyncio.create_task(print_stats())
    
    # Run forever
    try:
        watcher.run_forever()
    finally:
        stats_task.cancel()


if __name__ == '__main__':
    asyncio.run(main())

