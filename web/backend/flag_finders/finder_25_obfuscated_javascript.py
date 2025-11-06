#!/usr/bin/env python3
"""
Obfuscated JavaScript Flag Finder
Decodes common JavaScript obfuscation techniques
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class ObfuscatedJavaScriptFinder(BaseFlagFinder):
    """Find flags in obfuscated JavaScript"""
    
    def __init__(self):
        super().__init__()
        self.priority = 25
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in obfuscated JS"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Check if JavaScript
            if not self._is_javascript(text):
                return results
            
            # Decode various obfuscation techniques
            decoded_variants = []
            
            # String.fromCharCode
            decoded_variants.extend(self._decode_fromcharcode(text))
            
            # Eval statements
            decoded_variants.extend(self._extract_eval_content(text))
            
            # Unicode escapes
            decoded_variants.extend(self._decode_unicode_escapes(text))
            
            # Hex strings
            decoded_variants.extend(self._decode_hex_strings(text))
            
            # Search all decoded variants
            for variant in decoded_variants:
                for match in re.finditer(self.flag_pattern, variant, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.87,
                        location=f"{filepath.name}",
                        context=variant[max(0, match.start()-30):match.end()+30],
                        source='obfuscated_javascript'
                    ))
        
        except Exception as e:
            print(f"Obfuscated JavaScript finder error: {e}")
        
        return results
    
    def _is_javascript(self, text: str) -> bool:
        """Check if content looks like JavaScript"""
        js_indicators = ['function', 'var ', 'let ', 'const ', '=>', 'eval(', 'String.fromCharCode']
        return any(indicator in text for indicator in js_indicators)
    
    def _decode_fromcharcode(self, text: str) -> List[str]:
        """Decode String.fromCharCode obfuscation"""
        decoded = []
        
        # Find String.fromCharCode(...) calls
        pattern = r'String\.fromCharCode\(([\d,\s]+)\)'
        for match in re.finditer(pattern, text):
            try:
                char_codes = [int(c.strip()) for c in match.group(1).split(',')]
                decoded_str = ''.join(chr(c) for c in char_codes if 0 <= c <= 127)
                decoded.append(decoded_str)
            except:
                continue
        
        return decoded
    
    def _extract_eval_content(self, text: str) -> List[str]:
        """Extract content from eval() statements"""
        extracted = []
        
        # Find eval("...") and eval('...')
        patterns = [
            r'eval\("([^"]+)"\)',
            r"eval\('([^']+)'\)"
        ]
        
        for pattern in patterns:
            for match in re.finditer(pattern, text):
                extracted.append(match.group(1))
        
        return extracted
    
    def _decode_unicode_escapes(self, text: str) -> List[str]:
        """Decode Unicode escape sequences"""
        try:
            # Replace \uXXXX with actual characters
            decoded = text.encode('utf-8').decode('unicode_escape')
            return [decoded]
        except:
            return []
    
    def _decode_hex_strings(self, text: str) -> List[str]:
        """Decode hex-encoded strings in JS"""
        decoded = []
        
        # Find patterns like "\x66\x6c\x61\x67"
        pattern = r'(?:\\x[0-9a-fA-F]{2})+'
        for match in re.finditer(pattern, text):
            try:
                hex_str = match.group(0)
                # Remove \x and decode
                hex_bytes = bytes.fromhex(hex_str.replace('\\x', ''))
                decoded.append(hex_bytes.decode('utf-8', errors='ignore'))
            except:
                continue
        
        return decoded

