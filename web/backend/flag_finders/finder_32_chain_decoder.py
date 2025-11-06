#!/usr/bin/env python3
"""
Intelligent Chain Decoder - Automatically tries multiple decoding steps
Learns effective decode chains and applies them adaptively
"""

from typing import List, Tuple, Callable, Optional
from pathlib import Path
import base64
import codecs
import re
import itertools

from .base import BaseFlagFinder, FlagResult


class ChainDecoder(BaseFlagFinder):
    """
    Tries multiple decoding steps in intelligent sequences
    Learns which chains work best for different file types
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 32
        
        # Define decoding functions
        self.decoders = {
            'base64': self._decode_base64,
            'hex': self._decode_hex,
            'url': self._decode_url,
            'rot13': self._decode_rot13,
            'reverse': self._decode_reverse,
            'base32': self._decode_base32,
            'ascii85': self._decode_ascii85,
            'uu': self._decode_uu,
            'quote': self._decode_quoted_printable,
        }
        
        # Common effective chains (based on CTF patterns)
        self.known_chains = [
            ['base64', 'base64'],  # Double base64
            ['hex', 'base64'],
            ['base64', 'hex'],
            ['url', 'base64'],
            ['base64', 'rot13'],
            ['hex', 'reverse'],
            ['base64', 'reverse', 'base64'],  # Triple chain
            ['hex', 'hex'],
            ['base32', 'base64'],
        ]
        
        # Pattern to detect encoded data
        self.encoding_patterns = {
            'base64': re.compile(r'[A-Za-z0-9+/]{20,}={0,2}'),
            'hex': re.compile(r'(?:[0-9a-fA-F]{2}){10,}'),
            'base32': re.compile(r'[A-Z2-7]{16,}={0,6}'),
        }
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Try decoding as text
        texts = []
        for encoding in ['utf-8', 'latin-1']:
            try:
                texts.append(content.decode(encoding, errors='ignore'))
            except:
                continue
        
        if not texts:
            return results
        
        text = max(texts, key=len)
        
        # Try known effective chains first
        for chain in self.known_chains:
            chain_results = await self._try_decode_chain(text, chain, filepath)
            results.extend(chain_results)
        
        # Try automatic chain generation for detected encodings
        detected = self._detect_encodings(text)
        if detected:
            # Generate permutations of detected encodings
            for length in [2, 3]:
                for chain in itertools.permutations(detected, min(length, len(detected))):
                    chain_results = await self._try_decode_chain(text, list(chain), filepath)
                    results.extend(chain_results)
        
        # Try exhaustive short chains (2 steps) for small content
        if len(text) < 10000:
            for dec1 in ['base64', 'hex', 'url']:
                for dec2 in ['base64', 'hex', 'rot13']:
                    if [dec1, dec2] not in self.known_chains:
                        chain_results = await self._try_decode_chain(
                            text, [dec1, dec2], filepath
                        )
                        results.extend(chain_results)
        
        return results
    
    def _detect_encodings(self, text: str) -> List[str]:
        """Detect likely encodings in text"""
        detected = []
        
        for enc_name, pattern in self.encoding_patterns.items():
            if pattern.search(text):
                detected.append(enc_name)
        
        return detected
    
    async def _try_decode_chain(
        self,
        text: str,
        chain: List[str],
        filepath: Path
    ) -> List[FlagResult]:
        """Try a specific decode chain"""
        results = []
        current = text
        
        try:
            # Apply each decoder in sequence
            for decoder_name in chain:
                if decoder_name in self.decoders:
                    decoded = self.decoders[decoder_name](current)
                    if decoded:
                        current = decoded
                    else:
                        return []  # Chain failed
            
            # Search for flags in decoded result
            flag_pattern = re.compile(
                r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|'
                r'CTF\{[^}]{6,}\}',
                re.IGNORECASE
            )
            
            matches = flag_pattern.finditer(current)
            for match in matches:
                flag = match.group(0)
                confidence = 0.85 + (len(chain) * 0.03)  # Boost for longer chains
                
                results.append(FlagResult(
                    flag=flag,
                    confidence=min(0.98, confidence),
                    finder=self.__class__.__name__,
                    location=str(filepath),
                    context=f"Decode chain: {' -> '.join(chain)}"
                ))
        
        except Exception:
            pass
        
        return results
    
    # Decoder implementations
    
    def _decode_base64(self, text: str) -> Optional[str]:
        """Decode base64"""
        try:
            # Extract base64-like strings
            pattern = re.compile(r'[A-Za-z0-9+/]{20,}={0,2}')
            matches = pattern.findall(text)
            
            decoded_parts = []
            for match in matches:
                try:
                    decoded = base64.b64decode(match).decode('utf-8', errors='ignore')
                    decoded_parts.append(decoded)
                except:
                    continue
            
            if decoded_parts:
                return ' '.join(decoded_parts)
            
            # Try full text
            return base64.b64decode(text).decode('utf-8', errors='ignore')
        except:
            return None
    
    def _decode_hex(self, text: str) -> Optional[str]:
        """Decode hexadecimal"""
        try:
            # Remove spaces and common separators
            cleaned = re.sub(r'[^0-9a-fA-F]', '', text)
            if len(cleaned) % 2 != 0:
                cleaned = cleaned[:-1]
            
            decoded = bytes.fromhex(cleaned).decode('utf-8', errors='ignore')
            return decoded if decoded else None
        except:
            return None
    
    def _decode_url(self, text: str) -> Optional[str]:
        """Decode URL encoding"""
        try:
            import urllib.parse
            return urllib.parse.unquote(text)
        except:
            return None
    
    def _decode_rot13(self, text: str) -> Optional[str]:
        """Decode ROT13"""
        try:
            return codecs.decode(text, 'rot_13')
        except:
            return None
    
    def _decode_reverse(self, text: str) -> Optional[str]:
        """Reverse text"""
        return text[::-1]
    
    def _decode_base32(self, text: str) -> Optional[str]:
        """Decode base32"""
        try:
            pattern = re.compile(r'[A-Z2-7]{16,}={0,6}')
            matches = pattern.findall(text)
            
            decoded_parts = []
            for match in matches:
                try:
                    decoded = base64.b32decode(match).decode('utf-8', errors='ignore')
                    decoded_parts.append(decoded)
                except:
                    continue
            
            return ' '.join(decoded_parts) if decoded_parts else None
        except:
            return None
    
    def _decode_ascii85(self, text: str) -> Optional[str]:
        """Decode ASCII85"""
        try:
            return base64.a85decode(text).decode('utf-8', errors='ignore')
        except:
            return None
    
    def _decode_uu(self, text: str) -> Optional[str]:
        """Decode UUencoding"""
        try:
            import uu
            import io
            
            input_buffer = io.BytesIO(text.encode())
            output_buffer = io.BytesIO()
            uu.decode(input_buffer, output_buffer)
            return output_buffer.getvalue().decode('utf-8', errors='ignore')
        except:
            return None
    
    def _decode_quoted_printable(self, text: str) -> Optional[str]:
        """Decode quoted-printable"""
        try:
            import quopri
            decoded = quopri.decodestring(text.encode())
            return decoded.decode('utf-8', errors='ignore')
        except:
            return None


if __name__ == '__main__':
    import asyncio
    
    async def test():
        finder = ChainDecoder()
        
        # Test double base64
        test1 = base64.b64encode(base64.b64encode(b"flag{double_encoded}")).decode()
        
        # Test hex -> base64
        test2_inner = base64.b64encode(b"flag{hex_then_base64}").hex()
        
        test_cases = [
            (test1.encode(), "Double base64"),
            (test2_inner.encode(), "Hex then base64"),
        ]
        
        for test_data, desc in test_cases:
            print(f"\nTest: {desc}")
            results = await finder.find_flags(Path("test.txt"), test_data)
            for r in results:
                print(f"  ✓ {r.flag}")
                print(f"    Chain: {r.context}")
    
    asyncio.run(test())

