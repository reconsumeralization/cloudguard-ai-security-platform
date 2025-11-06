#!/usr/bin/env python3
"""
Substitution Cipher Decoder
Tries various substitution ciphers to find flags
"""

import re
import string
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class SubstitutionCipherDecoder(BaseFlagFinder):
    """Decode substitution ciphers"""
    
    def __init__(self):
        super().__init__()
        self.priority = 29
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags by decoding substitution ciphers"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Try Atbash cipher
            atbash = self._atbash(text)
            for match in re.finditer(self.flag_pattern, atbash, re.IGNORECASE):
                results.append(self.create_result(
                    flag=match.group(0),
                    confidence=0.83,
                    location=f"{filepath.name}",
                    context="Decoded via Atbash cipher",
                    cipher='atbash',
                    source='substitution_cipher'
                ))
            
            # Try simple letter substitutions (A->N, B->O, etc.)
            for shift in range(1, 26):
                shifted = self._letter_shift(text, shift)
                for match in re.finditer(self.flag_pattern, shifted, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.80,
                        location=f"{filepath.name}",
                        context=f"Decoded via letter shift {shift}",
                        cipher=f'shift_{shift}',
                        source='substitution_cipher'
                    ))
        
        except Exception as e:
            print(f"Substitution cipher decoder error: {e}")
        
        return results
    
    def _atbash(self, text: str) -> str:
        """Apply Atbash cipher (A->Z, B->Y, etc.)"""
        result = []
        for char in text:
            if 'A' <= char <= 'Z':
                result.append(chr(ord('Z') - (ord(char) - ord('A'))))
            elif 'a' <= char <= 'z':
                result.append(chr(ord('z') - (ord(char) - ord('a'))))
            else:
                result.append(char)
        return ''.join(result)
    
    def _letter_shift(self, text: str, shift: int) -> str:
        """Shift letters by N positions"""
        result = []
        for char in text:
            if 'A' <= char <= 'Z':
                result.append(chr((ord(char) - ord('A') + shift) % 26 + ord('A')))
            elif 'a' <= char <= 'z':
                result.append(chr((ord(char) - ord('a') + shift) % 26 + ord('a')))
            else:
                result.append(char)
        return ''.join(result)

