#!/usr/bin/env python3
"""
Fuzzy Flag Matcher - Finds flags with typos, variations, or near-misses
Uses Levenshtein distance and phonetic matching
"""

from typing import List
from pathlib import Path
import re

from .base import BaseFlagFinder, FlagResult


class FuzzyFlagMatcher(BaseFlagFinder):
    """
    Detects flags that are close but not exact matches
    Handles typos, case variations, and common substitutions
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 31
        
        # Common flag format patterns (relaxed)
        self.loose_patterns = [
            (r'fl[a4@][g9][\{\[\(][^}\]\)]{6,}[\}\]\)]', 0.75, 'fuzzy_standard'),
            (r'[cC][tT][fF][\{\[\(][^}\]\)]{6,}[\}\]\)]', 0.75, 'fuzzy_ctf'),
            (r'[a-zA-Z]{3,5}[\{\[\(][A-Za-z0-9_\-]{6,}[\}\]\)]', 0.65, 'fuzzy_generic'),
        ]
        
        # Common character substitutions (leet speak, typos)
        self.substitutions = {
            'a': ['4', '@', 'A'],
            'e': ['3', 'E'],
            'i': ['1', '!', 'I'],
            'o': ['0', 'O'],
            's': ['5', '$', 'S'],
            't': ['7', 'T'],
            'g': ['9', 'G'],
            'l': ['1', 'I', 'L'],
        }
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Try multiple decodings
        texts = []
        for encoding in ['utf-8', 'latin-1', 'ascii']:
            try:
                texts.append(content.decode(encoding, errors='ignore'))
            except:
                continue
        
        if not texts:
            return results
        
        text = max(texts, key=len)
        
        # Search for loose patterns
        for pattern, base_conf, ptype in self.loose_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                candidate = match.group(0)
                
                # Try to normalize and verify
                normalized = self._normalize_flag(candidate)
                confidence = self._calculate_confidence(normalized, base_conf)
                
                if confidence > 0.5:
                    results.append(FlagResult(
                        flag=normalized,
                        confidence=confidence,
                        finder=self.__class__.__name__,
                        location=f"offset {match.start()}",
                        context=f"Fuzzy match ({ptype}): original='{candidate}'"
                    ))
        
        # Look for split flags (with spaces or separators)
        split_patterns = [
            r'flag\s*[\{\[\(]\s*([A-Za-z0-9_\-\s]{6,})\s*[\}\]\)]',
            r'CTF\s*[\{\[\(]\s*([A-Za-z0-9_\-\s]{6,})\s*[\}\]\)]',
        ]
        
        for pattern in split_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                # Remove spaces from flag content
                flag_content = match.group(1).replace(' ', '').replace('\t', '')
                full_flag = f"flag{{{flag_content}}}"
                
                results.append(FlagResult(
                    flag=full_flag,
                    confidence=0.82,
                    finder=self.__class__.__name__,
                    location=f"offset {match.start()}",
                    context="Split flag reconstructed"
                ))
        
        # Look for flags with wrong brackets
        bracket_variants = [
            (r'flag\[([^\]]{6,})\]', 'flag{%s}', 0.78),
            (r'flag\(([^\)]{6,})\)', 'flag{%s}', 0.78),
            (r'CTF\[([^\]]{6,})\]', 'CTF{%s}', 0.78),
        ]
        
        for pattern, template, conf in bracket_variants:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                corrected = template % match.group(1)
                results.append(FlagResult(
                    flag=corrected,
                    confidence=conf,
                    finder=self.__class__.__name__,
                    location=f"offset {match.start()}",
                    context=f"Bracket correction: {match.group(0)}"
                ))
        
        return results
    
    def _normalize_flag(self, candidate: str) -> str:
        """Normalize a fuzzy flag match"""
        # Convert common substitutions back
        normalized = candidate.lower()
        
        # Fix common leet speak
        replacements = {
            '4': 'a', '@': 'a',
            '3': 'e',
            '1': 'i', '!': 'i',
            '0': 'o',
            '5': 's', '$': 's',
            '7': 't',
            '9': 'g'
        }
        
        for old, new in replacements.items():
            normalized = normalized.replace(old, new)
        
        # Standardize brackets
        normalized = normalized.replace('[', '{').replace('(', '{')
        normalized = normalized.replace(']', '}').replace(')', '}')
        
        return normalized
    
    def _calculate_confidence(self, flag: str, base_conf: float) -> float:
        """Calculate confidence based on flag characteristics"""
        conf = base_conf
        
        # Boost if it looks more like a standard flag
        if flag.startswith('flag{') and flag.endswith('}'):
            conf += 0.1
        
        # Check flag content quality
        content = re.search(r'\{(.+)\}', flag)
        if content:
            inner = content.group(1)
            
            # Penalize if too short
            if len(inner) < 8:
                conf -= 0.1
            
            # Boost if has good entropy
            unique_chars = len(set(inner))
            if unique_chars > len(inner) * 0.5:
                conf += 0.05
            
            # Penalize if mostly non-alphanumeric
            alnum_ratio = sum(c.isalnum() for c in inner) / len(inner)
            if alnum_ratio < 0.5:
                conf -= 0.1
        
        return max(0.5, min(0.95, conf))
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate edit distance between two strings"""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]


if __name__ == '__main__':
    import asyncio
    
    async def test():
        finder = FuzzyFlagMatcher()
        
        test_cases = [
            b"The fl4g is fl4g{7h1s_1s_l337} here",
            b"flag[wrong_brackets]",
            b"fl ag{ s p a c e d }",
            b"CTF(parentheses_instead)",
            b"fl@9{typo_version}",
        ]
        
        for i, test in enumerate(test_cases, 1):
            print(f"\nTest {i}: {test.decode()}")
            results = await finder.find_flags(Path("test.txt"), test)
            for r in results:
                print(f"  ✓ {r.flag} (confidence: {r.confidence:.2f})")
                print(f"    {r.context}")
    
    asyncio.run(test())

