#!/usr/bin/env python3
"""
Binary Flag Finder
Searches for flags in binary files and executables
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class BinaryFlagFinder(BaseFlagFinder):
    """Find flags embedded in binary files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 22
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in binary data"""
        results = []
        
        try:
            # Try to extract printable strings
            strings = self._extract_strings(content)
            
            for string in strings:
                # Search for flags in extracted strings
                for match in re.finditer(self.flag_pattern, string, re.IGNORECASE):
                    flag = match.group(0)
                    
                    results.append(self.create_result(
                        flag=flag,
                        confidence=0.88,
                        location=f"{filepath.name}",
                        context=f"Binary string: {string}",
                        source='binary_search'
                    ))
        
        except Exception as e:
            print(f"Binary flag finder error: {e}")
        
        return results
    
    def _extract_strings(self, data: bytes, min_length: int = 4) -> List[str]:
        """Extract printable strings from binary data"""
        strings = []
        current = bytearray()
        
        for byte in data:
            # Printable ASCII range
            if 32 <= byte <= 126:
                current.append(byte)
            else:
                if len(current) >= min_length:
                    strings.append(current.decode('ascii', errors='ignore'))
                current = bytearray()
        
        # Don't forget the last string
        if len(current) >= min_length:
            strings.append(current.decode('ascii', errors='ignore'))
        
        return strings

