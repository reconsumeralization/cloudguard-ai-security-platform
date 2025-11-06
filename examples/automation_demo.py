#!/usr/bin/env python3
"""
Automation System Demo
Demonstrates automated flag finding with file watching and batch processing
"""

import sys
import os
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'web', 'backend'))

from flag_finders.auto_watcher import FileWatcher
from flag_finders.parallel_processor import ParallelProcessor
from flag_finders.cache_manager import CacheManager


def demo_file_watcher():
    """Demo: Automated file monitoring"""
    print("=" * 60)
    print("Demo 1: File Watcher")
    print("=" * 60)
    print("\nThis demo watches a directory for new files and auto-scans them.")
    print("Create some test files in ./demo_challenges/ to see it in action!\n")
    
    # Create demo directory
    demo_dir = Path("./demo_challenges")
    demo_dir.mkdir(exist_ok=True)
    
    # Create initial test file
    test_file = demo_dir / "initial_challenge.txt"
    test_file.write_text("Welcome! FLAG{watcher_demo_111}")
    
    # Initialize watcher
    watcher = FileWatcher(
        watch_paths=[str(demo_dir)],
        auto_submit=False,  # Don't actually submit
        min_confidence=0.65,
        debounce_seconds=1.0
    )
    
    # Add callback
    def on_flag(result):
        print(f"\n  🎉 FLAG FOUND: {result.flag}")
        print(f"     File: {result.metadata.get('file_path', 'unknown')}")
        print(f"     Confidence: {result.confidence:.2f}")
    
    watcher.on("flag_found", on_flag)
    
    print(f"Watching directory: {demo_dir}")
    print("Press Ctrl+C to stop\n")
    
    # Start watching
    watcher.start()
    
    try:
        # Create some test files
        time.sleep(2)
        print("\nCreating test file 2...")
        (demo_dir / "test2.txt").write_text("FLAG{watcher_demo_222}")
        
        time.sleep(2)
        print("\nCreating test file 3 (encoded)...")
        (demo_dir / "test3.txt").write_text("RkxBR3t3YXRjaGVyX2RlbW9fMzMzfQ==")
        
        # Keep running until interrupted
        print("\nWatcher is running. Create more files or press Ctrl+C to stop.")
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\nStopping watcher...")
        watcher.stop()
        
        # Show statistics
        stats = watcher.get_stats()
        print(f"\nStatistics:")
        print(f"  Files scanned: {stats.get('files_scanned', 0)}")
        print(f"  Flags found: {stats.get('flags_found', 0)}")
        print(f"  Scan time: {stats.get('total_scan_time', 0):.2f}s")


def demo_parallel_processing():
    """Demo: Batch processing with parallel workers"""
    print("\n" + "=" * 60)
    print("Demo 2: Parallel Batch Processing")
    print("=" * 60)
    print("\nProcessing multiple files in parallel...\n")
    
    # Create test directory
    demo_dir = Path("./demo_batch")
    demo_dir.mkdir(exist_ok=True)
    
    # Create test files
    test_files = []
    for i in range(10):
        file_path = demo_dir / f"challenge_{i+1}.txt"
        file_path.write_text(f"Challenge {i+1}: FLAG{{batch_demo_{i+1:03d}}}")
        test_files.append(str(file_path))
    
    print(f"Created {len(test_files)} test files")
    
    # Initialize processor
    processor = ParallelProcessor(workers=4)
    
    # Add files with priorities
    print("\nAdding files to processing queue...")
    for i, file_path in enumerate(test_files):
        priority = "high" if i < 3 else "normal"
        processor.add_task(file_path, priority=priority)
        print(f"  Added: {Path(file_path).name} (priority: {priority})")
    
    # Process all
    print("\nProcessing...")
    start_time = time.time()
    results = processor.process_all()
    elapsed = time.time() - start_time
    
    # Display results
    print(f"\nCompleted in {elapsed:.2f} seconds")
    print(f"\nResults:")
    
    total_flags = 0
    for file_path, flags in results.items():
        file_name = Path(file_path).name
        print(f"\n  {file_name}:")
        for flag in flags:
            print(f"    ✓ {flag.flag} (confidence: {flag.confidence:.2f})")
            total_flags += 1
    
    print(f"\nTotal flags found: {total_flags}")
    print(f"Average time per file: {elapsed / len(test_files):.3f}s")


