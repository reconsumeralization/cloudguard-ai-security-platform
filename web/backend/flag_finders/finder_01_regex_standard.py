#!/usr/bin/env python3
"""
Standard Regex Flag Finder
Detects common CTF flag formats: flag{...}, CTF{...}, FLAG{...}
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class StandardRegexFlagFinder(BaseFlagFinder):
    """Find flags using standard regex patterns"""
    
    def __init__(self):
        super().__init__()
        self.priority = 1  # Highest priority
        
        # Common CTF flag patterns
        self.patterns = [
            (r'flag\{[a-zA-Z0-9_\-\@\!\#\$\%\^\&\*\+\=]+\}', 0.95),
            (r'FLAG\{[a-zA-Z0-9_\-\@\!\#\$\%\^\&\*\+\=]+\}', 0.95),
            (r'CTF\{[a-zA-Z0-9_\-\@\!\#\$\%\^\&\*\+\=]+\}', 0.95),
            (r'ctf\{[a-zA-Z0-9_\-\@\!\#\$\%\^\&\*\+\=]+\}', 0.90),
            (r'[A-Z]{2,5}\{[a-zA-Z0-9_\-]+\}', 0.80),  # Generic {xxx}
            (r'flag_[a-zA-Z0-9_]{8,}', 0.75),  # flag_xxxxxxx
            (r'[a-f0-9]{32}', 0.60),  # MD5 hashes
            (r'[a-f0-9]{40}', 0.65),  # SHA1 hashes
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags using regex patterns"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
        except Exception:
            return results
        
        lines = text.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern, confidence in self.patterns:
                for match in re.finditer(pattern, line, re.IGNORECASE):
                    flag = match.group(0)
                    
                    # Get context (50 chars before/after)
                    start = max(0, match.start() - 50)
                    end = min(len(line), match.end() + 50)
                    context = line[start:end]
                    
                    results.append(self.create_result(
                        flag=flag,
                        confidence=confidence,
                        location=f"{filepath.name}:line {line_num}",
                        context=context,
                        pattern=pattern,
                        line_number=line_num
                    ))
        
        return results

