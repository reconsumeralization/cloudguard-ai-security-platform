#!/usr/bin/env python3
"""
Base64 Flag Finder
Decodes base64 strings and searches for flags
"""

import re
import base64
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class Base64FlagFinder(BaseFlagFinder):
    """Find flags hidden in base64 encoded data"""
    
    def __init__(self):
        super().__init__()
        self.priority = 5
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Decode base64 and search for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Find base64-looking strings (at least 20 chars)
            base64_pattern = r'[A-Za-z0-9+/]{20,}={0,2}'
            
            for match in re.finditer(base64_pattern, text):
                try:
                    encoded = match.group(0)
                    decoded = base64.b64decode(encoded).decode('utf-8', errors='ignore')
                    
                    # Search decoded content for flags
                    flag_match = re.search(r'flag\{[^}]+\}', decoded, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.90,
                            location=f"{filepath.name}",
                            context=f"Base64: {encoded[:50]}... → {decoded[:100]}",
                            encoded=encoded[:100],
                            decoded=decoded[:200]
                        ))
                    
                    # Also check for other interesting patterns
                    if any(keyword in decoded.lower() for keyword in ['password', 'secret', 'key']):
                        results.append(self.create_result(
                            flag=decoded,
                            confidence=0.70,
                            location=f"{filepath.name}",
                            context=f"Base64 decoded: {decoded[:100]}",
                            encoded=encoded[:100],
                            decoded=decoded[:200],
                            type='secret'
                        ))
                
                except Exception:
                    continue  # Not valid base64
        
        except Exception as e:
            print(f"Base64 decoder error: {e}")
        
        return results

