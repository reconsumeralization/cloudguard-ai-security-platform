# Flag Finders System - Complete Documentation

## 🎯 Overview

The Flag Finders system is a comprehensive, intelligent framework for automatically discovering CTF flags across 39 specialized detection methods. This system combines traditional pattern matching, machine learning, cryptanalysis, steganography, and cloud security analysis.

## 📊 System Architecture

```
flag_finders/
├── base.py                    # Abstract base class for all finders
├── core.py                    # Core execution engine
├── orchestrator.py            # Intelligent orchestration and learning
├── Finders (1-39)            # Specialized detection methods
├── Automation/
│   ├── auto_watcher.py       # Real-time file monitoring
│   ├── auto_submitter.py     # Automated flag submission
│   ├── parallel_processor.py # Batch processing
│   ├── automation_cli.py     # Command-line interface
│   ├── cache_manager.py      # Result caching
│   ├── monitor_dashboard.py  # Real-time monitoring
│   └── webhook_triggers.py   # External integrations
└── test_suite.py             # Comprehensive testing
```

## 🔍 39 Flag Finders

### **Basic Pattern Matching (1-4)**
1. **Regex Standard** - Traditional regex patterns
2. **YAML Parser** - Structured data extraction
3. **CSV Parser** - Tabular data analysis
4. **Network Flows** - Traffic analysis

### **Encoding Detection (5-12)**
5. **Base64 Decoder** - Base64 encoded flags
6. **Hex Decoder** - Hexadecimal encoding
7. **JSON Parser** - JSON data structures
8. **Log Parser** - Log file analysis
9. **URL Extractor** - URL-embedded flags
10. **Hash Detector** - Hash identification
11. **Comment Extractor** - Code comments
12. **Unicode Decoder** - Unicode encoding

### **AI & Advanced Analysis (13-14)**
13. **AI Semantic** - Natural language understanding
14. **Entropy Analyzer** - Randomness detection

### **Cryptography (15-16, 29-30, 34)**
15. **ROT13/Caesar** - Rotation ciphers
16. **XOR Detector** - XOR encryption
29. **Substitution Cipher** - Letter substitution
30. **Morse Code** - Dot/dash patterns
34. **Frequency Analysis** - Classical cryptanalysis

### **Steganography & Media (17-20, 28, 35-36)**
17. **Image Metadata** - EXIF data
18. **Steganography** - LSB extraction
19. **DNS TXT** - DNS records
20. **Packet Payload** - Network packets
28. **QR Code Scanner** - QR code detection
35. **Audio Analyzer** - Audio file analysis
36. **Video Analyzer** - Video frame analysis

### **Google Dorks & OSINT (21)**
21. **Google Dork Patterns** - OSINT-inspired local search

### **Binary & Archives (22-23, 27)**
22. **Binary Search** - Binary file strings
23. **Archive Deep Scan** - Recursive archive scanning
27. **Memory Dump Analyzer** - Memory forensics

### **Web Exploitation (24-25)**
24. **SQL Injection Patterns** - SQL context detection
25. **Obfuscated JavaScript** - JS deobfuscation

### **File Format Analysis (26, 37)**
26. **Polyglot Detector** - Multi-format files
37. **Document Analyzer** - PDF/Office documents

### **Intelligent Systems (31-34, 38)**
31. **Fuzzy Matcher** - Typo-tolerant matching
32. **Chain Decoder** - Multi-step decoding
33. **ML Classifier** - Machine learning patterns
38. **Graph Analyzer** - Cross-file relationships

### **Cloud Security (39)**
39. **Cloud Escape Detector** - Container/cloud vulnerabilities

## 🚀 Quick Start

### Installation

```bash
# Install base requirements
pip install -r requirements_flag_finders.txt

# Install intelligent system (includes ML)
pip install -r requirements_intelligent.txt

# Install automation system (includes all)
pip install -r requirements_automation.txt
```

### Basic Usage

```python
from flag_finders.core import FlagFinderEngine

# Initialize engine
engine = FlagFinderEngine()

# Scan a single file
results = engine.scan_file("challenge.txt")

for result in results:
    print(f"Found: {result.flag} (confidence: {result.confidence:.2f})")
```

### Command-Line Interface

```bash
# Scan a single file
python flag_finder_cli.py scan challenge.txt

# Scan directory
python flag_finder_cli.py scan-dir ./challenges/

# Use intelligent orchestrator
python flag_finder_cli.py intelligent challenge.txt --adaptive

# Start automation
python automation_cli.py watch ./challenges/ --auto-submit
```

## 🎓 Intelligent Orchestration

The orchestrator provides:
- **Adaptive Learning**: Learns which finders work best for each file type
- **Dynamic Prioritization**: Ranks finders by success probability
- **Cross-File Correlation**: Assembles multi-part flags
- **Performance Tracking**: Persistent statistics

```python
from flag_finders.orchestrator import IntelligentOrchestrator

orchestrator = IntelligentOrchestrator()

# Adaptive scanning (selects best finders automatically)
results = orchestrator.adaptive_scan(
    file_path="challenge.pcap",
    max_finders=10,
    min_confidence=0.7
)
```

## 🤖 Automation System

