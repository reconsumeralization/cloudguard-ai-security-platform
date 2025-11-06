#!/usr/bin/env python3
"""
Google Dork Pattern Flag Finder
Uses Google Dork patterns to find flags in local files
(Pattern matching only - no actual Google queries)
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class GoogleDorkPatternFinder(BaseFlagFinder):
    """Find flags using Google Dork-style patterns"""
    
    def __init__(self):
        super().__init__()
        self.priority = 21
        
        # Google Dork-inspired patterns
        self.patterns = [
            # Files containing "password" or "secret" near flags
            (r'(?:password|secret|key|token|credential).{0,50}flag\{[^}]+\}', 0.90, 'password_proximity'),
            (r'flag\{[^}]+\}.{0,50}(?:password|secret|key|token)', 0.88, 'password_proximity'),
            
            # Flags in configuration-style formats
            (r'(?:api_key|secret_key|access_token)\s*[=:]\s*flag\{[^}]+\}', 0.92, 'config_format'),
            
            # Flags in SQL-like contexts
            (r"(?:SELECT|INSERT|UPDATE).{0,100}flag\{[^}]+\}", 0.85, 'sql_context'),
            
            # Flags in error messages
            (r'(?:error|exception|failed|denied).{0,50}flag\{[^}]+\}', 0.82, 'error_context'),
            
            # Flags in log entries
            (r'\[\d{4}-\d{2}-\d{2}[^\]]+\].{0,50}flag\{[^}]+\}', 0.83, 'log_entry'),
            
            # Flags in environment variable style
            (r'(?:export\s+)?[A-Z_]+\s*=\s*flag\{[^}]+\}', 0.87, 'env_var'),
            
            # Flags in JSON-like structures with sensitive keys
            (r'"(?:password|secret|api_key|token)"\s*:\s*"flag\{[^}]+\}"', 0.91, 'json_secret'),
            
            # Flags in commented code
            (r'(?://|#|/\*).{0,30}flag\{[^}]+\}', 0.86, 'comment'),
            
            # Flags in file paths or URLs
            (r'(?:https?://|file://|/[a-z/]+/).{0,50}flag\{[^}]+\}', 0.84, 'path_context'),
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags using dork-inspired patterns"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            for pattern, confidence, context_type in self.patterns:
                for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                    # Extract just the flag part
                    flag_match = re.search(r'flag\{[^}]+\}', match.group(0), re.IGNORECASE)
                    if flag_match:
                        flag = flag_match.group(0)
                        
                        # Get surrounding context
                        start = max(0, match.start() - 50)
                        end = min(len(text), match.end() + 50)
                        context = text[start:end]
                        
                        results.append(self.create_result(
                            flag=flag,
                            confidence=confidence,
                            location=f"{filepath.name}",
                            context=context,
                            pattern_type=context_type,
                            source='google_dork_pattern'
                        ))
        
        except Exception as e:
            print(f"Google dork pattern finder error: {e}")
        
        return results

