#!/usr/bin/env python3
"""
Intelligent Flag Finder Orchestrator
Dynamically coordinates finders with adaptive learning and cross-correlation
"""

import asyncio
from typing import List, Dict, Set, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, field
import json
import time
from collections import defaultdict
import statistics

from .core import FlagFinderCore, FlagResult


@dataclass
class FinderStats:
    """Statistics for a single finder"""
    finder_id: str
    success_count: int = 0
    total_runs: int = 0
    avg_confidence: float = 0.0
    avg_runtime: float = 0.0
    file_type_success: Dict[str, int] = field(default_factory=dict)
    last_success_time: Optional[float] = None
    
    @property
    def success_rate(self) -> float:
        if self.total_runs == 0:
            return 0.0
        return self.success_count / self.total_runs
    
    @property
    def priority_score(self) -> float:
        """Dynamic priority based on performance"""
        recency_bonus = 0.0
        if self.last_success_time:
            hours_since = (time.time() - self.last_success_time) / 3600
            recency_bonus = max(0, 1.0 - (hours_since / 24))  # Decay over 24 hours
        
        speed_score = max(0, 1.0 - (self.avg_runtime / 10.0))  # Favor < 10s
        return (
            self.success_rate * 0.4 +
            self.avg_confidence * 0.3 +
            speed_score * 0.2 +
            recency_bonus * 0.1
        )


@dataclass
class CorrelationResult:
    """Result from cross-finder correlation"""
    flag: str
    confidence: float
    evidence: List[str]
    finder_ids: Set[str]
    correlation_type: str  # 'exact', 'fuzzy', 'context', 'chain'


