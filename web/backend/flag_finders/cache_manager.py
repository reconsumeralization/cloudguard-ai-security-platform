#!/usr/bin/env python3
"""
Smart Cache Manager - Caching and deduplication for faster scans
Avoids re-scanning identical files

SECURITY: Fixed pickle deserialization vulnerability by using JSON format
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict
import pickle
import warnings

from .base import FlagResult


@dataclass
class CacheEntry:
    """Cached scan result"""
    file_hash: str
    filepath: str
    flags: List[Dict]
    scan_time: float
    timestamp: float
    file_size: int


class CacheManager:
    """
    Smart caching system for flag scanning results
    SECURITY: Uses JSON by default, pickle only for backwards compatibility
    """

    def __init__(self, cache_file: Optional[Path] = None, max_age_hours: int = 24):
        self.cache_file = cache_file or Path("flag_scan_cache.pkl")
        self.json_cache_file = self.cache_file.with_suffix('.json')
        self.max_age_hours = max_age_hours

        # In-memory cache
        self.cache: Dict[str, CacheEntry] = {}
        self.hit_count = 0
        self.miss_count = 0

        # Load existing cache
        self.load()

    def get_file_hash(self, content: bytes) -> str:
        """Calculate SHA256 hash of file content"""
        return hashlib.sha256(content).hexdigest()

    def check_cache(self, filepath: Path, content: bytes) -> Optional[List[FlagResult]]:
        """Check if file is in cache"""
        file_hash = self.get_file_hash(content)

        if file_hash in self.cache:
            entry = self.cache[file_hash]

            # Check if cache entry is still valid
            age_hours = (time.time() - entry.timestamp) / 3600

            if age_hours <= self.max_age_hours:
                self.hit_count += 1
                print(f"[Cache] HIT: {filepath.name} (age: {age_hours:.1f}h)")

                # Convert back to FlagResult objects
                return [
                    FlagResult(**flag_dict)
                    for flag_dict in entry.flags
                ]
            else:
                # Cache expired
                del self.cache[file_hash]
                print(f"[Cache] EXPIRED: {filepath.name} (age: {age_hours:.1f}h)")

        self.miss_count += 1
        return None

    def store(
        self,
        filepath: Path,
        content: bytes,
        results: List[FlagResult],
        scan_time: float
    ):
        """Store scan results in cache"""
        file_hash = self.get_file_hash(content)

        entry = CacheEntry(
            file_hash=file_hash,
            filepath=str(filepath),
            flags=[asdict(r) for r in results],
            scan_time=scan_time,
            timestamp=time.time(),
            file_size=len(content)
        )

        self.cache[file_hash] = entry
        print(f"[Cache] STORED: {filepath.name} ({len(results)} flags)")

    def load(self):
        """Load cache from disk - SECURITY: Prefer JSON, fallback to pickle"""
        # Try JSON first (secure)
        if self.json_cache_file.exists():
            try:
                with open(self.json_cache_file, 'r') as f:
                    data = json.load(f)

                    # Convert dict entries back to CacheEntry objects
                    cache = {}
                    for file_hash, entry_dict in data.get('cache', {}).items():
                        cache[file_hash] = CacheEntry(**entry_dict)

                    self.cache = cache
                    self.hit_count = data.get('hit_count', 0)
                    self.miss_count = data.get('miss_count', 0)

                # Remove expired entries
                self._clean_expired()

                print(f"[Cache] Loaded {len(self.cache)} entries from {self.json_cache_file} (JSON)")
                return
            except Exception as e:
                print(f"[Cache] Error loading JSON cache: {e}")

        # Fallback to pickle for backwards compatibility
        if self.cache_file.exists():
            try:
                warnings.warn(
                    "[Cache] WARNING: Loading pickle cache (insecure). "
                    "Will be converted to JSON on next save.",
                    UserWarning
                )

                with open(self.cache_file, 'rb') as f:
                    data = pickle.load(f)
                    self.cache = data.get('cache', {})
                    self.hit_count = data.get('hit_count', 0)
                    self.miss_count = data.get('miss_count', 0)

                # Remove expired entries
                self._clean_expired()

                print(f"[Cache] Loaded {len(self.cache)} entries from {self.cache_file} (pickle)")
                print(f"[Cache] Will convert to JSON format on next save")
            except Exception as e:
                print(f"[Cache] Error loading pickle cache: {e}")
                self.cache = {}

    def save(self):
        """Save cache to disk - SECURITY: Use JSON format"""
        try:
            # Convert CacheEntry objects to dictionaries
            cache_dict = {}
            for file_hash, entry in self.cache.items():
                cache_dict[file_hash] = {
                    'file_hash': entry.file_hash,
                    'filepath': entry.filepath,
                    'flags': entry.flags,
                    'scan_time': entry.scan_time,
                    'timestamp': entry.timestamp,
                    'file_size': entry.file_size
                }

            # Save as JSON (secure)
            with open(self.json_cache_file, 'w') as f:
                json.dump({
                    'cache': cache_dict,
                    'hit_count': self.hit_count,
                    'miss_count': self.miss_count,
                    'saved_at': time.time(),
                    'format_version': '2.0'
                }, f, indent=2)

            print(f"[Cache] Saved {len(self.cache)} entries to {self.json_cache_file} (JSON)")

            # Remove old pickle file if it exists
            if self.cache_file.exists():
                try:
                    self.cache_file.unlink()
                    print(f"[Cache] Removed old pickle cache file")
                except:
                    pass

        except Exception as e:
            print(f"[Cache] Error saving cache: {e}")

    def _clean_expired(self):
        """Remove expired cache entries"""
        expired = []
        now = time.time()

        for file_hash, entry in self.cache.items():
            age_hours = (now - entry.timestamp) / 3600
            if age_hours > self.max_age_hours:
                expired.append(file_hash)

        for file_hash in expired:
            del self.cache[file_hash]

        if expired:
            print(f"[Cache] Removed {len(expired)} expired entries")

    def clear(self):
        """Clear all cache"""
        self.cache.clear()
        self.hit_count = 0
        self.miss_count = 0
        print("[Cache] Cleared all entries")

    def get_stats(self) -> Dict:
        """Get cache statistics"""
        total_requests = self.hit_count + self.miss_count
        hit_rate = self.hit_count / total_requests if total_requests > 0 else 0

        total_flags = sum(len(entry.flags) for entry in self.cache.values())
        total_scan_time = sum(entry.scan_time for entry in self.cache.values())

        return {
            'entries': len(self.cache),
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': hit_rate,
            'total_flags_cached': total_flags,
            'total_scan_time_saved': total_scan_time,
        }

    def export_json(self, filepath: Path):
        """Export cache as JSON for inspection"""
        export_data = []

        for file_hash, entry in self.cache.items():
            export_data.append({
                'file_hash': entry.file_hash,
                'filepath': entry.filepath,
                'flags': entry.flags,
                'scan_time': entry.scan_time,
                'timestamp': entry.timestamp,
                'file_size': entry.file_size,
                'age_hours': (time.time() - entry.timestamp) / 3600
            })

        with open(filepath, 'w') as f:
            json.dump({
                'stats': self.get_stats(),
                'entries': export_data
            }, f, indent=2)

        print(f"[Cache] Exported to {filepath}")


class DeduplicationManager:
    """
    Manages deduplication of flags across scans
    Ensures each unique flag is only reported once
    """

    def __init__(self):
        self.seen_flags: Set[str] = set()
        self.flag_sources: Dict[str, List[str]] = {}  # flag -> list of sources

    def is_duplicate(self, flag: str) -> bool:
        """Check if flag has been seen before"""
        return flag.lower() in self.seen_flags

    def add_flag(self, flag: str, source: str):
        """Add flag to deduplication tracker"""
        flag_lower = flag.lower()

        self.seen_flags.add(flag_lower)

        if flag_lower not in self.flag_sources:
            self.flag_sources[flag_lower] = []

        self.flag_sources[flag_lower].append(source)

    def filter_duplicates(
        self,
        results: List[FlagResult],
        source: str
    ) -> List[FlagResult]:
        """Filter out duplicate flags"""
        unique_results = []

        for result in results:
            if not self.is_duplicate(result.flag):
                unique_results.append(result)
                self.add_flag(result.flag, source)
            else:
                print(f"[Dedup] Skipping duplicate: {result.flag} (seen in {', '.join(self.flag_sources[result.flag.lower()])})")

        return unique_results

    def get_all_flags(self) -> List[str]:
        """Get all unique flags"""
        return list(self.seen_flags)

    def get_flag_sources(self, flag: str) -> List[str]:
        """Get all sources where a flag was found"""
        return self.flag_sources.get(flag.lower(), [])

    def export_json(self, filepath: Path):
        """Export deduplication data"""
        export_data = []

        for flag in self.seen_flags:
            export_data.append({
                'flag': flag,
                'sources': self.flag_sources[flag]
            })

        with open(filepath, 'w') as f:
            json.dump({
                'total_unique_flags': len(self.seen_flags),
                'flags': export_data
            }, f, indent=2)

        print(f"[Dedup] Exported to {filepath}")


if __name__ == '__main__':
    # Test cache manager
    cache = CacheManager()

    # Test data
    test_content = b"flag{test123}"
    test_file = Path("test.txt")
    test_results = [
        FlagResult(
            flag="flag{test123}",
            confidence=0.95,
            finder="TestFinder",
            location="test.txt",
            context="Test context"
        )
    ]

    # Store
    cache.store(test_file, test_content, test_results, 0.5)

    # Save (should create JSON file)
    cache.save()

    # Check
    cached = cache.check_cache(test_file, test_content)
    print(f"Cached results: {cached}")

    # Stats
    print(f"Cache stats: {cache.get_stats()}")

    # Test deduplication
    dedup = DeduplicationManager()

    dedup.add_flag("flag{test1}", "file1.txt")
    dedup.add_flag("flag{test1}", "file2.txt")  # Duplicate
    dedup.add_flag("flag{test2}", "file3.txt")

    print(f"Unique flags: {dedup.get_all_flags()}")
    print(f"flag{{test1}} sources: {dedup.get_flag_sources('flag{test1}')}")
