#!/usr/bin/env python3
"""
Comment Flag Finder
Extracts flags from code comments (useful for source code submissions)
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class CommentFlagFinder(BaseFlagFinder):
    """Find flags hidden in code comments"""
    
    def __init__(self):
        super().__init__()
        self.priority = 11
        self.supported_extensions = [
            '.py', '.js', '.java', '.c', '.cpp', '.cs', '.go', '.rs',
            '.php', '.rb', '.pl', '.sh', '.yaml', '.yml', '.xml', '.html'
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract comments and search for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Comment patterns for different languages
            comment_patterns = [
                (r'//\s*(.+)$', 'single-line'),  # C-style
                (r'#\s*(.+)$', 'shell-style'),  # Shell/Python
                (r'/\*(.+?)\*/', 'multi-line'),  # C-style multi-line
                (r'<!--(.+?)-->', 'html'),  # HTML
            ]
            
            for pattern, comment_type in comment_patterns:
                for match in re.finditer(pattern, text, re.MULTILINE | re.DOTALL):
                    comment_text = match.group(1)
                    
                    # Search for flags in comments
                    flag_match = re.search(r'flag\{[^}]+\}', comment_text, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.90,  # High confidence - flags in comments are deliberate
                            location=f"{filepath.name}",
                            context=comment_text[:200],
                            comment_type=comment_type,
                            source='code_comment'
                        ))
        
        except Exception as e:
            print(f"Comment extractor error: {e}")
        
        return results

