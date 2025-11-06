#!/usr/bin/env python3
"""
Unicode/UTF-8 Flag Finder
Detects flags in various encodings and unicode representations
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class UnicodeFlagFinder(BaseFlagFinder):
    """Find flags in unicode/UTF-8 encoded content"""
    
    def __init__(self):
        super().__init__()
        self.priority = 12
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Decode unicode and search for flags"""
        results = []
        
        # Try multiple encodings
        encodings = ['utf-8', 'utf-16', 'utf-32', 'latin-1', 'cp1252']
        
        for encoding in encodings:
            try:
                text = content.decode(encoding, errors='ignore')
                
                # Look for flags
                for match in re.finditer(r'flag\{[^}]+\}', text, re.IGNORECASE):
                    flag = match.group(0)
                    
                    # Higher confidence if we needed non-UTF-8
                    confidence = 0.75 if encoding == 'utf-8' else 0.85
                    
                    results.append(self.create_result(
                        flag=flag,
                        confidence=confidence,
                        location=f"{filepath.name}",
                        context=text[max(0, match.start()-50):match.end()+50],
                        encoding=encoding
                    ))
            
            except Exception:
                continue
        
        # Also check for unicode escape sequences
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Look for \uXXXX or \UXXXXXXXX patterns
            unicode_pattern = r'(?:\\u[0-9a-fA-F]{4}|\\U[0-9a-fA-F]{8})+'
            
            for match in re.finditer(unicode_pattern, text):
                try:
                    # Decode unicode escapes
                    decoded = bytes(match.group(0), 'utf-8').decode('unicode-escape')
                    
                    # Check if decoded contains flag
                    if 'flag{' in decoded.lower():
                        flag_match = re.search(r'flag\{[^}]+\}', decoded, re.IGNORECASE)
                        if flag_match:
                            results.append(self.create_result(
                                flag=flag_match.group(0),
                                confidence=0.88,
                                location=f"{filepath.name}",
                                context=f"Unicode escape: {match.group(0)[:100]}",
                                unicode_escape=match.group(0),
                                decoded=decoded
                            ))
                except Exception:
                    continue
        
        except Exception as e:
            print(f"Unicode decoder error: {e}")
        
        return results

