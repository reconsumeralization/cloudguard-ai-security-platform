#!/usr/bin/env python3
"""
Basic Flag Finder Usage Examples
Demonstrates simple flag finding operations
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'web', 'backend'))

from flag_finders.core import FlagFinderEngine


def example_1_simple_scan():
    """Example 1: Scan a simple text file"""
    print("=" * 60)
    print("Example 1: Simple File Scan")
    print("=" * 60)
    
    # Create test file
    test_content = "Hello! The flag is FLAG{simple_example_123}"
    
    # Initialize engine
    engine = FlagFinderEngine()
    
    # Scan from string content
    results = engine.scan_content(
        content=test_content.encode('utf-8'),
        file_name="test.txt"
    )
    
    # Display results
    print(f"\nFound {len(results)} flag(s):\n")
    for result in results:
        print(f"  Flag: {result.flag}")
        print(f"  Confidence: {result.confidence:.2f}")
        print(f"  Finder: {result.finder_name}")
        print(f"  Location: {result.location}")
        print()


def example_2_encoded_flag():
    """Example 2: Find encoded flags"""
    print("=" * 60)
    print("Example 2: Encoded Flag Detection")
    print("=" * 60)
    
    # Base64 encoded: FLAG{base64_test}
    test_content = "The secret is: RkxBR3tiYXNlNjRfdGVzdH0="
    
    engine = FlagFinderEngine()
    results = engine.scan_content(
        content=test_content.encode('utf-8'),
        file_name="encoded.txt"
    )
    
    print(f"\nFound {len(results)} flag(s):\n")
    for result in results:
        print(f"  Flag: {result.flag}")
        print(f"  Encoding: {result.metadata.get('encoding', 'N/A')}")
        print(f"  Confidence: {result.confidence:.2f}")
        print()


def example_3_multiple_flags():
    """Example 3: Find multiple flags in one file"""
    print("=" * 60)
    print("Example 3: Multiple Flags")
    print("=" * 60)
    
    test_content = """
    Challenge 1: FLAG{first_flag_111}
    Challenge 2: FLAG{second_flag_222}
    Hidden: RkxBR3t0aGlyZF9mbGFnXzMzM30=
    Rotated: SYNT{sbhegu_synt_444}
    """
    
    engine = FlagFinderEngine()
    results = engine.scan_content(
        content=test_content.encode('utf-8'),
        file_name="multi.txt"
    )
    
    print(f"\nFound {len(results)} flag(s):\n")
    for i, result in enumerate(results, 1):
        print(f"  {i}. {result.flag}")
        print(f"     Method: {result.finder_name}")
        print(f"     Confidence: {result.confidence:.2f}")
        print()


def example_4_confidence_filtering():
    """Example 4: Filter by confidence threshold"""
    print("=" * 60)
    print("Example 4: Confidence Filtering")
    print("=" * 60)
    
    test_content = """
    Real flag: FLAG{high_confidence_555}
    Maybe flag? flag{low_confidence_666}
    Not a flag: FLG{invalid_777}
    """
    
    engine = FlagFinderEngine()
    all_results = engine.scan_content(
        content=test_content.encode('utf-8'),
        file_name="confidence.txt"
    )
    
    # Filter by confidence
    high_conf = [r for r in all_results if r.confidence >= 0.8]
    medium_conf = [r for r in all_results if 0.5 <= r.confidence < 0.8]
    low_conf = [r for r in all_results if r.confidence < 0.5]
    
    print(f"\nHigh Confidence (≥0.8): {len(high_conf)} flags")
    for result in high_conf:
        print(f"  ✓ {result.flag} ({result.confidence:.2f})")
    
    print(f"\nMedium Confidence (0.5-0.8): {len(medium_conf)} flags")
    for result in medium_conf:
        print(f"  ? {result.flag} ({result.confidence:.2f})")
    
    print(f"\nLow Confidence (<0.5): {len(low_conf)} flags")
    for result in low_conf:
        print(f"  ✗ {result.flag} ({result.confidence:.2f})")
    print()


def example_5_specific_finders():
    """Example 5: Use specific finders only"""
    print("=" * 60)
    print("Example 5: Specific Finders")
    print("=" * 60)
    
    test_content = """
    Plain: FLAG{plain_text_888}
    Encoded: RkxBR3tlbmNvZGVkXzk5OX0=
    """
    
    engine = FlagFinderEngine()
    
    # Scan with all finders
    all_results = engine.scan_content(
        content=test_content.encode('utf-8'),
        file_name="test.txt"
    )
    
    print(f"\nAll finders: {len(all_results)} flags")
    for result in all_results:
        print(f"  {result.finder_name}: {result.flag}")
    print()


def main():
    """Run all examples"""
    print("\n" + "=" * 60)
    print("FLAG FINDER - BASIC USAGE EXAMPLES")
    print("=" * 60 + "\n")
    
    try:
        example_1_simple_scan()
        input("\nPress Enter to continue to next example...")
        
        example_2_encoded_flag()
        input("\nPress Enter to continue to next example...")
        
        example_3_multiple_flags()
        input("\nPress Enter to continue to next example...")
        
        example_4_confidence_filtering()
        input("\nPress Enter to continue to next example...")
        
        example_5_specific_finders()
        
        print("\n" + "=" * 60)
        print("All examples completed!")
        print("=" * 60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user.")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

