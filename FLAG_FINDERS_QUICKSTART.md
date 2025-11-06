# 🚀 Flag Finders - 5-Minute Quickstart

## 🎯 What You Got

**20 parallel AI-powered flag-finding agents** that scan CTF submissions and extract flags FAST.

---

## ⚡ Quick Commands

### Scan a File

```bash
cd security/ot-defrec-ctf/web/backend
python flag_finder_cli.py submission.yaml
```

### Scan Directory

```bash
python flag_finder_cli.py ./submissions/ -r
```

### Export JSON

```bash
python flag_finder_cli.py file.yaml -f json > flags.json
```

### List All Finders

```bash
python flag_finder_cli.py --list-finders
```

---

## 📦 20 Specialized Finders

| Finder | Finds |
|--------|-------|
| **StandardRegex** | flag{x}, CTF{x}, hashes |
| **YAMLParser** | Flags in YAML structure |
| **CSVParser** | Flags in CSV columns |
| **NetworkFlows** | Flags in network data |
| **Base64Decoder** | Base64-encoded flags |
| **HexDecoder** | Hex-encoded flags |
| **JSONParser** | Flags in JSON |
| **LogParser** | Flags in log files |
| **URLExtractor** | Flags in URLs/params |
| **HashDetector** | MD5/SHA1/bcrypt hashes |
| **CommentExtractor** | Flags in code comments |
| **UnicodeDecoder** | UTF-16, unicode escapes |
| **AISemanticAnalysis** | AI-powered context understanding |
| **EntropyAnalyzer** | High-entropy encrypted data |
| **ROT13/Caesar** | Rotation ciphers |
| **XORDecryptor** | XOR-encrypted flags |
| **ImageMetadata** | EXIF data in images |
| **Steganography** | LSB steganography |
| **DNSTXTRecords** | DNS exfiltration |
| **PacketPayloads** | Packet capture data |

---

## 🎓 Use in Grading

### Option 1: CLI

```bash
python flag_finder_cli.py submission.yaml -f json > flags.json
```

### Option 2: Python

```python
from flag_finders.core import find_flags_sync, init_flag_finders
from pathlib import Path

registry = init_flag_finders(Path('flag_finders'))
flags = find_flags_sync(Path('submission.yaml'), registry)

for flag in flags:
    if flag.confidence >= 0.80:
        print(f"{flag.flag} ({flag.confidence:.2f})")
```

---

## 📊 Example Output

```
🔍 Scanning: submission.yaml
   Running 12 finders on submission.yaml...
   ✓ StandardRegexFlagFinder: 3 flags
   ✓ YAMLFlagFinder: 2 flags
   ✓ Base64FlagFinder: 1 flag
✓ Found 6 flags in 0.43s

====================================================================================================
FLAG                                     CONFIDENCE   SOURCE               LOCATION                    
====================================================================================================
flag{ot_defrec_2025}                     0.95         StandardRegexFlagF   submission.yaml:line 42     
CTF{network_discovery}                   0.90         YAMLFlagFinder       submission.yaml:assets.plc1 
ZmxhZ3tzZWNyZXR9                         0.90         Base64FlagFinder     submission.yaml             
====================================================================================================

Total: 6 unique flags found
```

---

## 🔧 Add Custom Finder

Create `flag_finders/finder_21_custom.py`:

```python
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult

class CustomFinder(BaseFlagFinder):
    def __init__(self):
        super().__init__()
        self.priority = 21
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        # Your logic here
        pass
```

**It's automatically discovered!**

---

## 🎉 That's It!

**20 agents running in parallel** to find flags in seconds.

For full docs: See `FLAG_FINDERS_README.md`

---

**Built for CTF speed** ⚡