class IntelligentOrchestrator:
    """
    Adaptive orchestration system that learns from results and optimizes execution
    """
    
    def __init__(self, stats_file: Optional[Path] = None):
        self.core = FlagFinderCore()
        self.stats_file = stats_file or Path("finder_stats.json")
        self.stats: Dict[str, FinderStats] = {}
        self.correlation_cache: Dict[str, Set[str]] = defaultdict(set)
        self.load_stats()
    
    def load_stats(self):
        """Load historical statistics"""
        if self.stats_file.exists():
            try:
                with open(self.stats_file, 'r') as f:
                    data = json.load(f)
                    for fid, stats in data.items():
                        self.stats[fid] = FinderStats(
                            finder_id=fid,
                            success_count=stats.get('success_count', 0),
                            total_runs=stats.get('total_runs', 0),
                            avg_confidence=stats.get('avg_confidence', 0.0),
                            avg_runtime=stats.get('avg_runtime', 0.0),
                            file_type_success=stats.get('file_type_success', {}),
                            last_success_time=stats.get('last_success_time')
                        )
            except Exception as e:
                print(f"[Orchestrator] Could not load stats: {e}")
    
    def save_stats(self):
        """Persist statistics"""
        data = {}
        for fid, stats in self.stats.items():
            data[fid] = {
                'success_count': stats.success_count,
                'total_runs': stats.total_runs,
                'avg_confidence': stats.avg_confidence,
                'avg_runtime': stats.avg_runtime,
                'file_type_success': stats.file_type_success,
                'last_success_time': stats.last_success_time
            }
        
        with open(self.stats_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_adaptive_priority(self, finder_id: str, file_type: str) -> float:
        """Calculate adaptive priority for a finder based on history"""
        if finder_id not in self.stats:
            return 0.5  # Default for new finders
        
        stats = self.stats[finder_id]
        base_priority = stats.priority_score
        
        # Boost if historically good with this file type
        type_boost = 0.0
        if file_type in stats.file_type_success:
            type_boost = min(0.3, stats.file_type_success[file_type] * 0.05)
        
        return min(1.0, base_priority + type_boost)
    
    async def adaptive_scan(
        self,
        filepath: Path,
        content: bytes,
        min_confidence: float = 0.5,
        max_finders: Optional[int] = None
    ) -> List[FlagResult]:
        """
        Intelligently scan file using adaptive finder selection
        """
        file_type = self._detect_file_type(filepath, content)
        
        # Sort finders by adaptive priority
        finder_priorities = []
        for finder in self.core.finders:
            fid = finder.__class__.__name__
            priority = self.get_adaptive_priority(fid, file_type)
            finder_priorities.append((priority, finder))
        
        finder_priorities.sort(reverse=True, key=lambda x: x[0])
        
        # Select top finders
        selected_finders = finder_priorities
        if max_finders:
            selected_finders = finder_priorities[:max_finders]
        
        # Run finders in priority order with parallel batches
        all_results = []
        batch_size = 5
        
        for i in range(0, len(selected_finders), batch_size):
            batch = selected_finders[i:i+batch_size]
            tasks = []
            
            for priority, finder in batch:
                fid = finder.__class__.__name__
                if fid not in self.stats:
                    self.stats[fid] = FinderStats(finder_id=fid)
                
                tasks.append(self._run_and_track(finder, filepath, content, file_type))
            
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for results in batch_results:
                if isinstance(results, list):
                    all_results.extend(results)
            
            # Early exit if high-confidence results found
            if any(r.confidence >= 0.95 for r in all_results):
                break
        
        self.save_stats()
        
        # Apply correlation and deduplication
        correlated = self._correlate_results(all_results)
        
        return [r for r in correlated if r.confidence >= min_confidence]
    
    async def _run_and_track(
        self,
        finder,
        filepath: Path,
        content: bytes,
        file_type: str
    ) -> List[FlagResult]:
        """Run finder and track statistics"""
        fid = finder.__class__.__name__
        stats = self.stats[fid]
        
        start_time = time.time()
        try:
            results = await finder.find_flags(filepath, content)
            runtime = time.time() - start_time
            
            # Update statistics
            stats.total_runs += 1
            if results:
                stats.success_count += 1
                stats.last_success_time = time.time()
                stats.file_type_success[file_type] = stats.file_type_success.get(file_type, 0) + 1
                
                # Update average confidence
                if results:
                    conf_sum = sum(r.confidence for r in results)
                    new_conf = conf_sum / len(results)
                    stats.avg_confidence = (
                        (stats.avg_confidence * (stats.success_count - 1) + new_conf) /
                        stats.success_count
                    )
            
            # Update average runtime
            stats.avg_runtime = (
                (stats.avg_runtime * (stats.total_runs - 1) + runtime) /
                stats.total_runs
            )
            
            return results
        
        except Exception as e:
            stats.total_runs += 1
            return []
    
    def _detect_file_type(self, filepath: Path, content: bytes) -> str:
        """Enhanced file type detection"""
        # Extension
        ext = filepath.suffix.lower()
        if ext:
            return ext[1:]
        
        # Magic bytes
        magic_signatures = {
            b'\x89PNG': 'png',
            b'\xff\xd8\xff': 'jpeg',
            b'GIF8': 'gif',
            b'PK\x03\x04': 'zip',
            b'\x1f\x8b': 'gzip',
            b'%PDF': 'pdf',
            b'{\x00\x00\x00': 'json',
        }
        
        for sig, ftype in magic_signatures.items():
            if content.startswith(sig):
                return ftype
        
        # Text heuristic
        try:
            content[:1024].decode('utf-8')
            return 'text'
        except:
            return 'binary'
    
    def _correlate_results(self, results: List[FlagResult]) -> List[FlagResult]:
        """
        Cross-correlate results from multiple finders to boost confidence
        """
        if not results:
            return []
        
        # Group by flag content
        flag_groups: Dict[str, List[FlagResult]] = defaultdict(list)
        for result in results:
            flag_groups[result.flag].append(result)
        
        correlated = []
        for flag, group in flag_groups.items():
            if len(group) == 1:
                correlated.append(group[0])
            else:
                # Multiple finders found same flag - boost confidence
                max_conf = max(r.confidence for r in group)
                finder_names = [r.finder for r in group]
                
                # Correlation boost: +0.05 per additional finder, max +0.15
                boost = min(0.15, (len(group) - 1) * 0.05)
                new_conf = min(1.0, max_conf + boost)
                
                # Create merged result
                merged = FlagResult(
                    flag=flag,
                    confidence=new_conf,
                    finder=f"Multi:{','.join(set(finder_names))}",
                    location=group[0].location,
                    context=f"Found by {len(group)} finders: {', '.join(set(finder_names))}"
                )
                correlated.append(merged)
        
        return correlated
    
    async def scan_multiple_files(
        self,
        filepaths: List[Path],
        min_confidence: float = 0.5
    ) -> Dict[str, List[FlagResult]]:
        """
        Scan multiple files with cross-file correlation
        """
        tasks = []
        for fpath in filepaths:
            if fpath.exists():
                content = fpath.read_bytes()
                tasks.append(self.adaptive_scan(fpath, content, min_confidence))
        
        all_results = await asyncio.gather(*tasks)
        
        # Map results to files
        results_map = {}
        for fpath, results in zip(filepaths, all_results):
            results_map[str(fpath)] = results
        
        # Apply cross-file correlation
        self._cross_file_correlation(results_map)
        
        return results_map
    
    def _cross_file_correlation(self, results_map: Dict[str, List[FlagResult]]):
        """
        Look for flags split across multiple files or contextual clues
        """
        # Find partial flags that might combine
        partial_flags = []
        for fpath, results in results_map.items():
            for result in results:
                if 'partial' in result.context.lower() or result.confidence < 0.6:
                    partial_flags.append((fpath, result))
        
        # Try combining partials (simple concatenation)
        for i, (path1, res1) in enumerate(partial_flags):
            for path2, res2 in partial_flags[i+1:]:
                combined = res1.flag + res2.flag
                # Check if combined looks like a valid flag
                if self._is_valid_flag_format(combined):
                    # Add to both files with boosted confidence
                    new_result = FlagResult(
                        flag=combined,
                        confidence=min(0.95, (res1.confidence + res2.confidence) / 2 + 0.2),
                        finder="CrossFileCorrelation",
                        location=f"{path1} + {path2}",
                        context=f"Combined from {res1.finder} and {res2.finder}"
                    )
                    results_map[path1].append(new_result)
                    results_map[path2].append(new_result)
    
    def _is_valid_flag_format(self, text: str) -> bool:
        """Check if text matches common flag formats"""
        import re
        patterns = [
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{8,}\}',
            r'CTF\{[^}]{8,}\}',
            r'[A-Z0-9]{32,}',  # Hash-like
        ]
        return any(re.search(p, text, re.IGNORECASE) for p in patterns)
    
    def get_performance_report(self) -> Dict:
        """Generate performance report for all finders"""
        report = {
            'total_finders': len(self.stats),
            'finders': []
        }
        
        for fid, stats in sorted(
            self.stats.items(),
            key=lambda x: x[1].priority_score,
            reverse=True
        ):
            report['finders'].append({
                'name': fid,
                'success_rate': f"{stats.success_rate:.2%}",
                'avg_confidence': f"{stats.avg_confidence:.2f}",
                'avg_runtime': f"{stats.avg_runtime:.2f}s",
                'priority_score': f"{stats.priority_score:.2f}",
                'total_runs': stats.total_runs,
                'file_type_strengths': stats.file_type_success
            })
        
        return report


