#!/usr/bin/env python3
"""
Flag Finder CLI Tool
Standalone command-line interface for flag detection
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from typing import List
import time

# Import flag finder system
from flag_finders.core import (
    FlagFinderRegistry,
    parallel_find_flags,
    deduplicate_flags,
    init_flag_finders
)


def format_results_table(results: List) -> str:
    """Format results as ASCII table"""
    if not results:
        return "No flags found."
    
    output = []
    output.append("\n" + "=" * 100)
    output.append(f"{'FLAG':<40} {'CONFIDENCE':<12} {'SOURCE':<20} {'LOCATION':<28}")
    output.append("=" * 100)
    
    for result in results:
        flag = result.flag[:37] + "..." if len(result.flag) > 40 else result.flag
        conf = f"{result.confidence:.2f}"
        source = result.finder_name[:17] + "..." if len(result.finder_name) > 20 else result.finder_name
        loc = result.location[:25] + "..." if len(result.location) > 28 else result.location
        
        output.append(f"{flag:<40} {conf:<12} {source:<20} {loc:<28}")
    
    output.append("=" * 100)
    output.append(f"\nTotal: {len(results)} unique flags found\n")
    
    return "\n".join(output)


def format_results_json(results: List) -> str:
    """Format results as JSON"""
    return json.dumps([r.to_dict() for r in results], indent=2)


def format_results_csv(results: List) -> str:
    """Format results as CSV"""
    output = ["flag,confidence,finder,location,context"]
    for r in results:
        context = r.context.replace('"', '""').replace('\n', ' ')[:100]
        output.append(f'"{r.flag}",{r.confidence},"{r.finder_name}","{r.location}","{context}"')
    return "\n".join(output)


async def scan_file(filepath: Path, registry: FlagFinderRegistry, args) -> List:
    """Scan a single file"""
    print(f"\n🔍 Scanning: {filepath}")
    
    start = time.time()
    results_by_finder = await parallel_find_flags(filepath, registry)
    elapsed = time.time() - start
    
    # Deduplicate
    unique_flags = deduplicate_flags(results_by_finder)
    
    print(f"✓ Found {len(unique_flags)} flags in {elapsed:.2f}s")
    
    if args.verbose:
        for finder, flags in results_by_finder.items():
            if flags:
                print(f"  - {finder}: {len(flags)} flags")
    
    return unique_flags


async def scan_directory(dirpath: Path, registry: FlagFinderRegistry, args) -> List:
    """Scan all files in a directory"""
    all_results = []
    
    # Find all files
    files = []
    for ext in ['*.yaml', '*.yml', '*.csv', '*.txt', '*.log', '*.json', '*.xml']:
        files.extend(dirpath.rglob(ext))
    
    print(f"\n📁 Found {len(files)} files to scan in {dirpath}")
    
    for filepath in files:
        results = await scan_file(filepath, registry, args)
        all_results.extend(results)
    
    return all_results


def main():
    parser = argparse.ArgumentParser(
        description="Parallel AI-Powered Flag Finder - Scan files for CTF flags",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan single file
  python flag_finder_cli.py submission.yaml
  
  # Scan directory
  python flag_finder_cli.py ./submissions/ -r
  
  # JSON output
  python flag_finder_cli.py file.txt -f json > flags.json
  
  # Show verbose details
  python flag_finder_cli.py file.yaml -v
  
  # List available finders
  python flag_finder_cli.py --list-finders
        """
    )
    
    parser.add_argument(
        'path',
        type=str,
        nargs='?',
        help='File or directory to scan'
    )
    
    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Scan directory recursively'
    )
    
    parser.add_argument(
        '-f', '--format',
        choices=['table', 'json', 'csv'],
        default='table',
        help='Output format (default: table)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show verbose output'
    )
    
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output file (default: stdout)'
    )
    
    parser.add_argument(
        '--list-finders',
        action='store_true',
        help='List all available flag finders'
    )
    
    parser.add_argument(
        '--min-confidence',
        type=float,
        default=0.0,
        help='Minimum confidence threshold (0.0-1.0)'
    )
    
    args = parser.parse_args()
    
    # Initialize flag finders
    finders_dir = Path(__file__).parent / 'flag_finders'
    registry = init_flag_finders(finders_dir)
    
    # List finders and exit
    if args.list_finders:
        print("\n📋 Available Flag Finders:")
        print("=" * 70)
        for finder in registry.finders.values():
            status = "✓" if finder.enabled else "✗"
            exts = f" ({', '.join(finder.supported_extensions)})" if finder.supported_extensions else " (all files)"
            print(f"  {status} {finder.name:<30} priority={finder.priority}{exts}")
        print("=" * 70)
        print(f"\nTotal: {len(registry.finders)} finders ({sum(1 for f in registry.finders.values() if f.enabled)} enabled)\n")
        return
    
    # Require path if not listing
    if not args.path:
        parser.print_help()
        sys.exit(1)
    
    # Scan files
    path = Path(args.path)
    
    if not path.exists():
        print(f"❌ Error: Path not found: {path}")
        sys.exit(1)
    
    try:
        if path.is_file():
            results = asyncio.run(scan_file(path, registry, args))
        elif path.is_dir():
            if not args.recursive:
                print("❌ Error: Use -r flag to scan directories")
                sys.exit(1)
            results = asyncio.run(scan_directory(path, registry, args))
        else:
            print(f"❌ Error: Invalid path: {path}")
            sys.exit(1)
        
        # Filter by confidence
        if args.min_confidence > 0:
            before = len(results)
            results = [r for r in results if r.confidence >= args.min_confidence]
            if args.verbose:
                print(f"Filtered: {before} → {len(results)} flags (min confidence: {args.min_confidence})")
        
        # Format output
        if args.format == 'json':
            output = format_results_json(results)
        elif args.format == 'csv':
            output = format_results_csv(results)
        else:
            output = format_results_table(results)
        
        # Write output
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output)
            print(f"\n✓ Results written to: {args.output}")
        else:
            print(output)
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Scan interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        if args.verbose:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

