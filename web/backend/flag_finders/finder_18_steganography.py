#!/usr/bin/env python3
"""
Steganography Flag Finder
Basic LSB steganography detection in images
"""

from pathlib import Path
from typing import List
import re
from .base import BaseFlagFinder, FlagResult

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class SteganographyFlagFinder(BaseFlagFinder):
    """Detect flags hidden via LSB steganography"""
    
    def __init__(self):
        super().__init__()
        self.priority = 18
        self.supported_extensions = ['.png', '.bmp']
        self.enabled = PIL_AVAILABLE
    
    def extract_lsb(self, content: bytes, max_bytes: int = 10000) -> str:
        """Extract LSB data from image"""
        if not self.enabled:
            return ""
        
        try:
            import io
            img = Image.open(io.BytesIO(content))
            
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            pixels = list(img.getdata())
            binary = ''
            
            for pixel in pixels[:max_bytes]:
                for value in pixel[:3]:  # RGB
                    binary += str(value & 1)  # Get LSB
            
            # Convert binary to bytes
            extracted = ''
            for i in range(0, len(binary), 8):
                byte = binary[i:i+8]
                if len(byte) == 8:
                    char_code = int(byte, 2)
                    if 32 <= char_code <= 126:  # Printable ASCII
                        extracted += chr(char_code)
                    else:
                        break  # Stop at non-printable
            
            return extracted
        
        except Exception:
            return ""
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract LSB data and search for flags"""
        if not self.enabled:
            return []
        
        results = []
        
        try:
            extracted = self.extract_lsb(content)
            
            if extracted:
                # Search for flags in extracted data
                for match in re.finditer(r'flag\{[^}]+\}', extracted, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.95,
                        location=f"{filepath.name}:LSB",
                        context=f"LSB extraction: {extracted[max(0,match.start()-30):match.end()+30]}",
                        source='steganography_lsb'
                    ))
        
        except Exception as e:
            print(f"Steganography error: {e}")
        
        return results

