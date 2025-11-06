# 🚀 Ultimate Quickstart: 30 Flag Finders + Google Dorks

Get up and running in **5 minutes** with the complete flag finding and OSINT system!

---

## ⚡ 1. Install Dependencies (2 minutes)

```bash
cd security/ot-defrec-ctf/web/backend

# Install core dependencies
pip install aiofiles

# Install AI capabilities (optional)
pip install openai anthropic

# Install image/QR code support (optional)
pip install Pillow pyzbar opencv-python

# Install network analysis (optional)
pip install scapy dnspython

# OR install everything at once:
pip install -r requirements_flag_finders.txt
```

---

## 🔍 2. Run Flag Finders (1 minute)

### Test with Sample Flag

```bash
# Create test file
echo 'flag{quickstart_test}' > test.txt

# Run all 30 finders
python flag_finder_cli.py test.txt
```

**Expected Output:**
```
🔍 Flag Finder System - 30 Active Agents

Analyzing: test.txt

✓ RegexStandardFinder      [95% confidence] flag{quickstart_test}
✓ CommentExtractorFinder   [82% confidence] flag{quickstart_test}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 Results Summary

Unique flags found: 1
  • flag{quickstart_test}

Total detections: 2
Finders triggered: 2/30
Execution time: 0.45s
```

### Test with Encoded Flag

```bash
# Base64 encoded flag: flag{base64_test}
echo 'ZmxhZ3tiYXNlNjRfdGVzdH0=' > test_b64.txt
python flag_finder_cli.py test_b64.txt
```

Should detect via **Base64DecoderFinder**!

### Test with Archive

```bash
zip test.zip test.txt
python flag_finder_cli.py test.zip
```

Should detect via **ArchiveDeepScanner**!

---

## 🔎 3. Use Google Dorks (1 minute)

```bash
cd osint_tools

# Show ethical warning and list all dorks
python dork_cli.py list

# Search for specific dorks
python dork_cli.py list --search "flag"

# High-confidence dorks only
python dork_cli.py list --high-confidence

# Generate queries for CTF challenge
python dork_cli.py generate --challenge "p1-build-record"

# Export dorks
python dork_cli.py export my_dorks.json --format json
```

---

## 🎯 4. Real CTF Usage (1 minute)

### Analyze Team Submission

```bash
# Analyze a CTF submission
python flag_finder_cli.py /path/to/team_submission.yaml

# Save results to file
python flag_finder_cli.py submission.yaml > results.txt

# High-confidence only
python flag_finder_cli.py --min-confidence 0.90 submission.yaml
```

### Generate OSINT Queries

```bash
cd osint_tools

# Generate dorks for your CTF domain
python dork_cli.py generate --target ctf.yourdomain.com

# Generate challenge-specific dorks
python dork_cli.py generate --challenge "network-flows" > flows_dorks.txt
```

---

## 📊 5. Python API Usage

### Flag Finders

```python
from flag_finders.core import FlagFinderManager
import asyncio

# Initialize manager
manager = FlagFinderManager()

# Find flags in a file
results = asyncio.run(manager.find_flags_parallel("submission.yaml"))

# Print results
print(f"Found {len(results['unique_flags'])} unique flags")
for flag_info in results['unique_flags']:
    print(f"  • {flag_info['flag']} [{flag_info['confidence']:.0%}]")
```

### Google Dorks

```python
from osint_tools import GoogleDorkDatabase, DorkScanner, DorkCategory

# Load database
db = GoogleDorkDatabase()

# Get CTF-relevant dorks
ctf_dorks = db.get_ctf_relevant()
print(f"CTF-relevant dorks: {len(ctf_dorks)}")

# High-confidence dorks
high_conf = db.get_high_confidence(min_confidence=0.90)
print(f"High-confidence: {len(high_conf)}")

# Generate queries
scanner = DorkScanner()
queries = scanner.generate_ctf_queries("challenge-name")
for query in queries:
    print(query)
```

---

## 🧪 Testing All Finders

### Test Suite

```bash
# Create test files for different finders
cat > test_suite.sh << 'EOF'
#!/bin/bash

# 1. Plain text flag
echo 'flag{plain_text}' > test_plain.txt

# 2. Base64 encoded
echo 'ZmxhZ3tiYXNlNjR9' > test_b64.txt

# 3. Hex encoded
echo '666c61677b6865787d' > test_hex.txt

# 4. ROT13
echo 'synt{ebg13}' > test_rot13.txt

# 5. JSON
echo '{"api_key": "flag{json_key}"}' > test.json

# 6. YAML
cat > test.yaml << 'YAML'
config:
  secret: flag{yaml_secret}
YAML

# 7. In comments
cat > test.py << 'PYTHON'
# Hidden flag: flag{in_comment}
def main():
    pass
PYTHON

# Run all tests
echo "Running flag finders on all test files..."
for file in test_*.*; do
    echo "Testing: $file"
    python flag_finder_cli.py "$file"
    echo "---"
done
EOF

chmod +x test_suite.sh
./test_suite.sh
```

