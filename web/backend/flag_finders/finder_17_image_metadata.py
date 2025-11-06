#!/usr/bin/env python3
"""
Image Metadata Flag Finder
Extracts EXIF and metadata from images looking for flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult

try:
    from PIL import Image
    from PIL.ExifTags import TAGS
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ImageMetadataFlagFinder(BaseFlagFinder):
    """Find flags hidden in image metadata"""
    
    def __init__(self):
        super().__init__()
        self.priority = 17
        self.supported_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']
        self.enabled = PIL_AVAILABLE
        
        if not self.enabled:
            print("⚠️  Image metadata finder disabled (PIL not available)")
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract and search image metadata"""
        if not self.enabled:
            return []
        
        results = []
        
        try:
            import io
            img = Image.open(io.BytesIO(content))
            
            # Get EXIF data
            exif_data = img.getexif()
            
            if exif_data:
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    
                    if isinstance(value, (str, bytes)):
                        value_str = str(value)
                        
                        # Search for flags
                        flag_match = re.search(r'flag\{[^}]+\}', value_str, re.IGNORECASE)
                        if flag_match:
                            results.append(self.create_result(
                                flag=flag_match.group(0),
                                confidence=0.92,
                                location=f"{filepath.name}:EXIF",
                                context=f"EXIF {tag}: {value_str[:100]}",
                                exif_tag=tag,
                                source='image_exif'
                            ))
            
            # Check image comment
            if hasattr(img, 'info'):
                for key, value in img.info.items():
                    if isinstance(value, str):
                        flag_match = re.search(r'flag\{[^}]+\}', value, re.IGNORECASE)
                        if flag_match:
                            results.append(self.create_result(
                                flag=flag_match.group(0),
                                confidence=0.90,
                                location=f"{filepath.name}:metadata",
                                context=f"{key}: {value[:100]}",
                                metadata_key=key,
                                source='image_metadata'
                            ))
        
        except Exception as e:
            print(f"Image metadata error: {e}")
        
        return results