def demo_caching():
    """Demo: Smart caching and deduplication"""
    print("\n" + "=" * 60)
    print("Demo 3: Smart Caching")
    print("=" * 60)
    print("\nDemonstrating cache efficiency...\n")
    
    # Create test directory
    demo_dir = Path("./demo_cache")
    demo_dir.mkdir(exist_ok=True)
    
    # Create test file
    test_file = demo_dir / "cached_challenge.txt"
    test_file.write_text("FLAG{cache_demo_123}")
    
    # Initialize cache
    cache = CacheManager(cache_dir=".demo_cache")
    cache.enable_deduplication()
    
    from flag_finders.core import FlagFinderEngine
    engine = FlagFinderEngine()
    
    # First scan (no cache)
    print("First scan (no cache)...")
    start_time = time.time()
    
    if cache.has_result(str(test_file)):
        results = cache.get_result(str(test_file))
        print("  [From cache]")
    else:
        results = engine.scan_file(str(test_file))
        cache.store_result(str(test_file), results)
        print("  [Scanned and cached]")
    
    first_scan_time = time.time() - start_time
    print(f"  Time: {first_scan_time:.3f}s")
    print(f"  Flags found: {len(results)}")
    
    # Second scan (with cache)
    print("\nSecond scan (with cache)...")
    start_time = time.time()
    
    if cache.has_result(str(test_file)):
        results = cache.get_result(str(test_file))
        print("  [From cache]")
    else:
        results = engine.scan_file(str(test_file))
        cache.store_result(str(test_file), results)
        print("  [Scanned and cached]")
    
    second_scan_time = time.time() - start_time
    print(f"  Time: {second_scan_time:.3f}s")
    print(f"  Flags found: {len(results)}")
    
    # Show improvement
    if second_scan_time > 0:
        speedup = first_scan_time / second_scan_time
        print(f"\nSpeedup: {speedup:.1f}x faster with cache!")
    
    # Test deduplication
    print("\nTesting deduplication...")
    duplicate_file = demo_dir / "duplicate_challenge.txt"
    duplicate_file.write_text("FLAG{cache_demo_123}")  # Same content
    
    file_hash_1 = cache.get_file_hash(str(test_file))
    file_hash_2 = cache.get_file_hash(str(duplicate_file))
    
    if file_hash_1 == file_hash_2:
        print(f"  ✓ Files are identical (hash: {file_hash_1[:16]}...)")
        print(f"  ✓ Deduplication will avoid re-scanning")
    
    # Cache statistics
    stats = cache.get_stats()
    print(f"\nCache statistics:")
    print(f"  Entries: {stats.get('total_entries', 0)}")
    print(f"  Hit rate: {stats.get('hit_rate', 0):.1%}")
    print(f"  Size: {stats.get('cache_size_mb', 0):.2f} MB")


def main():
    """Run automation demos"""
    print("\n" + "=" * 60)
    print("AUTOMATION SYSTEM - DEMO")
    print("=" * 60)
    print("\nThis demo showcases automated flag finding capabilities:")
    print("  1. File Watcher - Real-time monitoring")
    print("  2. Parallel Processing - Batch scanning")
    print("  3. Smart Caching - Performance optimization")
    print()
    
    try:
        choice = input("Which demo would you like to run? (1/2/3/all): ").strip()
        
        if choice == "1":
            demo_file_watcher()
        elif choice == "2":
            demo_parallel_processing()
        elif choice == "3":
            demo_caching()
        elif choice.lower() == "all":
            demo_parallel_processing()
            input("\nPress Enter to continue to caching demo...")
            demo_caching()
            input("\nPress Enter to start file watcher demo...")
            demo_file_watcher()
        else:
            print("Invalid choice. Please run again with 1, 2, 3, or 'all'.")
        
        print("\n" + "=" * 60)
        print("Demo completed!")
        print("=" * 60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

