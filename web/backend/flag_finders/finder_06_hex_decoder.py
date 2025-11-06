#!/usr/bin/env python3
"""
Hex Decoder Flag Finder
Decodes hex strings and searches for flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class HexDecoderFlagFinder(BaseFlagFinder):
    """Find flags hidden in hex encoded data"""
    
    def __init__(self):
        super().__init__()
        self.priority = 6
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Decode hex and search for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Find hex strings (at least 20 chars, even length)
            hex_pattern = r'(?:0x)?[0-9a-fA-F]{20,}'
            
            for match in re.finditer(hex_pattern, text):
                try:
                    hex_str = match.group(0).replace('0x', '')
                    
                    # Must be even length
                    if len(hex_str) % 2 != 0:
                        continue
                    
                    decoded = bytes.fromhex(hex_str).decode('utf-8', errors='ignore')
                    
                    # Search for flags
                    flag_match = re.search(r'flag\{[^}]+\}', decoded, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.88,
                            location=f"{filepath.name}",
                            context=f"Hex: {hex_str[:50]}... → {decoded[:100]}",
                            encoded_hex=hex_str[:100],
                            decoded=decoded[:200]
                        ))
                
                except Exception:
                    continue  # Not valid hex
        
        except Exception as e:
            print(f"Hex decoder error: {e}")
        
        return results

