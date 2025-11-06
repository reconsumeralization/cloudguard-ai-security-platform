#!/usr/bin/env python3
"""
Core Flag Finding Engine
Manages registry, parallel execution, and result aggregation
"""

import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import List, Dict, Optional, Set
import importlib
import importlib.util
import inspect
import sys

from .base import BaseFlagFinder, FlagResult


class FlagFinderRegistry:
    """Auto-discover and manage flag finder agents"""
    
    def __init__(self, finders_dir: Path):
        self.finders_dir = finders_dir
        self.finders: Dict[str, BaseFlagFinder] = {}
        self.discover()
    
    def discover(self):
        """Auto-discover flag finder modules"""
        if not self.finders_dir.exists():
            print(f"⚠️  Flag finders directory not found: {self.finders_dir}")
            return
        
        # Add finders dir to Python path
        finders_dir_str = str(self.finders_dir)
        if finders_dir_str not in sys.path:
            sys.path.insert(0, finders_dir_str)
        
        print(f"🔍 Discovering flag finders in: {self.finders_dir}")
        
        for filepath in self.finders_dir.glob("finder_*.py"):
            if filepath.stem == '__init__':
                continue
            self._load_finder(filepath)
        
        # Sort by priority
        self.finders = dict(sorted(
            self.finders.items(),
            key=lambda x: x[1].priority
        ))
        
        print(f"✅ Loaded {len(self.finders)} flag finders")
        for finder in self.finders.values():
            print(f"   - {finder}")
    
    def _load_finder(self, filepath: Path):
        """Load a single flag finder module"""
        module_name = filepath.stem
        
        try:
            # Import the module
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if not spec or not spec.loader:
                print(f"⚠️  Could not load {module_name}")
                return
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find BaseFlagFinder subclasses
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, BaseFlagFinder) and 
                    obj is not BaseFlagFinder and
                    obj.__module__ == module_name):
                    
                    # Instantiate the finder
                    finder = obj()
                    self.finders[finder.name] = finder
                    
        except Exception as e:
            print(f"❌ Failed to load {module_name}: {e}")
    
    def get_finder(self, name: str) -> Optional[BaseFlagFinder]:
        """Get a specific finder by name"""
        return self.finders.get(name)
    
    def list_finders(self) -> List[str]:
        """List all available finder names"""
        return list(self.finders.keys())
    
    def get_finders_for_file(self, filepath: Path) -> List[BaseFlagFinder]:
        """Get all finders that support this file type"""
        return [
            finder for finder in self.finders.values()
            if finder.enabled and finder.supports_file(filepath)
        ]


async def parallel_find_flags(
    filepath: Path,
    registry: FlagFinderRegistry,
    max_workers: int = 20
) -> Dict[str, List[FlagResult]]:
    """
    Run all applicable flag finders in parallel
    
    Args:
        filepath: Path to file to scan
        registry: FlagFinderRegistry instance
        max_workers: Maximum parallel finders
        
    Returns:
        Dict mapping finder_name → List[FlagResult]
    """
    if not filepath.exists():
        return {}
    
    # Read file content once
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Failed to read {filepath}: {e}")
        return {}
    
    # Get applicable finders
    finders = registry.get_finders_for_file(filepath)
    
    if not finders:
        return {}
    
    print(f"🔍 Running {len(finders)} finders on {filepath.name}...")
    
    # Run all finders in parallel
    tasks = [
        finder.find_flags(filepath, content)
        for finder in finders
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Aggregate results
    aggregated = {}
    for finder, result in zip(finders, results):
        if isinstance(result, Exception):
            print(f"⚠️  {finder.name} failed: {result}")
            aggregated[finder.name] = []
        else:
            aggregated[finder.name] = result
            if result:
                print(f"   ✓ {finder.name}: {len(result)} flags")
    
    return aggregated


def deduplicate_flags(
    results: Dict[str, List[FlagResult]],
    similarity_threshold: float = 0.9
) -> List[FlagResult]:
    """
    Deduplicate flags across finders
    Keep highest confidence result for each unique flag
    
    Args:
        results: Dict of finder_name → List[FlagResult]
        similarity_threshold: How similar flags must be to dedupe (0-1)
        
    Returns:
        Deduplicated list of FlagResult objects, sorted by confidence
    """
    # Flatten all results
    all_results = []
    for finder_results in results.values():
        all_results.extend(finder_results)
    
    if not all_results:
        return []
    
    # Group by exact flag match (could add fuzzy matching here)
    unique_flags: Dict[str, FlagResult] = {}
    
    for result in all_results:
        flag = result.flag.strip()
        
        if flag not in unique_flags:
            unique_flags[flag] = result
        else:
            # Keep higher confidence result
            if result.confidence > unique_flags[flag].confidence:
                unique_flags[flag] = result
    
    # Sort by confidence (descending)
    return sorted(unique_flags.values(), key=lambda x: x.confidence, reverse=True)


def find_flags_sync(filepath: Path, registry: FlagFinderRegistry) -> List[FlagResult]:
    """
    Synchronous wrapper for parallel_find_flags
    
    Usage:
        results = find_flags_sync(Path('submission.yaml'), registry)
        for flag in results:
            print(f"{flag.flag} (confidence: {flag.confidence})")
    """
    results = asyncio.run(parallel_find_flags(filepath, registry))
    return deduplicate_flags(results)


# Global registry instance
flag_finder_registry: Optional[FlagFinderRegistry] = None


def init_flag_finders(finders_dir: Path) -> FlagFinderRegistry:
    """Initialize flag finder system"""
    global flag_finder_registry
    flag_finder_registry = FlagFinderRegistry(finders_dir)
    return flag_finder_registry


def get_registry() -> Optional[FlagFinderRegistry]:
    """Get global flag finder registry"""
    return flag_finder_registry

