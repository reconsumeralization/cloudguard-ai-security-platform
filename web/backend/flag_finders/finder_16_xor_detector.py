#!/usr/bin/env python3
"""
XOR Cipher Flag Finder
Tries common XOR keys to decrypt flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class XORFlagFinder(BaseFlagFinder):
    """Find flags XOR-encrypted with common keys"""
    
    def __init__(self):
        super().__init__()
        self.priority = 16
        
        # Common single-byte XOR keys
        self.common_keys = list(range(1, 256))
    
    def xor_bytes(self, data: bytes, key: int) -> bytes:
        """XOR data with single-byte key"""
        return bytes([b ^ key for b in data])
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Try XOR decryption"""
        results = []
        
        try:
            # Try single-byte XOR
            for key in self.common_keys:
                try:
                    decrypted = self.xor_bytes(content, key)
                    text = decrypted.decode('utf-8', errors='ignore')
                    
                    # Search for flags
                    for match in re.finditer(r'flag\{[^}]+\}', text, re.IGNORECASE):
                        flag = match.group(0)
                        
                        results.append(self.create_result(
                            flag=flag,
                            confidence=0.80,
                            location=f"{filepath.name}",
                            context=f"XOR key 0x{key:02x}: {text[max(0,match.start()-20):match.end()+20]}",
                            xor_key=f"0x{key:02x}",
                            source='xor_decrypt'
                        ))
                
                except Exception:
                    continue
        
        except Exception as e:
            print(f"XOR detector error: {e}")
        
        return results

