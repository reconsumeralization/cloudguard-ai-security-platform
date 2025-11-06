#!/usr/bin/env python3
"""
Log File Flag Finder
Analyzes log files for suspicious activity and embedded flags
"""

import re
from pathlib import Path
from typing import List
from datetime import datetime
from .base import BaseFlagFinder, FlagResult


class LogFileFlagFinder(BaseFlagFinder):
    """Find flags in log files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 8
        self.supported_extensions = ['.log', '.txt']
        
        # Suspicious log patterns
        self.suspicious_patterns = [
            (r'(?:error|fail|exception|alert|warning|critical)', 0.60),
            (r'(?:unauthorized|forbidden|denied|blocked)', 0.65),
            (r'(?:exploit|attack|intrusion|breach|compromise)', 0.70),
            (r'(?:malware|virus|trojan|backdoor|rootkit)', 0.75),
            (r'(?:injection|overflow|escalation)', 0.70)
        ]
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Parse logs and find flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            lines = text.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                # Check for direct flag mentions
                flag_match = re.search(r'flag\{[^}]+\}', line, re.IGNORECASE)
                if flag_match:
                    # Calculate confidence based on context
                    confidence = 0.80
                    for pattern, boost in self.suspicious_patterns:
                        if re.search(pattern, line, re.IGNORECASE):
                            confidence = min(0.95, confidence + boost * 0.2)
                            break
                    
                    results.append(self.create_result(
                        flag=flag_match.group(0),
                        confidence=confidence,
                        location=f"{filepath.name}:line {line_num}",
                        context=line[:200],
                        line_number=line_num,
                        source='log_file'
                    ))
                
                # Check for suspicious activity with hex/base64
                for pattern, base_conf in self.suspicious_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        # Look for hex strings near suspicious keywords
                        hex_match = re.search(r'[0-9a-f]{20,}', line, re.IGNORECASE)
                        if hex_match:
                            results.append(self.create_result(
                                flag=hex_match.group(0),
                                confidence=base_conf,
                                location=f"{filepath.name}:line {line_num}",
                                context=line[:200],
                                line_number=line_num,
                                type='suspicious_hex'
                            ))
        
        except Exception as e:
            print(f"Log parser error: {e}")
        
        return results

