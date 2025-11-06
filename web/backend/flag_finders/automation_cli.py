#!/usr/bin/env python3
"""
Comprehensive Automation CLI - Unified interface for all automation features
"""

import asyncio
import argparse
from pathlib import Path
from typing import List
import sys

from .auto_watcher import AutoWatcher
from .auto_submitter import QueuedSubmitter
from .parallel_processor import ParallelProcessor, Priority
from .orchestrator import IntelligentOrchestrator


class AutomationCLI:
    """Unified CLI for all automation features"""
    
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create argument parser"""
        parser = argparse.ArgumentParser(
            description="🚀 CTF Flag Finding Automation - Rapid flag discovery system",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Watch directory for new files (auto-scan)
  %(prog)s watch /path/to/downloads --confidence 0.75

  # Parallel batch processing
  %(prog)s batch /path/to/challenges --workers 16

  # Full automation (watch + process + submit)
  %(prog)s auto /path/to/challenges --api-url https://ctf.example.com/api/submit --token TOKEN

  # Quick scan single file
  %(prog)s quick challenge.zip

  # Scan existing files then watch
  %(prog)s watch /downloads --scan-existing
            """
        )
        
        subparsers = parser.add_subparsers(dest='command', help='Command to run')
        
        # Watch command
        watch_parser = subparsers.add_parser('watch', help='Watch directories for new files')
        watch_parser.add_argument('paths', nargs='+', help='Directories to watch')
        watch_parser.add_argument('--confidence', type=float, default=0.65)
        watch_parser.add_argument('--scan-existing', action='store_true')
        watch_parser.add_argument('--auto-submit', action='store_true')
        watch_parser.add_argument('--api-url', help='CTF API URL for auto-submit')
        watch_parser.add_argument('--token', help='API token for auto-submit')
        
        # Batch command
        batch_parser = subparsers.add_parser('batch', help='Process files in parallel')
        batch_parser.add_argument('paths', nargs='+', help='Files or directories')
        batch_parser.add_argument('--workers', type=int, default=8)
        batch_parser.add_argument('--confidence', type=float, default=0.65)
        batch_parser.add_argument('--priority', choices=['critical', 'high', 'normal', 'low'], default='normal')
        batch_parser.add_argument('--recursive', action='store_true')
        
        # Auto command (full automation)
        auto_parser = subparsers.add_parser('auto', help='Full automation (watch + process + submit)')
        auto_parser.add_argument('paths', nargs='+', help='Directories to watch')
        auto_parser.add_argument('--api-url', required=True, help='CTF API URL')
        auto_parser.add_argument('--token', required=True, help='API token')
        auto_parser.add_argument('--team-id', help='Team ID')
        auto_parser.add_argument('--workers', type=int, default=8)
        auto_parser.add_argument('--confidence', type=float, default=0.75)
        auto_parser.add_argument('--scan-existing', action='store_true')
        
        # Quick command (fast single scan)
        quick_parser = subparsers.add_parser('quick', help='Quick scan single file')
        quick_parser.add_argument('file', help='File to scan')
        quick_parser.add_argument('--confidence', type=float, default=0.65)
        quick_parser.add_argument('--verbose', action='store_true')
        
        # Performance command
        perf_parser = subparsers.add_parser('perf', help='View performance analytics')
        perf_parser.add_argument('--detailed', action='store_true')
        
        return parser
    
    async def run(self, args=None):
        """Run CLI"""
        args = self.parser.parse_args(args)
        
        if not args.command:
            self.parser.print_help()
            return
        
        # Route to appropriate handler
        if args.command == 'watch':
            await self._run_watch(args)
        elif args.command == 'batch':
            await self._run_batch(args)
        elif args.command == 'auto':
            await self._run_auto(args)
        elif args.command == 'quick':
            await self._run_quick(args)
        elif args.command == 'perf':
            await self._run_perf(args)
    
    async def _run_watch(self, args):
        """Run watch mode"""
        print("\n🔍 WATCH MODE - Monitoring for new files")
        print("="*60)
        
        # Setup auto-submission if requested
        auto_submit = args.auto_submit and args.api_url and args.token
        
        # Create watcher
        watcher = AutoWatcher(
            watch_paths=args.paths,
            min_confidence=args.confidence,
            auto_submit=auto_submit
        )
        
        # Scan existing files if requested
        if args.scan_existing:
            print("Scanning existing files...")
            await watcher.scan_existing_files()
        
        # Start watching
        watcher.start()
        
        # Run forever
        try:
            watcher.run_forever()
        except KeyboardInterrupt:
            print("\n\nShutting down...")
            watcher.stop()
    
    async def _run_batch(self, args):
        """Run batch processing"""
        print("\n🚀 BATCH MODE - Parallel processing")
        print("="*60)
        
        # Map priority
        priority_map = {
            'critical': Priority.CRITICAL,
            'high': Priority.HIGH,
            'normal': Priority.NORMAL,
            'low': Priority.LOW,
        }
        
        # Create processor
        processor = ParallelProcessor(
            max_workers=args.workers,
            min_confidence=args.confidence
        )
        
        # Start processor
        processor.start()
        
        try:
            # Add paths
            for path_str in args.paths:
                path = Path(path_str)
                
                if path.is_file():
                    await processor.add_task(path, priority_map[args.priority])
                elif path.is_dir():
                    await processor.add_directory(
                        path,
                        priority_map[args.priority],
                        recursive=args.recursive
                    )
                else:
                    print(f"Warning: {path} does not exist")
            
            # Wait for completion
            await processor.wait_completion()
        
        except KeyboardInterrupt:
            print("\n\nShutting down...")
        finally:
            await processor.stop()
    
    async def _run_auto(self, args):
        """Run full automation"""
        print("\n🤖 FULL AUTOMATION MODE")
        print("="*60)
        print("Features: Watch + Process + Submit")
        print("="*60)
        
        # Create submitter
        submitter = QueuedSubmitter(
            api_url=args.api_url,
            api_token=args.token,
            team_id=args.team_id,
            min_confidence=args.confidence
        )
        
        submitter.start_worker()
        
        # Create callback for auto-submission
        async def submit_callback(filepath, results, metadata=None):
            for result in results:
                await submitter.queue_flag(result)
        
        # Create watcher with callback
        watcher = AutoWatcher(
            watch_paths=args.paths,
            min_confidence=args.confidence,
            auto_submit=False,  # We handle submission via callback
            callback=submit_callback
        )
        
        # Scan existing files if requested
        if args.scan_existing:
            print("Scanning existing files...")
            await watcher.scan_existing_files()
        
        # Start watching
        watcher.start()
        
        # Print status periodically
        async def print_status():
            while watcher.running:
                await asyncio.sleep(60)
                
                watch_stats = watcher.get_stats()
                submit_stats = submitter.get_stats()
                
                print(f"\n{'='*60}")
                print("STATUS UPDATE")
                print(f"{'='*60}")
                print(f"Files scanned:   {watch_stats['files_scanned']}")
                print(f"Flags found:     {watch_stats['flags_found']}")
                print(f"Flags submitted: {submit_stats['successful']}")
                print(f"Submit queue:    {submit_stats['queue_size']}")
                print(f"Success rate:    {submit_stats['success_rate']:.1%}")
                print(f"{'='*60}\n")
        
        status_task = asyncio.create_task(print_status())
        
        # Run forever
        try:
            watcher.run_forever()
        except KeyboardInterrupt:
            print("\n\nShutting down...")
        finally:
            status_task.cancel()
            watcher.stop()
            submitter.stop_worker()
            
            # Final stats
            print("\n\nFINAL STATISTICS")
            print("="*60)
            watch_stats = watcher.get_stats()
            submit_stats = submitter.get_stats()
            
            print(f"Files scanned:     {watch_stats['files_scanned']}")
            print(f"Flags found:       {watch_stats['flags_found']}")
            print(f"Flags submitted:   {submit_stats['successful']}")
            print(f"Submission failed: {submit_stats['failed']}")
            print(f"Success rate:      {submit_stats['success_rate']:.1%}")
            print(f"Total uptime:      {watch_stats['uptime_formatted']}")
            print("="*60)
    
    async def _run_quick(self, args):
        """Run quick scan"""
        filepath = Path(args.file)
        
        if not filepath.exists():
            print(f"Error: File not found: {filepath}")
            return
        
        print(f"\n⚡ QUICK SCAN: {filepath.name}")
        print("="*60)
        
        # Create orchestrator
        orchestrator = IntelligentOrchestrator()
        
        # Scan file
        content = filepath.read_bytes()
        results = await orchestrator.adaptive_scan(
            filepath,
            content,
            min_confidence=args.confidence
        )
        
        if results:
            print(f"\n🎯 FOUND {len(results)} FLAG(S):\n")
            
            for i, result in enumerate(results, 1):
                print(f"{i}. {result.flag}")
                print(f"   Confidence: {result.confidence:.2%}")
                print(f"   Finder: {result.finder}")
                
                if args.verbose:
                    print(f"   Location: {result.location}")
                    print(f"   Context: {result.context}")
                
                print()
        else:
            print("\n❌ No flags found")
        
        print("="*60)
    
    async def _run_perf(self, args):
        """Show performance analytics"""
        print("\n📊 PERFORMANCE ANALYTICS")
        print("="*60)
        
        # Create orchestrator and load stats
        orchestrator = IntelligentOrchestrator()
        report = orchestrator.get_performance_report()
        
        print(f"\nTotal finders: {report['total_finders']}")
        print("\nTop 10 Performers:")
        print("-"*60)
        
        for i, finder in enumerate(report['finders'][:10], 1):
            print(f"\n{i}. {finder['name']}")
            print(f"   Success Rate:     {finder['success_rate']}")
            print(f"   Avg Confidence:   {finder['avg_confidence']}")
            print(f"   Avg Runtime:      {finder['avg_runtime']}")
            print(f"   Priority Score:   {finder['priority_score']}")
            
            if args.detailed and finder['file_type_strengths']:
                print(f"   Best file types:  {', '.join(list(finder['file_type_strengths'].keys())[:3])}")
        
        print("\n" + "="*60)


async def main():
    """Main entry point"""
    cli = AutomationCLI()
    await cli.run()


if __name__ == '__main__':
    asyncio.run(main())