### File Watcher
Monitors directories for new files and auto-scans:

```python
from flag_finders.auto_watcher import FileWatcher

watcher = FileWatcher(
    watch_paths=["./challenges"],
    auto_submit=True,
    min_confidence=0.65
)
watcher.start()
```

### Batch Processing
Parallel scanning with priority queues:

```python
from flag_finders.parallel_processor import ParallelProcessor

processor = ParallelProcessor(workers=8)
processor.add_batch(
    files=["file1.txt", "file2.pcap"],
    priority="high"
)
results = processor.process_all()
```

### Real-Time Monitoring
Terminal dashboard with live statistics:

```bash
python monitor_dashboard.py
```

## 📈 Performance Tuning

### Confidence Thresholds
- **0.9+**: Very high confidence (auto-submit safe)
- **0.7-0.9**: High confidence (review recommended)
- **0.5-0.7**: Medium confidence (likely false positives)
- **<0.5**: Low confidence (ignore)

### Parallel Processing
```python
# Adjust workers based on CPU cores
processor = ParallelProcessor(workers=multiprocessing.cpu_count())

# Use priority queues
processor.add_task(file_path, priority="critical")
```

### Caching
```python
from flag_finders.cache_manager import CacheManager

cache = CacheManager(cache_dir=".cache")
cache.enable_deduplication()  # Avoid rescanning identical files
```

## 🔐 Security Considerations

### Cloud Security Testing
The Cloud Escape Detector (Finder 39) performs active testing:

```python
from cloud_security.container_escape_tester import ContainerEscapeTester

tester = ContainerEscapeTester()
vulnerabilities = tester.run_all_checks(active_mode=False)  # Passive only
```

⚠️ **Warning**: Only use `active_mode=True` in authorized CTF environments!

### OSINT Ethics
Google Dork patterns (Finder 21) work on local files only. For live OSINT:

```python
from osint_tools.google_dorks import DorkScanner

scanner = DorkScanner()
# Always respect robots.txt, rate limits, and legal boundaries
```

## 🧪 Testing

```bash
# Run all tests
pytest test_suite.py -v

# Test specific finder
pytest test_suite.py::TestFuzzyMatcher -v

# Performance benchmarks
pytest test_suite.py::test_performance_benchmarks
```

## 📚 API Reference

### BaseFlagFinder
All finders inherit from this:

```python
class BaseFlagFinder:
    def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
        """Scan file for flags"""
        pass
    
    @property
    def name(self) -> str:
        """Finder name"""
        pass
    
    @property
    def supported_extensions(self) -> List[str]:
        """Supported file types"""
        pass
```

### FlagResult
Detection result object:

```python
@dataclass
class FlagResult:
    flag: str                    # The flag found
    confidence: float            # 0.0-1.0
    finder_name: str            # Which finder found it
    location: str               # Where in file
    context: str                # Surrounding content
    metadata: Dict[str, Any]    # Additional info
```

## 🔧 Creating Custom Finders

```python
from flag_finders.base import BaseFlagFinder, FlagResult

class CustomFinder(BaseFlagFinder):
    @property
    def name(self) -> str:
        return "Custom Pattern Finder"
    
    @property
    def supported_extensions(self) -> List[str]:
        return [".txt", ".log"]
    
    def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
        results = []
        text = content.decode('utf-8', errors='ignore')
        
        # Your custom logic here
        if "FLAG{" in text:
            results.append(FlagResult(
                flag="FLAG{example}",
                confidence=0.85,
                finder_name=self.name,
                location="line 42",
                context="...",
                metadata={}
            ))
        
        return results
```

Register it:

```python
from flag_finders.core import FlagFinderEngine

engine = FlagFinderEngine()
engine.register_finder(CustomFinder())
```

## 📊 Statistics & Analytics

```python
from flag_finders.orchestrator import IntelligentOrchestrator

orchestrator = IntelligentOrchestrator()
stats = orchestrator.get_performance_stats()

print(f"Total scans: {stats['total_scans']}")
print(f"Success rate: {stats['success_rate']:.2%}")
print(f"Top finders: {stats['top_performers']}")
```

## 🌐 Webhook Integration

```python
from flag_finders.webhook_triggers import WebhookManager

webhook = WebhookManager()
webhook.add_endpoint("https://your-server.com/flags")

# Triggers on flag discovery
webhook.trigger_on_flag_found(flag_result)
```

## 🐛 Troubleshooting

### Common Issues

**"No flags found"**
- Lower confidence threshold
- Try intelligent orchestrator
- Enable more finders

**"Too many false positives"**
- Increase confidence threshold
- Use specific finders only
- Enable ML classifier

**"Slow scanning"**
- Enable caching
- Use parallel processing
- Disable heavy finders (audio/video)

## 📄 License

Open source under MIT License. See repository for details.

## 🤝 Contributing

1. Create custom finder
2. Add tests in `test_suite.py`
3. Update documentation
4. Submit pull request

## 📞 Support

- Documentation: See `QUICKSTART.md`
- Examples: See `examples/` directory
- Issues: Open GitHub issue
- Community: Join Discord server

---

**Built with ❤️ for the CTF community**
