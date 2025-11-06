#!/usr/bin/env python3
"""
Frequency Analysis Tool - Cryptanalysis for substitution ciphers and classical crypto
"""

from typing import List, Dict, Tuple
from pathlib import Path
from collections import Counter
import re
import string

from .base import BaseFlagFinder, FlagResult


class FrequencyAnalyzer(BaseFlagFinder):
    """
    Performs frequency analysis for cryptanalysis
    Useful for substitution ciphers, Caesar shifts, etc.
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 34
        
        # English letter frequencies (%)
        self.english_freq = {
            'e': 12.70, 't': 9.06, 'a': 8.17, 'o': 7.51, 'i': 6.97,
            'n': 6.75, 's': 6.33, 'h': 6.09, 'r': 5.99, 'd': 4.25,
            'l': 4.03, 'c': 2.78, 'u': 2.76, 'm': 2.41, 'w': 2.36,
            'f': 2.23, 'g': 2.02, 'y': 1.97, 'p': 1.93, 'b': 1.29,
            'v': 0.98, 'k': 0.77, 'j': 0.15, 'x': 0.15, 'q': 0.10, 'z': 0.07
        }
        
        # Common English words for validation
        self.common_words = set([
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can',
            'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him',
            'his', 'how', 'man', 'new', 'now', 'old', 'see', 'two', 'way',
            'who', 'boy', 'did', 'its', 'let', 'put', 'say', 'she', 'too', 'use',
            'flag', 'ctf', 'key', 'hack', 'code', 'cipher'
        ])
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Decode content
        try:
            text = content.decode('utf-8', errors='ignore')
        except:
            return results
        
        # Look for segments that might be encrypted
        segments = self._find_encrypted_segments(text)
        
        for segment, offset in segments:
            # Try frequency analysis for substitution cipher
            decrypted = self._break_substitution(segment)
            if decrypted:
                results.extend(self._extract_flags(
                    decrypted, offset, "Substitution cipher (frequency analysis)"
                ))
            
            # Try all Caesar shifts
            for shift in range(1, 26):
                shifted = self._caesar_shift(segment, shift)
                if self._looks_like_english(shifted):
                    results.extend(self._extract_flags(
                        shifted, offset, f"Caesar shift {shift}"
                    ))
        
        # Try Vigenère cipher with common keys
        common_keys = ['flag', 'ctf', 'key', 'hack', 'crypto', 'password']
        for key in common_keys:
            decrypted = self._vigenere_decrypt(text, key)
            if self._looks_like_english(decrypted):
                results.extend(self._extract_flags(
                    decrypted, 0, f"Vigenère cipher (key: {key})"
                ))
        
        # Try Transposition cipher (columnar)
        for key_len in range(2, 12):
            decrypted = self._columnar_transposition_decrypt(text, key_len)
            if self._looks_like_english(decrypted):
                results.extend(self._extract_flags(
                    decrypted, 0, f"Columnar transposition (key length: {key_len})"
                ))
        
        return results
    
    def _find_encrypted_segments(self, text: str) -> List[Tuple[str, int]]:
        """Find segments that might be encrypted"""
        segments = []
        
        # Look for blocks of text with unusual character distribution
        pattern = r'[A-Za-z]{30,}'
        for match in re.finditer(pattern, text):
            segment = match.group(0)
            
            # Check if frequency distribution is unusual
            if self._has_unusual_frequency(segment):
                segments.append((segment, match.start()))
        
        return segments
    
    def _has_unusual_frequency(self, text: str) -> bool:
        """Check if text has unusual letter frequency"""
        text_lower = text.lower()
        letter_count = sum(c.isalpha() for c in text_lower)
        
        if letter_count < 20:
            return False
        
        freq = Counter(c for c in text_lower if c.isalpha())
        
        # Check if 'e' (most common in English) is suspiciously rare
        e_ratio = freq.get('e', 0) / letter_count
        if e_ratio < 0.08:  # Normal is ~12.7%
            return True
        
        # Check if distribution is too flat
        top_letter_ratio = max(freq.values()) / letter_count
        if top_letter_ratio < 0.09:  # Should be ~12.7% for 'e'
            return True
        
        return False
    
    def _break_substitution(self, ciphertext: str) -> str:
        """Attempt to break simple substitution cipher using frequency analysis"""
        ciphertext_lower = ciphertext.lower()
        
        # Get frequency distribution
        freq = Counter(c for c in ciphertext_lower if c.isalpha())
        if not freq:
            return ""
        
        # Sort by frequency
        sorted_cipher = [item[0] for item in freq.most_common()]
        sorted_english = sorted(self.english_freq.keys(), key=lambda k: self.english_freq[k], reverse=True)
        
        # Create mapping
        mapping = {}
        for i, cipher_char in enumerate(sorted_cipher[:len(sorted_english)]):
            mapping[cipher_char] = sorted_english[i]
        
        # Apply mapping
        plaintext = []
        for c in ciphertext:
            if c.lower() in mapping:
                decrypted = mapping[c.lower()]
                plaintext.append(decrypted.upper() if c.isupper() else decrypted)
            else:
                plaintext.append(c)
        
        result = ''.join(plaintext)
        
        # Validate result
        if self._looks_like_english(result):
            return result
        
        return ""
    
    def _caesar_shift(self, text: str, shift: int) -> str:
        """Apply Caesar shift"""
        result = []
        for c in text:
            if c.isalpha():
                base = ord('A') if c.isupper() else ord('a')
                shifted = chr((ord(c) - base - shift) % 26 + base)
                result.append(shifted)
            else:
                result.append(c)
        return ''.join(result)
    
    def _vigenere_decrypt(self, ciphertext: str, key: str) -> str:
        """Decrypt Vigenère cipher"""
        key = key.lower()
        result = []
        key_index = 0
        
        for c in ciphertext:
            if c.isalpha():
                base = ord('A') if c.isupper() else ord('a')
                key_char = key[key_index % len(key)]
                shift = ord(key_char) - ord('a')
                decrypted = chr((ord(c) - base - shift) % 26 + base)
                result.append(decrypted)
                key_index += 1
            else:
                result.append(c)
        
        return ''.join(result)
    
    def _columnar_transposition_decrypt(self, ciphertext: str, key_length: int) -> str:
        """Decrypt columnar transposition cipher"""
        # Remove non-alpha characters
        clean = ''.join(c for c in ciphertext if c.isalpha())
        
        if len(clean) < key_length:
            return ""
        
        # Calculate column heights
        num_rows = len(clean) // key_length
        remainder = len(clean) % key_length
        
        # Read column by column
        result = [''] * len(clean)
        index = 0
        
        for col in range(key_length):
            col_height = num_rows + (1 if col < remainder else 0)
            for row in range(col_height):
                if index < len(clean):
                    pos = row * key_length + col
                    if pos < len(result):
                        result[pos] = clean[index]
                    index += 1
        
        return ''.join(result)
    
    def _looks_like_english(self, text: str) -> bool:
        """Heuristic to check if text looks like English"""
        if len(text) < 10:
            return False
        
        text_lower = text.lower()
        words = re.findall(r'[a-z]+', text_lower)
        
        if not words:
            return False
        
        # Check for common English words
        common_word_count = sum(1 for word in words if word in self.common_words)
        if common_word_count / len(words) > 0.2:
            return True
        
        # Check letter frequency correlation
        letter_count = sum(c.isalpha() for c in text_lower)
        if letter_count < 20:
            return False
        
        freq = Counter(c for c in text_lower if c.isalpha())
        
        # Check if top letters match English
        top_5_cipher = set(item[0] for item in freq.most_common(5))
        top_5_english = set(list(self.english_freq.keys())[:5])
        
        overlap = len(top_5_cipher & top_5_english)
        return overlap >= 2
    
    def _extract_flags(self, text: str, offset: int, method: str) -> List[FlagResult]:
        """Extract flags from decrypted text"""
        results = []
        
        flag_pattern = re.compile(
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|'
            r'CTF\{[^}]{6,}\}',
            re.IGNORECASE
        )
        
        for match in flag_pattern.finditer(text):
            results.append(FlagResult(
                flag=match.group(0),
                confidence=0.88,
                finder=self.__class__.__name__,
                location=f"offset {offset + match.start()}",
                context=f"Cryptanalysis: {method}"
            ))
        
        return results


if __name__ == '__main__':
    import asyncio
    
    async def test():
        analyzer = FrequencyAnalyzer()
        
        # Test Caesar cipher
        plaintext = "flag{frequency_analysis_works}"
        caesar_encrypted = []
        shift = 13  # ROT13
        
        for c in plaintext:
            if c.isalpha():
                base = ord('a')
                caesar_encrypted.append(chr((ord(c) - base + shift) % 26 + base))
            else:
                caesar_encrypted.append(c)
        
        encrypted = ''.join(caesar_encrypted)
        print(f"Encrypted: {encrypted}")
        
        results = await analyzer.find_flags(Path("test.txt"), encrypted.encode())
        
        print("\nFrequency Analysis Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    Method: {r.context}")
    
    asyncio.run(test())

