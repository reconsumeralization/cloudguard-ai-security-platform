#!/usr/bin/env python3
"""
Morse Code Decoder
Decodes Morse code to find flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class MorseCodeDecoder(BaseFlagFinder):
    """Decode Morse code"""
    
    def __init__(self):
        super().__init__()
        self.priority = 30
        
        # Morse code dictionary
        self.morse_to_char = {
            '.-': 'A', '-...': 'B', '-.-.': 'C', '-..': 'D', '.': 'E',
            '..-.': 'F', '--.': 'G', '....': 'H', '..': 'I', '.---': 'J',
            '-.-': 'K', '.-..': 'L', '--': 'M', '-.': 'N', '---': 'O',
            '.--.': 'P', '--.-': 'Q', '.-.': 'R', '...': 'S', '-': 'T',
            '..-': 'U', '...-': 'V', '.--': 'W', '-..-': 'X', '-.--': 'Y',
            '--..': 'Z',
            '-----': '0', '.----': '1', '..---': '2', '...--': '3',
            '....-': '4', '.....': '5', '-....': '6', '--...': '7',
            '---..': '8', '----.': '9',
            '{': '{', '}': '}', '_': '_'
        }
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags by decoding Morse code"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Look for Morse code patterns
            # Morse code uses dots, dashes, and spaces
            if self._looks_like_morse(text):
                decoded = self._decode_morse(text)
                
                # Search for flags in decoded text
                for match in re.finditer(self.flag_pattern, decoded, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.91,
                        location=f"{filepath.name}",
                        context=f"Decoded Morse: {decoded[max(0, match.start()-20):match.end()+20]}",
                        source='morse_code'
                    ))
        
        except Exception as e:
            print(f"Morse code decoder error: {e}")
        
        return results
    
    def _looks_like_morse(self, text: str) -> bool:
        """Check if text looks like Morse code"""
        # Morse code is primarily dots, dashes, and spaces
        morse_chars = set('.- \n\r\t')
        text_chars = set(text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\t', ''))
        
        if not text_chars:
            return False
        
        # At least 80% of non-whitespace chars should be dots or dashes
        morse_ratio = len(text_chars & set('.-')) / len(text_chars)
        return morse_ratio > 0.8
    
    def _decode_morse(self, text: str) -> str:
        """Decode Morse code to text"""
        # Split by word boundaries (double spaces or more)
        words = re.split(r'\s{2,}', text.strip())
        
        decoded_words = []
        for word in words:
            # Split by character boundaries (single spaces)
            chars = word.split(' ')
            decoded_chars = []
            
            for char in chars:
                char = char.strip()
                if char in self.morse_to_char:
                    decoded_chars.append(self.morse_to_char[char])
                elif char:
                    decoded_chars.append('?')
            
            if decoded_chars:
                decoded_words.append(''.join(decoded_chars))
        
        return ' '.join(decoded_words)