async def main():
    """CLI for intelligent orchestrator"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python orchestrator.py <file_or_directory>")
        print("  Smart adaptive scanning with ML-enhanced selection")
        sys.exit(1)
    
    target = Path(sys.argv[1])
    orchestrator = IntelligentOrchestrator()
    
    if target.is_file():
        content = target.read_bytes()
        results = await orchestrator.adaptive_scan(target, content)
        
        print(f"\n[Intelligent Scan] {target}")
        print(f"Found {len(results)} flags:\n")
        for r in sorted(results, key=lambda x: x.confidence, reverse=True):
            print(f"  🎯 {r.flag}")
            print(f"     Confidence: {r.confidence:.2f} | Finder: {r.finder}")
            print(f"     Context: {r.context}\n")
    
    elif target.is_dir():
        files = list(target.rglob('*'))
        files = [f for f in files if f.is_file()]
        
        print(f"[Intelligent Multi-File Scan] {len(files)} files")
        results_map = await orchestrator.scan_multiple_files(files)
        
        total_flags = sum(len(r) for r in results_map.values())
        print(f"\nFound {total_flags} total flags\n")
        
        for fpath, results in results_map.items():
            if results:
                print(f"\n📁 {fpath}")
                for r in sorted(results, key=lambda x: x.confidence, reverse=True):
                    print(f"  🎯 {r.flag} (confidence: {r.confidence:.2f})")
    
    # Show performance report
    print("\n" + "="*60)
    print("PERFORMANCE REPORT")
    print("="*60)
    report = orchestrator.get_performance_report()
    
    for finder in report['finders'][:10]:  # Top 10
        print(f"\n{finder['name']}")
        print(f"  Success Rate: {finder['success_rate']}")
        print(f"  Avg Confidence: {finder['avg_confidence']}")
        print(f"  Avg Runtime: {finder['avg_runtime']}")
        print(f"  Priority Score: {finder['priority_score']}")


if __name__ == '__main__':
    asyncio.run(main())

