#!/usr/bin/env python3
"""
Hash/Checksum Flag Finder
Detects various hash formats that might be flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class HashDetectorFlagFinder(BaseFlagFinder):
    """Find flags that are hashes or checksums"""
    
    def __init__(self):
        super().__init__()
        self.priority = 10
        
        # Hash patterns (format, confidence, name)
        self.hash_patterns = [
            (r'\b[a-f0-9]{32}\b', 0.65, 'MD5'),
            (r'\b[a-f0-9]{40}\b', 0.70, 'SHA1'),
            (r'\b[a-f0-9]{64}\b', 0.75, 'SHA256'),
            (r'\b[a-f0-9]{128}\b', 0.70, 'SHA512'),
            (r'\$2[ayb]\$[0-9]{2}\$[./A-Za-z0-9]{53}', 0.80, 'bcrypt'),
            (r'\$6\$[./A-Za-z0-9]+\$[./A-Za-z0-9]{86}', 0.80, 'SHA512-crypt'),
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find hash-based flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            lines = text.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                for pattern, confidence, hash_type in self.hash_patterns:
                    for match in re.finditer(pattern, line, re.IGNORECASE):
                        hash_value = match.group(0)
                        
                        # Boost confidence if near suspicious keywords
                        context_boost = 0
                        if any(keyword in line.lower() for keyword in 
                               ['password', 'secret', 'key', 'hash', 'flag']):
                            context_boost = 0.10
                        
                        results.append(self.create_result(
                            flag=hash_value,
                            confidence=min(0.95, confidence + context_boost),
                            location=f"{filepath.name}:line {line_num}",
                            context=line[:200],
                            hash_type=hash_type,
                            line_number=line_num
                        ))
        
        except Exception as e:
            print(f"Hash detector error: {e}")
        
        return results

