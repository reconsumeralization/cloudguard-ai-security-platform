#!/usr/bin/env python3
"""
JSON Flag Finder
Parses JSON and searches for flag-like values
"""

import json
from pathlib import Path
from typing import List, Any
from .base import BaseFlagFinder, FlagResult


class JSONFlagFinder(BaseFlagFinder):
    """Find flags in JSON files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 7
        self.supported_extensions = ['.json', '.js']
        
        self.flag_keys = ['flag', 'answer', 'secret', 'password', 'token', 'key']
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Parse JSON and find flags"""
        results = []
        
        try:
            data = json.loads(content)
            self._search_json(data, [], results, filepath)
        except json.JSONDecodeError:
            pass
        except Exception as e:
            print(f"JSON parser error: {e}")
        
        return results
    
    def _search_json(self, obj: Any, path: List[str], results: List[FlagResult], filepath: Path):
        """Recursively search JSON"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_path = path + [str(key)]
                is_flag_key = any(fk in key.lower() for fk in self.flag_keys)
                
                if isinstance(value, str) and self._looks_like_flag(value):
                    confidence = 0.85 if is_flag_key else 0.70
                    location = '.'.join(new_path)
                    results.append(self.create_result(
                        flag=value,
                        confidence=confidence,
                        location=f"{filepath.name}:{location}",
                        context=f'"{key}": "{value}"',
                        json_path=location
                    ))
                
                self._search_json(value, new_path, results, filepath)
        
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                self._search_json(item, path + [f'[{i}]'], results, filepath)
    
    def _looks_like_flag(self, value: str) -> bool:
        """Check if looks like flag"""
        return (len(value) >= 5 and 
                ('{' in value or value.lower().startswith('flag') or 
                 len(value) in [32, 40, 64] and value.isalnum()))

