#!/usr/bin/env python3
"""
DNS TXT Record Flag Finder
Extracts flags from DNS query logs and TXT records
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class DNSTXTFlagFinder(BaseFlagFinder):
    """Find flags in DNS TXT records or logs"""
    
    def __init__(self):
        super().__init__()
        self.priority = 19
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Parse DNS data for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            lines = text.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                # Look for DNS query patterns
                if any(keyword in line.lower() for keyword in ['dns', 'txt', 'query', 'response', 'nslookup']):
                    # Search for flags in the line
                    flag_match = re.search(r'flag\{[^}]+\}', line, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.88,
                            location=f"{filepath.name}:line {line_num}",
                            context=line[:200],
                            line_number=line_num,
                            source='dns_txt'
                        ))
                    
                    # Look for base64 in DNS (common exfiltration technique)
                    b64_match = re.search(r'[A-Za-z0-9+/]{30,}={0,2}', line)
                    if b64_match:
                        try:
                            import base64
                            decoded = base64.b64decode(b64_match.group(0)).decode('utf-8', errors='ignore')
                            if 'flag{' in decoded.lower():
                                flag_match = re.search(r'flag\{[^}]+\}', decoded, re.IGNORECASE)
                                if flag_match:
                                    results.append(self.create_result(
                                        flag=flag_match.group(0),
                                        confidence=0.92,
                                        location=f"{filepath.name}:line {line_num}",
                                        context=f"DNS base64: {decoded[:100]}",
                                        line_number=line_num,
                                        source='dns_exfiltration'
                                    ))
                        except Exception:
                            pass
        
        except Exception as e:
            print(f"DNS TXT finder error: {e}")
        
        return results

