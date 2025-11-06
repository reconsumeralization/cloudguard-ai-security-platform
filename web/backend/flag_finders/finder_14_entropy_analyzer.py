#!/usr/bin/env python3
"""
Entropy-Based Flag Finder
Detects high-entropy strings that might be flags (encrypted/encoded)
"""

import math
import re
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class EntropyFlagFinder(BaseFlagFinder):
    """Find flags by analyzing string entropy"""
    
    def __init__(self):
        super().__init__()
        self.priority = 14
        self.min_entropy = 3.5  # Shannon entropy threshold
        self.min_length = 20
    
    def calculate_entropy(self, data: str) -> float:
        """Calculate Shannon entropy of a string"""
        if not data:
            return 0.0
        
        entropy = 0.0
        for x in range(256):
            p_x = float(data.count(chr(x))) / len(data)
            if p_x > 0:
                entropy += - p_x * math.log2(p_x)
        
        return entropy
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find high-entropy strings"""
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Extract word-like tokens
            tokens = re.findall(r'[a-zA-Z0-9+/=_\-]{20,}', text)
            
            for token in tokens:
                entropy = self.calculate_entropy(token)
                
                if entropy >= self.min_entropy:
                    # High entropy - might be encrypted/encoded
                    confidence = min(0.80, 0.40 + (entropy / 8.0) * 0.40)
                    
                    # Boost if looks like base64 or hex
                    if re.match(r'^[A-Za-z0-9+/]+=*$', token):
                        confidence += 0.10
                    elif re.match(r'^[a-f0-9]+$', token, re.IGNORECASE):
                        confidence += 0.08
                    
                    results.append(self.create_result(
                        flag=token,
                        confidence=min(0.90, confidence),
                        location=f"{filepath.name}",
                        context=f"High entropy string: {token[:50]}...",
                        entropy=round(entropy, 2),
                        source='entropy_analysis'
                    ))
        
        except Exception as e:
            print(f"Entropy analyzer error: {e}")
        
        return results

