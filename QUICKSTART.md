# 🚀 CTF Platform Quickstart Guide

## 5-Minute Setup

Get the complete flag finding, automation, and cloud security system running in minutes!

## 📋 Prerequisites

- **Python 3.10+**
- **pip**
- **Git**
- **8GB+ RAM** (recommended for ML features)
- **Multi-core CPU** (for parallel processing)

## ⚡ Quick Installation

### Step 1: Clone & Navigate

```bash
cd security/ot-defrec-ctf
```

### Step 2: Create Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### Step 3: Install Dependencies

Choose your installation level:

#### **Option A: Basic Flag Finders** (Finders 1-30)
```bash
pip install -r web/backend/requirements_flag_finders.txt
```

#### **Option B: Intelligent System** (+ ML, Audio/Video)
```bash
pip install -r web/backend/requirements_intelligent.txt
```

#### **Option C: Complete System** (+ Automation)
```bash
pip install -r web/backend/requirements_automation.txt
```

## 🎯 Quick Tests

### Test 1: Basic Flag Finding

```bash
# Create test file
echo "The flag is FLAG{hello_world_123}" > test.txt

# Scan it
cd web/backend
python flag_finder_cli.py scan test.txt
```

**Expected Output**:
```
✓ Found flag: FLAG{hello_world_123}
  Finder: Regex Standard
  Confidence: 0.95
  Location: line 1
```

### Test 2: Base64 Encoded Flag

```bash
# Create encoded flag
echo "RkxBR3tiYXNlNjRfZW5jb2RlZF8xMjN9" > encoded.txt

# Scan it
python flag_finder_cli.py scan encoded.txt
```

**Expected Output**:
```
✓ Found flag: FLAG{base64_encoded_123}
  Finder: Base64 Decoder
  Confidence: 0.90
  Location: decoded from base64
```

### Test 3: Intelligent Orchestrator

```bash
# Adaptive scanning (selects best finders)
python flag_finder_cli.py intelligent test.txt --adaptive
```

### Test 4: Batch Processing

```bash
# Scan entire directory
python flag_finder_cli.py scan-dir ./test_challenges/
```

## 🤖 Automation Quickstart

### Start File Watcher

```bash
cd web/backend

# Watch directory for new files
python flag_finders/automation_cli.py watch ./challenges/ \
    --min-confidence 0.75 \
    --workers 4
```

**What it does**:
- Monitors `./challenges/` directory
- Auto-scans new files
- Shows real-time results
- Press `Ctrl+C` to stop

### Real-Time Dashboard

```bash
# In another terminal
python flag_finders/monitor_dashboard.py
```

**Shows**:
- Live flag discoveries
- Success rates
- Performance metrics
- System resources

## ☁️ Cloud Security Testing

### Passive Scanning (Safe)

```bash
# Create test Kubernetes config
cat > k8s-test.yaml << EOF
apiVersion: v1
kind: Pod
spec:
  hostNetwork: true
  volumes:
    - name: docker-socket
      hostPath:
        path: /var/run/docker.sock
EOF

# Scan for vulnerabilities
python flag_finder_cli.py scan k8s-test.yaml
```

### Active Testing (CTF Only!)

```python
# test_container_escape.py
from cloud_security.container_escape_tester import ContainerEscapeTester

tester = ContainerEscapeTester()
vulnerabilities = tester.run_all_checks(active_mode=True)

for vuln in vulnerabilities:
    print(f"{vuln.severity}: {vuln.description}")
    if vuln.flag_found:
        print(f"FLAG: {vuln.flag_value}")
```

```bash
python test_container_escape.py
```

## 🕵️ OSINT / Google Dorks

### List Available Dorks

```bash
cd web/backend
python osint_tools/dork_cli.py list
```

### Search by Category

```bash
# Show authentication-related dorks
python osint_tools/dork_cli.py list --category authentication

# Show vulnerability dorks
python osint_tools/dork_cli.py list --category vulnerabilities
```

### Generate Queries

```bash
# Generate query for login pages
python osint_tools/dork_cli.py generate login_pages --domain example.com
```

## 📊 MCP Server Integration

The Model Context Protocol server exposes all capabilities as callable tools.

### Start MCP Server

```bash
cd mcp-server
python server.py
```

### Available Tools

1. **scan_for_flags** - Scan single file
2. **batch_scan_flags** - Scan directory in parallel
3. **start_flag_watcher** - Start automated monitoring
4. **get_finder_performance** - Get analytics
5. **check_container_security** - Cloud security checks
6. **scan_cloud_config** - Analyze K8s/Docker configs
7. **export_flag_cache** - Export results

## 🎓 Common Workflows

### Workflow 1: CTF Competition Setup

```bash
# 1. Start automation
python automation_cli.py watch ./challenges/ --auto-submit

# 2. Start dashboard (in another terminal)
python monitor_dashboard.py

# 3. Download challenges to ./challenges/
# 4. Watch flags appear in real-time!
```

### Workflow 2: Manual Challenge Analysis

```bash
# 1. Scan with all finders
python flag_finder_cli.py scan challenge.zip

# 2. If no results, try intelligent mode
python flag_finder_cli.py intelligent challenge.zip --adaptive

# 3. Check specific finder
python flag_finder_cli.py scan challenge.zip --finder "Base64 Decoder"
```

### Workflow 3: Bulk Challenge Processing

