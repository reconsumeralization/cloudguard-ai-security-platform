#!/usr/bin/env python3
"""
Real-time Monitoring Dashboard - Live stats and visualization
Terminal-based dashboard for monitoring flag finding operations
"""

import asyncio
from pathlib import Path
from typing import Dict, Optional
import time
from datetime import datetime
import os
import sys

from .orchestrator import IntelligentOrchestrator
from .cache_manager import CacheManager, DeduplicationManager


class MonitorDashboard:
    """
    Terminal-based real-time dashboard for monitoring
    """
    
    def __init__(
        self,
        orchestrator: Optional[IntelligentOrchestrator] = None,
        cache: Optional[CacheManager] = None,
        dedup: Optional[DeduplicationManager] = None,
        refresh_interval: float = 1.0
    ):
        self.orchestrator = orchestrator or IntelligentOrchestrator()
        self.cache = cache or CacheManager()
        self.dedup = dedup or DeduplicationManager()
        self.refresh_interval = refresh_interval
        
        self.running = False
        self.start_time = time.time()
        
        # Statistics
        self.stats = {
            'files_scanned': 0,
            'flags_found': 0,
            'flags_submitted': 0,
            'cache_hits': 0,
            'active_scans': 0,
        }
    
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _draw_bar(self, percentage: float, width: int = 20) -> str:
        """Draw progress bar"""
        filled = int(percentage * width)
        bar = '█' * filled + '░' * (width - filled)
        return f"[{bar}] {percentage:>6.1%}"
    
    def render(self):
        """Render dashboard"""
        self.clear_screen()
        
        uptime = time.time() - self.start_time
        
        # Header
        print("╔" + "═" * 78 + "╗")
        print("║" + " "*10 + "🚀 CTF FLAG FINDER - REAL-TIME MONITOR" + " "*29 + "║")
        print("╠" + "═" * 78 + "╣")
        
        # System Status
        print("║ SYSTEM STATUS" + " "*64 + "║")
        print("║" + "─"*78 + "║")
        print(f"║ Uptime: {self._format_uptime(uptime):<20} "
              f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S'):<30} ║")
        print("║" + " "*78 + "║")
        
        # Scan Statistics
        print("║ SCAN STATISTICS" + " "*62 + "║")
        print("║" + "─"*78 + "║")
        
        files_rate = self.stats['files_scanned'] / (uptime / 60) if uptime > 0 else 0
        flags_rate = self.stats['flags_found'] / (uptime / 3600) if uptime > 0 else 0
        
        print(f"║ Files Scanned:   {self.stats['files_scanned']:<10} "
              f"({files_rate:>6.1f}/min)" + " "*33 + "║")
        print(f"║ Flags Found:     {self.stats['flags_found']:<10} "
              f"({flags_rate:>6.1f}/hr)" + " "*34 + "║")
        print(f"║ Flags Submitted: {self.stats['flags_submitted']:<10}" + " "*48 + "║")
        print(f"║ Active Scans:    {self.stats['active_scans']:<10}" + " "*48 + "║")
        print("║" + " "*78 + "║")
        
        # Cache Statistics
        cache_stats = self.cache.get_stats()
        cache_hit_rate = cache_stats.get('hit_rate', 0)
        
        print("║ CACHE PERFORMANCE" + " "*60 + "║")
        print("║" + "─"*78 + "║")
        print(f"║ Cache Entries:   {cache_stats.get('entries', 0):<10}" + " "*48 + "║")
        print(f"║ Hit Rate:        {self._draw_bar(cache_hit_rate):<50} ║")
        print(f"║ Time Saved:      {cache_stats.get('total_scan_time_saved', 0):.1f}s" + " "*49 + "║")
        print("║" + " "*78 + "║")
        
        # Finder Performance (Top 5)
        perf_report = self.orchestrator.get_performance_report()
        
        print("║ TOP PERFORMERS (by priority score)" + " "*42 + "║")
        print("║" + "─"*78 + "║")
        
        for i, finder in enumerate(perf_report['finders'][:5], 1):
            name = finder['name'][:30]
            score = float(finder['priority_score'].rstrip('%'))
            success = finder['success_rate']
            
            print(f"║ {i}. {name:<32} {self._draw_bar(score/100, 15):<25} ║")
        
        if len(perf_report['finders']) == 0:
            print("║ No performance data yet..." + " "*50 + "║")
        
        print("║" + " "*78 + "║")
        
        # Recent Activity
        print("║ RECENT ACTIVITY" + " "*62 + "║")
        print("║" + "─"*78 + "║")
        
        unique_flags = len(self.dedup.get_all_flags()) if self.dedup else 0
        
        print(f"║ Unique Flags Found: {unique_flags:<10}" + " "*47 + "║")
        
        # Show last few flags if dedup manager has them
        if self.dedup and unique_flags > 0:
            recent_flags = list(self.dedup.get_all_flags())[-3:]
            print("║ Last Flags:" + " "*66 + "║")
            for flag in recent_flags:
                flag_display = (flag[:50] + "...") if len(flag) > 50 else flag
                print(f"║   • {flag_display:<73} ║")
        
        # Footer
        print("╠" + "═" * 78 + "╣")
        print("║ Press Ctrl+C to exit" + " "*57 + "║")
        print("╚" + "═" * 78 + "╝")
        
        sys.stdout.flush()
    
    async def run(self):
        """Run dashboard"""
        self.running = True
        
        while self.running:
            try:
                self.render()
                await asyncio.sleep(self.refresh_interval)
            except KeyboardInterrupt:
                self.running = False
                break
            except Exception as e:
                print(f"\nDashboard error: {e}")
                await asyncio.sleep(self.refresh_interval)
        
        print("\nDashboard stopped.")
    
    def update_stats(self, **kwargs):
        """Update statistics"""
        for key, value in kwargs.items():
            if key in self.stats:
                self.stats[key] = value


class SimpleDashboard:
    """
    Simplified dashboard for when rich/curses isn't available
    """
    
    def __init__(self):
        self.stats = {
            'files_scanned': 0,
            'flags_found': 0,
            'uptime': 0,
        }
    
    def print_stats(self):
        """Print simple stats"""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] "
              f"Files: {self.stats['files_scanned']} | "
              f"Flags: {self.stats['flags_found']} | "
              f"Uptime: {self.stats['uptime']:.0f}s")
    
    async def run(self, interval: float = 10.0):
        """Run simple dashboard"""
        start_time = time.time()
        
        while True:
            try:
                self.stats['uptime'] = time.time() - start_time
                self.print_stats()
                await asyncio.sleep(interval)
            except KeyboardInterrupt:
                break


async def main():
    """Test dashboard"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Flag Finder Monitoring Dashboard")
    parser.add_argument('--refresh', type=float, default=1.0, help='Refresh interval in seconds')
    parser.add_argument('--simple', action='store_true', help='Use simple text-based dashboard')
    
    args = parser.parse_args()
    
    if args.simple:
        dashboard = SimpleDashboard()
    else:
        dashboard = MonitorDashboard(refresh_interval=args.refresh)
    
    # Simulate some stats for testing
    if not args.simple:
        dashboard.update_stats(files_scanned=42, flags_found=8, active_scans=3)
    
    await dashboard.run()


if __name__ == '__main__':
    asyncio.run(main())

