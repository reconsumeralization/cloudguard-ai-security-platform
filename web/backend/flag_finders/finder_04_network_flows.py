#!/usr/bin/env python3
"""
Network Flow Flag Finder
Analyzes network flow data for suspicious patterns and embedded flags
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class NetworkFlowFlagFinder(BaseFlagFinder):
    """Find flags in network flow data"""
    
    def __init__(self):
        super().__init__()
        self.priority = 4
        self.supported_extensions = ['.csv', '.txt', '.log']
        
        # Suspicious ports, protocols, IPs
        self.suspicious_ports = [4444, 31337, 6666, 1337, 8080, 8888]
        self.suspicious_protocols = ['HTTP', 'FTP', 'TELNET', 'DNS']
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Analyze network flows for flags"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            lines = text.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                # Check for flags in network data
                if re.search(r'(src|dst|source|destination|ip|address)', line, re.IGNORECASE):
                    # Look for flag patterns in the line
                    flag_match = re.search(r'flag\{[^}]+\}', line, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.85,
                            location=f"{filepath.name}:line {line_num}",
                            context=line[:200],
                            line_number=line_num,
                            flow_type='network'
                        ))
                
                # Check for suspicious connections
                for port in self.suspicious_ports:
                    if str(port) in line:
                        # Extract any hex/base64 looking strings
                        hex_match = re.search(r'[0-9a-f]{20,}', line, re.IGNORECASE)
                        if hex_match:
                            results.append(self.create_result(
                                flag=hex_match.group(0),
                                confidence=0.60,
                                location=f"{filepath.name}:line {line_num}",
                                context=line[:200],
                                suspicious_port=port,
                                line_number=line_num
                            ))
        
        except Exception as e:
            print(f"Network flow parser error: {e}")
        
        return results

