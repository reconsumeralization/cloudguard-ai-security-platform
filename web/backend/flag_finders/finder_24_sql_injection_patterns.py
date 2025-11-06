#!/usr/bin/env python3
"""
SQL Injection Pattern Finder
Looks for flags in SQL injection contexts and database dumps
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class SQLInjectionPatternFinder(BaseFlagFinder):
    """Find flags in SQL contexts"""
    
    def __init__(self):
        super().__init__()
        self.priority = 24
        
        # SQL-specific patterns
        self.sql_patterns = [
            # Flags in SQL SELECT results
            (r"SELECT\s+.{0,100}['\"](flag\{[^}]+\})['\"]", 0.89, 'sql_select'),
            
            # Flags in INSERT statements
            (r"INSERT\s+INTO\s+.{0,100}VALUES\s*\(.{0,50}['\"](flag\{[^}]+\})['\"]", 0.90, 'sql_insert'),
            
            # Flags in UPDATE statements
            (r"UPDATE\s+.{0,100}SET\s+.{0,50}=\s*['\"](flag\{[^}]+\})['\"]", 0.88, 'sql_update'),
            
            # Flags in WHERE clauses
            (r"WHERE\s+.{0,50}=\s*['\"](flag\{[^}]+\})['\"]", 0.87, 'sql_where'),
            
            # Flags in database dumps
            (r"--\s+.*flag\{[^}]+\}", 0.85, 'sql_comment'),
            
            # Flags in SQL error messages
            (r"SQL\s+(?:error|syntax).{0,50}flag\{[^}]+\}", 0.86, 'sql_error'),
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags in SQL contexts"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Check if it looks like SQL
            if not self._is_sql_content(text):
                return results
            
            # Try SQL-specific patterns
            for pattern, confidence, context_type in self.sql_patterns:
                for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                    # Try to extract just the flag
                    flag_match = re.search(r'flag\{[^}]+\}', match.group(0), re.IGNORECASE)
                    if flag_match:
                        flag = flag_match.group(0)
                        
                        results.append(self.create_result(
                            flag=flag,
                            confidence=confidence,
                            location=f"{filepath.name}",
                            context=match.group(0),
                            pattern_type=context_type,
                            source='sql_injection_pattern'
                        ))
            
            # Also do basic flag search
            for match in re.finditer(self.flag_pattern, text, re.IGNORECASE):
                flag = match.group(0)
                
                # Check if in SQL context
                start = max(0, match.start() - 100)
                end = min(len(text), match.end() + 100)
                context = text[start:end]
                
                if self._is_sql_context(context):
                    results.append(self.create_result(
                        flag=flag,
                        confidence=0.84,
                        location=f"{filepath.name}",
                        context=context,
                        source='sql_context'
                    ))
        
        except Exception as e:
            print(f"SQL injection pattern finder error: {e}")
        
        return results
    
    def _is_sql_content(self, text: str) -> bool:
        """Check if content looks like SQL"""
        sql_keywords = [
            'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP',
            'ALTER', 'FROM', 'WHERE', 'JOIN', 'TABLE', 'DATABASE'
        ]
        
        upper_text = text.upper()
        return sum(keyword in upper_text for keyword in sql_keywords) >= 2
    
    def _is_sql_context(self, text: str) -> bool:
        """Check if text is in SQL context"""
        sql_indicators = [
            r'\bSELECT\b', r'\bINSERT\b', r'\bUPDATE\b', r'\bDELETE\b',
            r'\bFROM\b', r'\bWHERE\b', r'\bVALUES\b', r'\bSET\b'
        ]
        
        return any(re.search(indicator, text, re.IGNORECASE) for indicator in sql_indicators)

