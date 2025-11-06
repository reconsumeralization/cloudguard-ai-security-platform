#!/usr/bin/env python3
"""
Graph/Relationship Analyzer - Finds flags through relationship analysis
Maps connections between files, data points, and patterns
"""

from typing import List, Dict, Set, Tuple
from pathlib import Path
import re
from collections import defaultdict
import hashlib

from .base import BaseFlagFinder, FlagResult


class GraphAnalyzer(BaseFlagFinder):
    """
    Analyzes relationships and connections to find hidden flags
    Useful for challenges with distributed or linked data
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 38
        
        # Relationship graph
        self.nodes: Dict[str, Set[str]] = defaultdict(set)  # node -> connected nodes
        self.node_data: Dict[str, str] = {}  # node -> data
        self.edge_labels: Dict[Tuple[str, str], str] = {}  # (node1, node2) -> label
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Decode content
        try:
            text = content.decode('utf-8', errors='ignore')
        except:
            return results
        
        # Extract relationships
        self._extract_relationships(text, str(filepath))
        
        # Look for flag patterns
        flag_pattern = re.compile(
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|CTF\{[^}]{6,}\}',
            re.IGNORECASE
        )
        
        direct_matches = flag_pattern.finditer(text)
        for match in direct_matches:
            results.append(FlagResult(
                flag=match.group(0),
                confidence=0.83,
                finder=self.__class__.__name__,
                location=str(filepath),
                context="Direct match in file"
            ))
        
        # Look for partial flags that need assembly
        partial_pattern = re.compile(
            r'part[_\-]?(\d+)[_:\s]*([A-Za-z0-9_\-]{4,})',
            re.IGNORECASE
        )
        
        parts = {}
        for match in partial_pattern.finditer(text):
            part_num = int(match.group(1))
            part_data = match.group(2)
            parts[part_num] = part_data
        
        if len(parts) > 1:
            # Try to assemble parts
            assembled = ''.join(parts[k] for k in sorted(parts.keys()))
            
            # Check if assembled looks like a flag
            if self._is_valid_flag(assembled):
                results.append(FlagResult(
                    flag=assembled,
                    confidence=0.78,
                    finder=self.__class__.__name__,
                    location=str(filepath),
                    context=f"Assembled from {len(parts)} parts"
                ))
        
        # Look for references to other files
        ref_pattern = re.compile(
            r'see[:\s]+([a-zA-Z0-9_\-\.]+)|'
            r'next[:\s]+([a-zA-Z0-9_\-\.]+)|'
            r'goto[:\s]+([a-zA-Z0-9_\-\.]+)|'
            r'file[:\s]+([a-zA-Z0-9_\-\.]+)',
            re.IGNORECASE
        )
        
        for match in ref_pattern.finditer(text):
            ref = next((g for g in match.groups() if g), None)
            if ref:
                self.nodes[str(filepath)].add(ref)
                self.edge_labels[(str(filepath), ref)] = "references"
        
        # Look for key-value relationships that might form a flag
        kv_pattern = re.compile(
            r'([a-zA-Z_][a-zA-Z0-9_]*)\s*[=:]\s*([A-Za-z0-9_\-]{4,})'
        )
        
        kv_pairs = {}
        for match in kv_pattern.finditer(text):
            key, value = match.group(1), match.group(2)
            kv_pairs[key.lower()] = value
        
        # Look for ordered keys (key1, key2, key3...)
        ordered_values = []
        i = 1
        while f'key{i}' in kv_pairs or f'part{i}' in kv_pairs:
            value = kv_pairs.get(f'key{i}') or kv_pairs.get(f'part{i}')
            if value:
                ordered_values.append(value)
            i += 1
        
        if len(ordered_values) >= 2:
            assembled = ''.join(ordered_values)
            if self._is_valid_flag(f"flag{{{assembled}}}"):
                results.append(FlagResult(
                    flag=f"flag{{{assembled}}}",
                    confidence=0.82,
                    finder=self.__class__.__name__,
                    location=str(filepath),
                    context=f"Assembled from {len(ordered_values)} key-value pairs"
                ))
        
        # Look for coordinates or indices pointing to other data
        coord_pattern = re.compile(
            r'(?:row|line|offset|position)[:\s]*(\d+)',
            re.IGNORECASE
        )
        
        coords = [int(m.group(1)) for m in coord_pattern.finditer(text)]
        
        if coords:
            # Try to extract characters at those positions
            extracted = []
            lines = text.split('\n')
            
            for coord in coords:
                if 0 <= coord < len(lines):
                    line = lines[coord]
                    if line:
                        extracted.append(line[0] if line else '')
            
            if extracted:
                potential_flag = ''.join(extracted)
                if self._is_valid_flag(potential_flag):
                    results.append(FlagResult(
                        flag=potential_flag,
                        confidence=0.76,
                        finder=self.__class__.__name__,
                        location=str(filepath),
                        context=f"Extracted using {len(coords)} coordinates"
                    ))
        
        # Look for XOR keys or cipher hints
        xor_pattern = re.compile(
            r'xor[_\s]+key[:\s]*([A-Za-z0-9]+)',
            re.IGNORECASE
        )
        
        xor_match = xor_pattern.search(text)
        if xor_match:
            key = xor_match.group(1)
            
            # Try to find XOR'd data
            hex_pattern = re.compile(r'([0-9a-fA-F]{2,})')
            hex_matches = hex_pattern.findall(text)
            
            for hex_data in hex_matches:
                if len(hex_data) >= 20:
                    try:
                        data = bytes.fromhex(hex_data)
                        key_bytes = key.encode()
                        
                        # XOR decode
                        decoded = bytes(
                            b ^ key_bytes[i % len(key_bytes)]
                            for i, b in enumerate(data)
                        )
                        
                        decoded_text = decoded.decode('utf-8', errors='ignore')
                        
                        for match in flag_pattern.finditer(decoded_text):
                            results.append(FlagResult(
                                flag=match.group(0),
                                confidence=0.88,
                                finder=self.__class__.__name__,
                                location=str(filepath),
                                context=f"XOR decoded with key: {key}"
                            ))
                    except:
                        continue
        
        return results
    
    def _extract_relationships(self, text: str, source: str):
        """Extract relationships from text"""
        # Look for ID references
        id_pattern = re.compile(r'id[:\s]*([A-Za-z0-9_\-]+)', re.IGNORECASE)
        ref_pattern = re.compile(r'ref[:\s]*([A-Za-z0-9_\-]+)', re.IGNORECASE)
        
        ids = [m.group(1) for m in id_pattern.finditer(text)]
        refs = [m.group(1) for m in ref_pattern.finditer(text)]
        
        for ref in refs:
            self.nodes[source].add(ref)
        
        self.node_data[source] = text[:500]  # Store snippet
    
    def _is_valid_flag(self, text: str) -> bool:
        """Check if text looks like a valid flag"""
        flag_pattern = re.compile(
            r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{8,}\}|'
            r'CTF\{[^}]{8,}\}|'
            r'[A-Z0-9]{32,64}',  # Hash-like
            re.IGNORECASE
        )
        return bool(flag_pattern.search(text))
    
    def get_graph_stats(self) -> Dict:
        """Get statistics about the relationship graph"""
        return {
            'num_nodes': len(self.nodes),
            'num_edges': sum(len(v) for v in self.nodes.values()),
            'connected_components': self._count_components(),
        }
    
    def _count_components(self) -> int:
        """Count connected components in graph"""
        visited = set()
        components = 0
        
        def dfs(node):
            if node in visited:
                return
            visited.add(node)
            for neighbor in self.nodes.get(node, []):
                dfs(neighbor)
        
        for node in self.nodes:
            if node not in visited:
                dfs(node)
                components += 1
        
        return components


if __name__ == '__main__':
    import asyncio
    
    async def test():
        analyzer = GraphAnalyzer()
        
        # Test multi-part flag
        test_content = b"""
        Part 1: flag{first
        Part 2: _second
        Part 3: _third}
        
        key1=hello
        key2=world
        
        XOR key: ABC
        Data: 666c6167
        """
        
        results = await analyzer.find_flags(Path("test.txt"), test_content)
        
        print("Graph Analysis Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    {r.context}")
        
        print(f"\nGraph stats: {analyzer.get_graph_stats()}")
    
    asyncio.run(test())

