#!/usr/bin/env python3
"""
Polyglot File Detector
Detects flags in polyglot files (files valid as multiple formats)
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class PolyglotDetector(BaseFlagFinder):
    """Detect flags in polyglot files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 26
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in polyglot files"""
        results = []
        
        try:
            # Check for common polyglot signatures
            if self._is_polyglot(content):
                # Try multiple interpretations
                
                # As text
                text = content.decode('utf-8', errors='ignore')
                for match in re.finditer(self.flag_pattern, text, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.89,
                        location=f"{filepath.name}",
                        context="Polyglot file (text layer)",
                        source='polyglot_text'
                    ))
                
                # As binary strings
                strings = self._extract_binary_strings(content)
                for string in strings:
                    for match in re.finditer(self.flag_pattern, string, re.IGNORECASE):
                        results.append(self.create_result(
                            flag=match.group(0),
                            confidence=0.87,
                            location=f"{filepath.name}",
                            context="Polyglot file (binary layer)",
                            source='polyglot_binary'
                        ))
        
        except Exception as e:
            print(f"Polyglot detector error: {e}")
        
        return results
    
    def _is_polyglot(self, content: bytes) -> bool:
        """Check if file might be polyglot"""
        # Check for multiple magic bytes
        signatures = [
            b'%PDF',           # PDF
            b'\x89PNG',        # PNG
            b'GIF8',           # GIF
            b'\xff\xd8\xff',   # JPEG
            b'PK\x03\x04',     # ZIP
            b'\x1f\x8b',       # GZIP
            b'<!DOCTYPE',      # HTML
            b'<?xml',          # XML
        ]
        
        # Count how many signatures match
        matches = sum(1 for sig in signatures if sig in content[:1000])
        return matches >= 2  # Likely polyglot if 2+ formats detected
    
    def _extract_binary_strings(self, data: bytes) -> List[str]:
        """Extract strings from binary data"""
        strings = []
        current = bytearray()
        
        for byte in data:
            if 32 <= byte <= 126:
                current.append(byte)
            else:
                if len(current) >= 4:
                    strings.append(current.decode('ascii', errors='ignore'))
                current = bytearray()
        
        if len(current) >= 4:
            strings.append(current.decode('ascii', errors='ignore'))
        
        return strings

