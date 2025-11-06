#!/usr/bin/env python3
"""
Google Dork CLI Tool
Command-line interface for Google Dork database

⚠️  ETHICAL USE ONLY - See README for legal guidelines
"""

import argparse
import sys
from pathlib import Path

from google_dorks import (
    GoogleDorkDatabase,
    DorkScanner,
    DorkCategory,
    ETHICAL_WARNING
)


def list_dorks(args):
    """List available dorks"""
    db = GoogleDorkDatabase()
    
    if args.category:
        try:
            category = DorkCategory(args.category)
            dorks = db.get_by_category(category)
            print(f"\n📋 {category.value.upper()} Dorks: {len(dorks)}\n")
        except ValueError:
            print(f"❌ Invalid category: {args.category}")
            print(f"Available: {', '.join(c.value for c in DorkCategory)}")
            return
    elif args.search:
        dorks = db.search_dorks(args.search)
        print(f"\n🔍 Search results for '{args.search}': {len(dorks)}\n")
    elif args.high_confidence:
        dorks = db.get_high_confidence(args.min_confidence)
        print(f"\n⭐ High-Confidence Dorks (>={args.min_confidence:.0%}): {len(dorks)}\n")
    else:
        dorks = db.dorks
        print(f"\n📊 All Google Dorks: {len(dorks)}\n")
    
    for dork in dorks:
        print(f"[{dork.id:3d}] {dork.description}")
        print(f"      Category: {dork.category.value}")
        print(f"      Query: {dork.query}")
        print(f"      Confidence: {dork.confidence:.0%}")
        print()


def generate_queries(args):
    """Generate dork queries"""
    scanner = DorkScanner()
    
    if args.target:
        print(f"\n🎯 Generating dorks for target: {args.target}\n")
        queries = scanner.generate_queries(args.target)
    elif args.challenge:
        print(f"\n🏁 Generating CTF queries for challenge: {args.challenge}\n")
        queries = scanner.generate_ctf_queries(args.challenge)
    else:
        print("\n📋 Generating all base queries\n")
        queries = scanner.generate_queries()
    
    for i, query in enumerate(queries, 1):
        print(f"{i:3d}. {query}")
    
    print(f"\nTotal queries: {len(queries)}")
    
    if args.output:
        with open(args.output, 'w') as f:
            f.write('\n'.join(queries))
        print(f"\n✓ Saved to: {args.output}")


def export_dorks(args):
    """Export dorks to file"""
    scanner = DorkScanner()
    
    format = args.format or Path(args.output).suffix[1:]
    if format not in ['txt', 'json', 'csv']:
        print(f"❌ Unsupported format: {format}")
        print("Supported: txt, json, csv")
        return
    
    scanner.export_dorks(args.output, format)
    print(f"\n✓ Exported {len(scanner.db.dorks)} dorks to {args.output} ({format} format)")


def show_guidelines(args):
    """Show ethical guidelines"""
    scanner = DorkScanner()
    guidelines = scanner.get_ethical_guidelines()
    
    print("\n" + "=" * 70)
    print("ETHICAL USAGE GUIDELINES")
    print("=" * 70)
    
    print("\n✅ LEGAL Uses:")
    for item in guidelines["LEGAL"]:
        print(f"  {item}")
    
    print("\n❌ ILLEGAL Uses:")
    for item in guidelines["ILLEGAL"]:
        print(f"  {item}")
    
    print("\n📜 Relevant Laws:")
    for law in guidelines["LAWS"]:
        print(f"  • {law}")
    
    print("\n⚖️  IMPORTANT: Unauthorized access is a crime!")
    print("   Always obtain explicit written permission.")
    print("=" * 70 + "\n")


def list_categories(args):
    """List all dork categories"""
    print("\n📁 Google Dork Categories:\n")
    for i, category in enumerate(DorkCategory, 1):
        db = GoogleDorkDatabase()
        count = len(db.get_by_category(category))
        print(f"  {i:2d}. {category.value:<25} ({count} dorks)")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Google Dork Database CLI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all dorks
  python dork_cli.py list
  
  # List by category
  python dork_cli.py list --category files_with_passwords
  
  # Search dorks
  python dork_cli.py list --search "password"
  
  # High-confidence dorks
  python dork_cli.py list --high-confidence
  
  # Generate queries for target
  python dork_cli.py generate --target example.com
  
  # Generate CTF queries
  python dork_cli.py generate --challenge "p1-build-record"
  
  # Export to file
  python dork_cli.py export dorks.txt
  python dork_cli.py export dorks.json --format json
  
  # Show ethical guidelines
  python dork_cli.py ethics
  
  # List categories
  python dork_cli.py categories

⚠️  ETHICAL USE ONLY - See 'python dork_cli.py ethics' for guidelines
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List dorks')
    list_parser.add_argument('--category', type=str, help='Filter by category')
    list_parser.add_argument('--search', type=str, help='Search dorks')
    list_parser.add_argument('--high-confidence', action='store_true', help='Show only high-confidence')
    list_parser.add_argument('--min-confidence', type=float, default=0.85, help='Minimum confidence')
    list_parser.set_defaults(func=list_dorks)
    
    # Generate command
    gen_parser = subparsers.add_parser('generate', help='Generate dork queries')
    gen_parser.add_argument('--target', type=str, help='Target domain (e.g., example.com)')
    gen_parser.add_argument('--challenge', type=str, help='CTF challenge name')
    gen_parser.add_argument('-o', '--output', type=str, help='Output file')
    gen_parser.set_defaults(func=generate_queries)
    
    # Export command
    exp_parser = subparsers.add_parser('export', help='Export dorks to file')
    exp_parser.add_argument('output', type=str, help='Output filename')
    exp_parser.add_argument('--format', choices=['txt', 'json', 'csv'], help='Output format')
    exp_parser.set_defaults(func=export_dorks)
    
    # Ethics command
    eth_parser = subparsers.add_parser('ethics', help='Show ethical guidelines')
    eth_parser.set_defaults(func=show_guidelines)
    
    # Categories command
    cat_parser = subparsers.add_parser('categories', help='List all categories')
    cat_parser.set_defaults(func=list_categories)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Show ethical warning
    print(ETHICAL_WARNING)
    
    # Execute command
    try:
        args.func(args)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

