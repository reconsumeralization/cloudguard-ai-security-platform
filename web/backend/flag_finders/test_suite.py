#!/usr/bin/env python3
"""
Comprehensive Testing Suite for Flag Finders
Tests all finders with various challenge types
"""

import asyncio
from pathlib import Path
import tempfile
import base64
import json
from typing import List, Dict
import time

from .core import FlagFinderCore
from .orchestrator import IntelligentOrchestrator


class FlagFinderTestSuite:
    """Comprehensive testing for all flag finders"""
    
    def __init__(self):
        self.core = FlagFinderCore()
        self.orchestrator = IntelligentOrchestrator()
        self.results: List[Dict] = []
    
    async def run_all_tests(self) -> Dict:
        """Run complete test suite"""
        print("="*60)
        print("FLAG FINDER TEST SUITE")
        print("="*60)
        
        start_time = time.time()
        
        test_methods = [
            ("Basic Patterns", self.test_basic_patterns),
            ("Encoding Tests", self.test_encodings),
            ("Crypto Tests", self.test_crypto),
            ("File Formats", self.test_file_formats),
            ("Advanced Techniques", self.test_advanced),
            ("Edge Cases", self.test_edge_cases),
            ("Performance", self.test_performance),
        ]
        
        for test_name, test_method in test_methods:
            print(f"\n{'='*60}")
            print(f"Running: {test_name}")
            print(f"{'='*60}")
            
            try:
                await test_method()
            except Exception as e:
                print(f"❌ Test suite '{test_name}' failed: {e}")
        
        elapsed = time.time() - start_time
        
        # Generate report
        report = self._generate_report(elapsed)
        return report
    
    async def test_basic_patterns(self):
        """Test basic flag pattern detection"""
        test_cases = [
            (b"The flag is flag{test123}", "flag{test123}", "Standard flag format"),
            (b"CTF{another_format}", "CTF{another_format}", "CTF format"),
            (b"Multiple: flag{first} and flag{second}", "flag{first}", "Multiple flags"),
            (b"UPPERCASE: FLAG{CAPS}", "FLAG{CAPS}", "Uppercase flag"),
            (b"With special: flag{test_!@#$%}", "flag{test_!@#$%}", "Special chars"),
        ]
        
        for content, expected_flag, description in test_cases:
            result = await self._test_case("Basic Pattern", description, content, expected_flag)
            self.results.append(result)
    
    async def test_encodings(self):
        """Test various encoding schemes"""
        original_flag = "flag{encoded_test}"
        
        # Base64
        b64_encoded = base64.b64encode(original_flag.encode()).decode()
        result = await self._test_case("Base64", "Single encoding", b64_encoded.encode(), original_flag)
        self.results.append(result)
        
        # Double Base64
        double_b64 = base64.b64encode(base64.b64encode(original_flag.encode())).decode()
        result = await self._test_case("Base64", "Double encoding", double_b64.encode(), original_flag)
        self.results.append(result)
        
        # Hex
        hex_encoded = original_flag.encode().hex()
        result = await self._test_case("Hex", "Hex encoding", hex_encoded.encode(), original_flag)
        self.results.append(result)
        
        # URL encoding
        url_encoded = "flag%7Burl_encoded%7D"
        result = await self._test_case("URL", "URL encoding", url_encoded.encode(), "flag{url_encoded}")
        self.results.append(result)
    
    async def test_crypto(self):
        """Test cryptographic challenges"""
        # ROT13
        rot13_flag = "synt{ebg13_grfg}"
        result = await self._test_case("ROT13", "Caesar cipher", rot13_flag.encode(), "flag{rot13_test}")
        self.results.append(result)
        
        # XOR (simple)
        plain = b"flag{xor_test}"
        key = b"KEY"
        xored = bytes(plain[i] ^ key[i % len(key)] for i in range(len(plain)))
        result = await self._test_case("XOR", "XOR cipher", xored, "flag{xor_test}")
        self.results.append(result)
    
    async def test_file_formats(self):
        """Test various file formats"""
        # JSON
        json_data = json.dumps({"secret": "flag{json_hidden}"})
        result = await self._test_case("JSON", "JSON parsing", json_data.encode(), "flag{json_hidden}")
        self.results.append(result)
        
        # YAML
        yaml_data = "config:\n  secret: flag{yaml_config}\n  other: value"
        result = await self._test_case("YAML", "YAML parsing", yaml_data.encode(), "flag{yaml_config}")
        self.results.append(result)
        
        # CSV
        csv_data = "id,name,secret\n1,test,flag{csv_data}\n"
        result = await self._test_case("CSV", "CSV parsing", csv_data.encode(), "flag{csv_data}")
        self.results.append(result)
    
    async def test_advanced(self):
        """Test advanced techniques"""
        # Fuzzy matching
        fuzzy_flag = b"fl4g{l337_sp34k}"
        result = await self._test_case("Fuzzy", "Leet speak", fuzzy_flag, None)
        self.results.append(result)
        
        # Multi-part
        multipart = b"part1: flag{first\npart2: _second\npart3: _third}"
        result = await self._test_case("Multi-part", "Assembled flag", multipart, None)
        self.results.append(result)
    
    async def test_edge_cases(self):
        """Test edge cases and error handling"""
        test_cases = [
            (b"", "Empty file"),
            (b"\x00\x01\x02\x03", "Binary data"),
            (b"flag{}" , "Empty flag"),
            (b"flag{a}", "Very short flag"),
            (b"f" * 100000, "Large file"),
            (b"flag{nested{braces}}", "Nested braces"),
        ]
        
        for content, description in test_cases:
            try:
                with tempfile.NamedTemporaryFile(delete=False) as tmp:
                    tmp.write(content)
                    tmp_path = Path(tmp.name)
                
                results = await self.core.scan_file(tmp_path, min_confidence=0.5)
                
                self.results.append({
                    'category': 'Edge Case',
                    'description': description,
                    'status': 'pass',
                    'found_flags': len(results),
                })
                print(f"  ✓ {description}: Found {len(results)} flags")
                
                tmp_path.unlink()
            except Exception as e:
                print(f"  ✗ {description}: {e}")
                self.results.append({
                    'category': 'Edge Case',
                    'description': description,
                    'status': 'fail',
                    'error': str(e),
                })
    
    async def test_performance(self):
        """Test performance with various file sizes"""
        sizes = [1000, 10000, 100000, 1000000]
        
        for size in sizes:
            content = b"random data " * (size // 12)
            content += b" flag{performance_test} "
            content += b"more random data " * (size // 17)
            
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp.write(content[:size])
                tmp_path = Path(tmp.name)
            
            start = time.time()
            results = await self.core.scan_file(tmp_path, min_confidence=0.5)
            elapsed = time.time() - start
            
            self.results.append({
                'category': 'Performance',
                'description': f'{size} bytes',
                'status': 'pass' if elapsed < 10 else 'slow',
                'time': elapsed,
                'found_flags': len(results),
            })
            
            print(f"  • {size} bytes: {elapsed:.3f}s ({len(results)} flags)")
            
            tmp_path.unlink()
    
    async def _test_case(self, category: str, description: str, content: bytes, expected_flag: str = None) -> Dict:
        """Run a single test case"""
        try:
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp.write(content)
                tmp_path = Path(tmp.name)
            
            results = await self.core.scan_file(tmp_path, min_confidence=0.5)
            
            # Check if expected flag was found
            if expected_flag:
                found = any(expected_flag.lower() in r.flag.lower() for r in results)
                status = 'pass' if found else 'fail'
            else:
                status = 'pass' if results else 'partial'
            
            result = {
                'category': category,
                'description': description,
                'status': status,
                'found_flags': len(results),
                'flags': [r.flag for r in results[:3]],  # First 3 flags
            }
            
            if status == 'pass':
                print(f"  ✓ {description}")
            elif status == 'fail':
                print(f"  ✗ {description} - Expected flag not found")
            else:
                print(f"  ⚠ {description} - Found {len(results)} flags")
            
            tmp_path.unlink()
            return result
            
        except Exception as e:
            print(f"  ✗ {description}: {e}")
            return {
                'category': category,
                'description': description,
                'status': 'error',
                'error': str(e),
            }
    
    def _generate_report(self, elapsed_time: float) -> Dict:
        """Generate test report"""
        total_tests = len(self.results)
        passed = sum(1 for r in self.results if r['status'] == 'pass')
        failed = sum(1 for r in self.results if r['status'] == 'fail')
        errors = sum(1 for r in self.results if r['status'] == 'error')
        
        report = {
            'total_tests': total_tests,
            'passed': passed,
            'failed': failed,
            'errors': errors,
            'success_rate': f"{(passed / total_tests * 100):.1f}%" if total_tests > 0 else "0%",
            'total_time': f"{elapsed_time:.2f}s",
            'tests': self.results,
        }
        
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests:   {total_tests}")
        print(f"Passed:        {passed} ✓")
        print(f"Failed:        {failed} ✗")
        print(f"Errors:        {errors} ⚠")
        print(f"Success Rate:  {report['success_rate']}")
        print(f"Total Time:    {report['total_time']}")
        print("="*60)
        
        return report
    
    def save_report(self, filepath: Path):
        """Save test report to JSON"""
        report = {
            'timestamp': time.time(),
            'results': self.results,
        }
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n✓ Report saved to: {filepath}")


async def main():
    """Run test suite"""
    suite = FlagFinderTestSuite()
    report = await suite.run_all_tests()
    
    # Save report
    report_path = Path("flag_finder_test_report.json")
    suite.save_report(report_path)
    
    # Test orchestrator
    print("\n" + "="*60)
    print("TESTING INTELLIGENT ORCHESTRATOR")
    print("="*60)
    
    test_content = b"flag{orchestrator_test} with some encoded: " + base64.b64encode(b"flag{encoded}").decode().encode()
    
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(test_content)
        tmp_path = Path(tmp.name)
    
    results = await suite.orchestrator.adaptive_scan(tmp_path, test_content)
    print(f"\nFound {len(results)} flags using adaptive orchestration")
    
    for r in results:
        print(f"  • {r.flag} (confidence: {r.confidence:.2f}, finder: {r.finder})")
    
    # Performance report
    print("\n" + "="*60)
    print("FINDER PERFORMANCE RANKINGS")
    print("="*60)
    
    perf_report = suite.orchestrator.get_performance_report()
    for i, finder in enumerate(perf_report['finders'][:10], 1):
        print(f"{i}. {finder['name']}")
        print(f"   Success Rate: {finder['success_rate']} | Priority: {finder['priority_score']}")
    
    tmp_path.unlink()


if __name__ == '__main__':
    asyncio.run(main())