---

## 📈 Advanced Usage

### Filter by Category

```bash
# Only encoding/decoding finders
python flag_finder_cli.py --category encoding submission.yaml

# Only cipher solvers
python flag_finder_cli.py --category cipher submission.yaml

# Only network analysis
python flag_finder_cli.py --category network submission.pcap
```

### Confidence Thresholds

```bash
# High confidence only (≥90%)
python flag_finder_cli.py --min-confidence 0.90 submission.yaml

# Any detection (≥50%)
python flag_finder_cli.py --min-confidence 0.50 submission.yaml
```

### Parallel Processing

```python
import asyncio
from flag_finders.core import FlagFinderManager
from pathlib import Path

async def analyze_multiple_files(files):
    manager = FlagFinderManager()
    
    tasks = [manager.find_flags_parallel(f) for f in files]
    results = await asyncio.gather(*tasks)
    
    return results

# Analyze all team submissions in parallel
files = list(Path("submissions/").glob("*.yaml"))
all_results = asyncio.run(analyze_multiple_files(files))
```

---

## 🎯 What Each Finder Does

### Encoding (5-12)
- **Base64**: Multi-layer decoding
- **Hex**: Hexadecimal strings
- **Unicode**: Escape sequences
- **URL**: URL-encoded strings

### Cipher (15-16, 29-30)
- **ROT13/Caesar**: All rotations
- **XOR**: Brute force XOR keys
- **Substitution**: Atbash, letter shifts
- **Morse**: Dot-dash decoding

### Image (17-18, 28)
- **EXIF**: Metadata extraction
- **Steganography**: LSB detection
- **QR Codes**: Decode from images

### Network (4, 19-20)
- **Flow Analysis**: PCAP-derived flows
- **DNS**: TXT records
- **Packets**: Deep payload inspection

### Files (2-3, 7-8)
- **YAML**: Nested parsing
- **JSON**: Deep object traversal
- **CSV**: Column correlation
- **Logs**: Multi-format parsing

### Code (11, 24-25)
- **Comments**: Multi-language
- **SQL**: Injection contexts
- **JavaScript**: Deobfuscation

### Binary (22-23, 26-27)
- **Binary Search**: String extraction
- **Archives**: Recursive scanning
- **Polyglot**: Multi-format files
- **Memory Dumps**: String analysis

### AI & Analysis (13-14)
- **Semantic**: GPT/Claude analysis
- **Entropy**: Encrypted data detection

---

## 🔐 Security Notes

### Flag Finders
- ✅ **Safe**: Local analysis only
- ✅ **Read-only**: Never modifies files
- ⚠️  **AI Finder**: Sends data to OpenAI/Anthropic (disable if sensitive)

### Google Dorks
- ⚠️  **ETHICAL USE ONLY**
- ✅ Only search systems you own
- ✅ Obtain written permission
- ❌ Unauthorized access is illegal

---

## 📚 Full Documentation

- **`COMPLETE_SYSTEM_SUMMARY.md`** - System overview
- **`FLAG_FINDERS_README.md`** - Complete flag finder guide
- **`GOOGLE_DORKS_README.md`** - OSINT dorks guide
- **`FLAG_FINDERS_COMPLETE.md`** - Technical deep dive

---

## 🆘 Troubleshooting

### "Module not found"
```bash
pip install aiofiles
```

### "No flags found"
- Check file format
- Try `--min-confidence 0.5`
- Check file encoding (UTF-8)

### "QR scanner not working"
```bash
pip install pyzbar opencv-python
# Linux: sudo apt-get install libzbar0
# Mac: brew install zbar
```

### "AI finder not working"
```bash
export OPENAI_API_KEY="your-key"
export ANTHROPIC_API_KEY="your-key"
```

---

## 🎉 You're Ready!

**30 Flag Finders + 31 Google Dorks = COMPLETE ARSENAL**

### Quick Commands Recap

```bash
# Flag finders
python flag_finder_cli.py file.yaml

# Google Dorks
cd osint_tools
python dork_cli.py list

# Test everything
echo 'flag{test}' > test.txt && python flag_finder_cli.py test.txt
```

### Next Steps

1. ✅ Run test suite
2. ✅ Analyze real submissions
3. ✅ Export Google Dorks
4. ✅ Integrate with grader system
5. ✅ Read full documentation

---

**🚩 Happy Flag Hunting! 🚩**

**Built for speed. Designed for CTFs. Ready to grab flags quick.**

