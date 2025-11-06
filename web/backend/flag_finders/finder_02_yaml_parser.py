#!/usr/bin/env python3
"""
YAML Flag Finder
Parses YAML and searches for flag-like values in structured data
"""

import yaml
from pathlib import Path
from typing import List, Any, Dict
from .base import BaseFlagFinder, FlagResult


class YAMLFlagFinder(BaseFlagFinder):
    """Find flags in YAML files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 2
        self.supported_extensions = ['.yaml', '.yml']
        
        # Keys that commonly contain flags
        self.flag_keys = [
            'flag', 'flags', 'answer', 'secret', 'password',
            'key', 'token', 'hash', 'solution', 'vulnerability'
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Parse YAML and find flag-like values"""
        results = []
        
        try:
            # Parse YAML
            data = yaml.safe_load(content)
            if not data:
                return results
            
            # Recursively search for flags
            self._search_dict(data, [], results, filepath)
            
        except yaml.YAMLError:
            pass  # Not valid YAML, skip
        except Exception as e:
            print(f"YAML parser error: {e}")
        
        return results
    
    def _search_dict(self, obj: Any, path: List[str], results: List[FlagResult], filepath: Path):
        """Recursively search nested structures"""
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_path = path + [str(key)]
                
                # Check if key looks like it contains a flag
                key_lower = key.lower()
                is_flag_key = any(fk in key_lower for fk in self.flag_keys)
                
                if isinstance(value, str):
                    confidence = 0.85 if is_flag_key else 0.70
                    
                    # Check if value looks like a flag
                    if self._looks_like_flag(value):
                        location = '.'.join(new_path)
                        results.append(self.create_result(
                            flag=value,
                            confidence=confidence,
                            location=f"{filepath.name}:{location}",
                            context=f"{key}: {value}",
                            yaml_path=location,
                            is_flag_key=is_flag_key
                        ))
                
                # Recurse into nested structures
                self._search_dict(value, new_path, results, filepath)
        
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                new_path = path + [f'[{i}]']
                self._search_dict(item, new_path, results, filepath)
    
    def _looks_like_flag(self, value: str) -> bool:
        """Check if a string looks like a flag"""
        if not isinstance(value, str) or len(value) < 5:
            return False
        
        # Common flag patterns
        patterns = [
            '{' in value and '}' in value,
            value.startswith('flag'),
            value.startswith('FLAG'),
            value.startswith('CTF'),
            len(value) == 32 and value.isalnum(),  # MD5
            len(value) == 40 and value.isalnum(),  # SHA1
        ]
        
        return any(patterns)

