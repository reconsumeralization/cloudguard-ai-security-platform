#!/usr/bin/env python3
"""
QR Code Scanner
Extracts flags from QR codes in images
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class QRCodeScanner(BaseFlagFinder):
    """Scan QR codes in images for flags"""
    
    def __init__(self):
        super().__init__()
        self.priority = 28
        self.has_pyzbar = False
        self.has_pil = False
        
        try:
            from pyzbar.pyzbar import decode
            self.decode = decode
            self.has_pyzbar = True
        except ImportError:
            pass
        
        try:
            from PIL import Image
            self.Image = Image
            self.has_pil = True
        except ImportError:
            pass
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in QR codes"""
        results = []
        
        if not self.has_pyzbar or not self.has_pil:
            return results  # Dependencies not available
        
        try:
            # Check if image file
            if not self._is_image(filepath):
                return results
            
            # Open image
            import io
            image = self.Image.open(io.BytesIO(content))
            
            # Decode QR codes
            decoded_objects = self.decode(image)
            
            for obj in decoded_objects:
                data = obj.data.decode('utf-8', errors='ignore')
                
                # Search for flags in QR code data
                for match in re.finditer(self.flag_pattern, data, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.94,
                        location=f"{filepath.name} (QR code)",
                        context=f"QR data: {data}",
                        qr_type=obj.type,
                        source='qr_code'
                    ))
        
        except Exception as e:
            print(f"QR code scanner error: {e}")
        
        return results
    
    def _is_image(self, filepath: Path) -> bool:
        """Check if file is an image"""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        return filepath.suffix.lower() in image_extensions

