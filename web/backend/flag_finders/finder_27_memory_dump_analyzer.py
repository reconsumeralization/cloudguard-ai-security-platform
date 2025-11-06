#!/usr/bin/env python3
"""
Memory Dump Analyzer
Analyzes memory dumps for flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class MemoryDumpAnalyzer(BaseFlagFinder):
    """Analyze memory dumps for flags"""
    
    def __init__(self):
        super().__init__()
        self.priority = 27
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in memory dumps"""
        results = []
        
        try:
            # Check if this looks like a memory dump
            if not self._is_memory_dump(filepath, content):
                return results
            
            # Extract strings
            strings = self._extract_strings(content)
            
            # Search for flags in strings
            for offset, string in strings:
                for match in re.finditer(self.flag_pattern, string, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.86,
                        location=f"{filepath.name} @ offset {hex(offset)}",
                        context=f"Memory string: {string}",
                        source='memory_dump'
                    ))
        
        except Exception as e:
            print(f"Memory dump analyzer error: {e}")
        
        return results
    
    def _is_memory_dump(self, filepath: Path, content: bytes) -> bool:
        """Check if file looks like a memory dump"""
        # Check file extension
        if filepath.suffix.lower() in ['.dmp', '.raw', '.mem', '.vmem']:
            return True
        
        # Check for memory dump signatures
        if b'PAGEDU' in content[:1000]:  # Windows memory dump
            return True
        
        # Check for high entropy and mixed binary/text
        if len(content) > 10000:  # Reasonably large file
            # Calculate rough entropy
            byte_freq = [0] * 256
            for byte in content[:10000]:
                byte_freq[byte] += 1
            
            # If we have a good distribution of bytes, might be memory
            unique_bytes = sum(1 for f in byte_freq if f > 0)
            if unique_bytes > 200:  # High entropy
                return True
        
        return False
    
    def _extract_strings(self, data: bytes, min_length: int = 6) -> List[tuple]:
        """Extract strings with their offsets"""
        strings = []
        current = bytearray()
        start_offset = 0
        
        for offset, byte in enumerate(data):
            if 32 <= byte <= 126:  # Printable ASCII
                if not current:
                    start_offset = offset
                current.append(byte)
            else:
                if len(current) >= min_length:
                    strings.append((start_offset, current.decode('ascii', errors='ignore')))
                current = bytearray()
        
        if len(current) >= min_length:
            strings.append((start_offset, current.decode('ascii', errors='ignore')))
        
        return strings

