#!/usr/bin/env python3
"""
Packet Payload Flag Finder
Extracts flags from packet capture payloads
"""

import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class PacketPayloadFlagFinder(BaseFlagFinder):
    """Find flags in network packet payloads"""
    
    def __init__(self):
        super().__init__()
        self.priority = 20
        self.supported_extensions = ['.pcap', '.pcapng', '.cap', '.txt', '.log']
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Extract packet payloads and search"""
        results = []
        
        try:
            # Try as text first
            text = content.decode('utf-8', errors='ignore')
            
            # Look for HTTP payloads
            http_pattern = r'(?:GET|POST|PUT|DELETE)\s+([^\s]+)\s+HTTP'
            for match in re.finditer(http_pattern, text):
                uri = match.group(1)
                if '{' in uri:
                    flag_match = re.search(r'flag\{[^}]+\}', uri, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.90,
                            location=f"{filepath.name}",
                            context=f"HTTP request: {uri}",
                            source='http_payload'
                        ))
            
            # Look for flags in any hex dump
            for line in text.split('\n'):
                if re.match(r'^[0-9a-f]{4,}:', line, re.IGNORECASE):
                    # Hex dump line
                    ascii_part = line.split('#')[-1] if '#' in line else ''
                    flag_match = re.search(r'flag\{[^}]+\}', ascii_part, re.IGNORECASE)
                    if flag_match:
                        results.append(self.create_result(
                            flag=flag_match.group(0),
                            confidence=0.85,
                            location=f"{filepath.name}",
                            context=f"Hex dump: {line[:100]}",
                            source='hex_dump'
                        ))
        
        except Exception as e:
            print(f"Packet payload finder error: {e}")
        
        return results

