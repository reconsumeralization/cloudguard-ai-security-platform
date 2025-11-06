#!/usr/bin/env python3
"""
ROT13/Caesar Cipher Flag Finder
Tries various rotation ciphers to find flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class ROT13FlagFinder(BaseFlagFinder):
    """Find flags encoded with ROT13 or Caesar cipher"""
    
    def __init__(self):
        super().__init__()
        self.priority = 15
    
    def rot_n(self, text: str, n: int) -> str:
        """Apply ROT-n cipher"""
        result = []
        for char in text:
            if char.isalpha():
                base = ord('A') if char.isupper() else ord('a')
                rotated = chr((ord(char) - base + n) % 26 + base)
                result.append(rotated)
            else:
                result.append(char)
        return ''.join(result)
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Try ROT ciphers to find flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Try all ROT values (1-25)
            for n in range(1, 26):
                rotated = self.rot_n(text, n)
                
                # Search for flags in rotated text
                for match in re.finditer(r'flag\{[^}]+\}', rotated, re.IGNORECASE):
                    flag = match.group(0)
                    
                    # Get original (encoded) version
                    original = self.rot_n(flag, 26 - n)
                    
                    # ROT13 gets slightly higher confidence
                    confidence = 0.85 if n == 13 else 0.75
                    
                    results.append(self.create_result(
                        flag=flag,
                        confidence=confidence,
                        location=f"{filepath.name}",
                        context=f"ROT{n}: {original} → {flag}",
                        rotation=n,
                        original=original,
                        source='rot_cipher'
                    ))
        
        except Exception as e:
            print(f"ROT13 finder error: {e}")
        
        return results

