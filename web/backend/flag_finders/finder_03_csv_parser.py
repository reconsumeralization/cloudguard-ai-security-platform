#!/usr/bin/env python3
"""
CSV Flag Finder
Parses CSV files and searches for flags in columns
"""

import csv
from pathlib import Path
from typing import List
import io
from .base import BaseFlagFinder, FlagResult


class CSVFlagFinder(BaseFlagFinder):
    """Find flags in CSV files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 3
        self.supported_extensions = ['.csv', '.tsv']
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Parse CSV and find flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            reader = csv.DictReader(io.StringIO(text))
            
            for row_num, row in enumerate(reader, 1):
                for column, value in row.items():
                    if not value:
                        continue
                    
                    # Check if looks like flag
                    if self._looks_like_flag(value):
                        confidence = 0.80
                        
                        # Higher confidence if column name suggests flag
                        if column and any(k in column.lower() for k in ['flag', 'answer', 'secret']):
                            confidence = 0.90
                        
                        results.append(self.create_result(
                            flag=value,
                            confidence=confidence,
                            location=f"{filepath.name}:row {row_num}, col '{column}'",
                            context=f"{column}: {value}",
                            row_number=row_num,
                            column_name=column
                        ))
        
        except Exception as e:
            print(f"CSV parser error: {e}")
        
        return results
    
    def _looks_like_flag(self, value: str) -> bool:
        """Check if value looks like a flag"""
        if not isinstance(value, str) or len(value) < 5:
            return False
        
        return any([
            '{' in value and '}' in value,
            value.lower().startswith('flag'),
            value.startswith('CTF'),
            (len(value) in [32, 40, 64] and value.replace('-', '').isalnum())
        ])