```bash
# 1. Create priority queue
python -c "
from flag_finders.parallel_processor import ParallelProcessor
processor = ParallelProcessor(workers=8)
processor.add_batch(['ch1.txt', 'ch2.pcap', 'ch3.zip'])
results = processor.process_all()
print(f'Found {sum(len(r) for r in results.values())} flags')
"
```

### Workflow 4: Cloud Security Audit

```bash
# 1. Collect all K8s/Docker configs
find . -name "*.yaml" -o -name "docker-compose.yml" > configs.txt

# 2. Scan all
while read config; do
    python flag_finder_cli.py scan "$config"
done < configs.txt

# 3. Generate report
python cloud_security/container_escape_tester.py --report audit.json
```

## 🔧 Configuration

### Create config.yaml

```yaml
# config.yaml
flag_finders:
  min_confidence: 0.65
  timeout_seconds: 30
  enabled_finders: "all"  # or list specific ones

orchestrator:
  adaptive_learning: true
  max_finders_per_scan: 15
  correlation_enabled: true

automation:
  watch_paths:
    - ./challenges
    - ./downloads
  auto_submit: false
  parallel_workers: 8
  
cache:
  enabled: true
  directory: .cache
  ttl_days: 7

logging:
  level: INFO
  file: ctf_platform.log
```

### Use config

```bash
python flag_finder_cli.py scan challenge.txt --config config.yaml
```

## 📊 Performance Tips

### 1. Adjust Workers

```bash
# Use CPU count
python -c "import multiprocessing; print(multiprocessing.cpu_count())"

# Set workers to CPU count - 1
python automation_cli.py watch ./challenges/ --workers 7
```

### 2. Enable Caching

```python
from flag_finders.cache_manager import CacheManager
cache = CacheManager(cache_dir=".cache")
cache.enable_deduplication()  # Avoid duplicate scans
```

### 3. Filter File Types

```bash
# Only scan specific types
python automation_cli.py watch ./challenges/ --patterns "*.txt,*.pcap,*.zip"
```

### 4. Adjust Confidence

```bash
# Lower for more results (more false positives)
python flag_finder_cli.py scan challenge.txt --min-confidence 0.5

# Higher for accuracy (fewer false positives)
python flag_finder_cli.py scan challenge.txt --min-confidence 0.85
```

## 🐛 Troubleshooting

### "Module not found" errors

```bash
# Ensure you're in venv
which python  # Should show venv path

# Reinstall requirements
pip install -r web/backend/requirements_automation.txt --force-reinstall
```

### "Permission denied" errors

```bash
# Linux/Mac: Make scripts executable
chmod +x flag_finder_cli.py automation_cli.py

# Windows: Run as administrator or check antivirus
```

### "No flags found"

```bash
# Try lower confidence
python flag_finder_cli.py scan challenge.txt --min-confidence 0.4

# Try all finders
python flag_finder_cli.py intelligent challenge.txt --adaptive

# Check file content
file challenge.txt
hexdump -C challenge.txt | head
```

### High CPU usage

```bash
# Reduce workers
python automation_cli.py watch ./challenges/ --workers 2

# Disable heavy finders
python flag_finder_cli.py scan challenge.txt --exclude-finders "Audio Analyzer,Video Analyzer"
```

## 📚 Next Steps

### Learn More
- Read **[FLAG_FINDERS_README.md](FLAG_FINDERS_README.md)** for all 39 finders
- Read **[AUTOMATION_SYSTEM_README.md](AUTOMATION_SYSTEM_README.md)** for automation
- Read **[CLOUD_SECURITY_TESTING.md](CLOUD_SECURITY_TESTING.md)** for cloud security

### Examples
```bash
# Check examples directory
ls examples/

# Run example scripts
python examples/basic_usage.py
python examples/automation_demo.py
```

### Testing
```bash
# Run test suite
pytest web/backend/flag_finders/test_suite.py -v

# Test specific finder
pytest web/backend/flag_finders/test_suite.py::TestBase64Decoder -v
```

## 🎯 CTF Competition Checklist

Before competition:
- [ ] Install all dependencies
- [ ] Test basic flag finding
- [ ] Configure automation
- [ ] Set up dashboard
- [ ] Test internet connectivity
- [ ] Prepare challenge directory

During competition:
- [ ] Start automation watcher
- [ ] Monitor dashboard
- [ ] Download challenges to watch directory
- [ ] Review high-confidence flags
- [ ] Submit flags manually or auto

After competition:
- [ ] Export results: `python automation_cli.py export --format json`
- [ ] Review cache: `python automation_cli.py stats`
- [ ] Analyze performance: `python flag_finder_cli.py performance`

## 🤝 Getting Help

- **Documentation**: Check README files in this directory
- **Examples**: See `examples/` directory
- **Issues**: Open GitHub issue
- **Community**: Join CTF Discord servers

## 🎉 You're Ready!

You now have a powerful CTF flag finding system. Start with basic scans, then enable automation as you get comfortable.

**Good luck in your CTF competitions! 🏆**

---

**Quick Reference Card**

```bash
# Scan single file
python flag_finder_cli.py scan <file>

# Scan directory
python flag_finder_cli.py scan-dir <directory>

# Intelligent scan
python flag_finder_cli.py intelligent <file> --adaptive

# Start automation
python automation_cli.py watch <directory>

# Start dashboard
python monitor_dashboard.py

# List Google Dorks
python osint_tools/dork_cli.py list

# Cloud security check
python flag_finder_cli.py scan <k8s-config.yaml>
```
