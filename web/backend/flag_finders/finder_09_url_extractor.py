#!/usr/bin/env python3
"""
URL Flag Finder
Extracts flags from URLs and query parameters
"""

import re
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class URLFlagFinder(BaseFlagFinder):
    """Find flags in URLs and query parameters"""
    
    def __init__(self):
        super().__init__()
        self.priority = 9
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract URLs and search for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Find URLs
            url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
            
            for url_match in re.finditer(url_pattern, text):
                url = url_match.group(0)
                
                try:
                    parsed = urlparse(url)
                    
                    # Check path for flags
                    if '{' in parsed.path and '}' in parsed.path:
                        flag_match = re.search(r'flag\{[^}]+\}', parsed.path, re.IGNORECASE)
                        if flag_match:
                            results.append(self.create_result(
                                flag=flag_match.group(0),
                                confidence=0.85,
                                location=f"{filepath.name}",
                                context=f"URL path: {url}",
                                url=url,
                                source='url_path'
                            ))
                    
                    # Check query parameters
                    if parsed.query:
                        params = parse_qs(parsed.query)
                        for key, values in params.items():
                            for value in values:
                                if self._looks_like_flag(value):
                                    confidence = 0.90 if 'flag' in key.lower() else 0.75
                                    results.append(self.create_result(
                                        flag=value,
                                        confidence=confidence,
                                        location=f"{filepath.name}",
                                        context=f"URL param {key}={value}",
                                        url=url,
                                        parameter=key,
                                        source='url_query'
                                    ))
                
                except Exception:
                    continue
        
        except Exception as e:
            print(f"URL extractor error: {e}")
        
        return results
    
    def _looks_like_flag(self, value: str) -> bool:
        """Check if value looks like a flag"""
        return (len(value) >= 5 and
                ('{' in value or value.lower().startswith('flag') or
                 (len(value) in [32, 40, 64] and value.replace('-', '').isalnum())))

