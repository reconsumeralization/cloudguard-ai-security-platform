# CTF Automation System - Quick Start Guide

**Location**: `C:\Users\recon\Bunk\security\ot-defrec-ctf\web\backend\flag_finders\`

This guide covers the complete automated CTF flag finding, caching, and submission system.

---

## 🚀 Quick Setup

### 1. Install Dependencies

```bash
cd C:\Users\recon\Bunk\security\ot-defrec-ctf\web\backend

# Install automation dependencies
pip install -r requirements_automation.txt

# Or install all systems at once
pip install -r requirements.txt
```

**Key Dependencies**:
- `watchdog` - File system monitoring
- `aiohttp`, `aiofiles` - Async HTTP and file operations
- `redis`, `rq` - Job queue (optional for distributed processing)
- `sqlalchemy` - Database for flag tracking
- `diskcache` - Fast local caching

### 2. Verify Installation

```bash
# Test the automation CLI
python -m flag_finders.automation_cli --help
```

Expected output:
```
🚀 CTF Flag Finding Automation - Rapid flag discovery system

usage: automation_cli.py [-h] {watch,batch,auto,quick,perf} ...

positional arguments:
  {watch,batch,auto,quick,perf}
    watch               Watch directories for new files
    batch               Process files in parallel
    auto                Full automation (watch + process + submit)
    quick               Quick scan single file
    perf                View performance analytics
```

---

## 📋 Usage Modes

### Mode 1: Quick Scan (Single File)

Fastest way to scan a single file:

```bash
# Basic scan
python -m flag_finders.automation_cli quick challenge.zip

# Verbose output with context
python -m flag_finders.automation_cli quick challenge.zip --verbose

# Higher confidence threshold
python -m flag_finders.automation_cli quick challenge.zip --confidence 0.85
```

**Output Example**:
```
⚡ QUICK SCAN: challenge.zip
============================================================

🎯 FOUND 2 FLAG(S):

1. flag{1337_h4x0r}
   Confidence: 95.00%
   Finder: RegexStandardFinder

2. FLAG_SECRET_12345
   Confidence: 87.50%
   Finder: EntropyAnalyzer

============================================================
```

### Mode 2: Watch Mode (Directory Monitoring)

Watch a directory for new CTF challenge files and auto-scan:

```bash
# Basic watching
python -m flag_finders.automation_cli watch /downloads

# Watch multiple directories
python -m flag_finders.automation_cli watch /downloads /ctf_challenges /tmp

# Scan existing files first, then watch for new ones
python -m flag_finders.automation_cli watch /downloads --scan-existing

# Adjust confidence threshold
python -m flag_finders.automation_cli watch /downloads --confidence 0.75
```

**Features**:
- ✅ Real-time file monitoring
- ✅ Automatic scanning of new files
- ✅ Cache integration (skips identical files)
- ✅ Deduplication (same flag from multiple sources)
- ✅ Runs continuously until Ctrl+C

**Output Example**:
```
🔍 WATCH MODE - Monitoring for new files
============================================================

[Cache] Loaded 150 entries from flag_scan_cache.pkl

[Watch] New file detected: challenge_001.zip
[Cache] MISS: challenge_001.zip
[Scan] Processing: challenge_001.zip
[Scan] Found 3 flags in 0.45s

[Watch] New file detected: challenge_002.zip
[Cache] HIT: challenge_002.zip (age: 1.2h)
[Cache] Using cached results (skipping scan)
```

### Mode 3: Batch Processing (Parallel)

Process multiple files in parallel using worker pool:

```bash
# Process files with 8 workers
python -m flag_finders.automation_cli batch /downloads --workers 8

# Process entire directory tree recursively
python -m flag_finders.automation_cli batch /ctf_challenges --recursive --workers 16

# Set priority (critical/high/normal/low)
python -m flag_finders.automation_cli batch /urgent_challenges --priority critical

# Adjust confidence threshold
python -m flag_finders.automation_cli batch /downloads --confidence 0.80
```

**Features**:
- ✅ Parallel processing (configurable worker pool)
- ✅ Priority queue (critical > high > normal > low)
- ✅ Cache integration
- ✅ Progress tracking
- ✅ Automatic file discovery (recursive)

**Output Example**:
```
🚀 BATCH MODE - Parallel processing
============================================================

[Workers] Started 8 worker threads
[Queue] Added 45 files to processing queue

[Worker 1] Processing: challenge_001.zip (Priority: HIGH)
[Worker 2] Processing: challenge_002.zip (Priority: NORMAL)
[Worker 3] Processing: challenge_003.zip (Priority: NORMAL)
...

Progress: [████████░░░░░░░░] 45/100 files (45%)
Flags found: 127
Time elapsed: 00:02:34
```

### Mode 4: Full Automation (RECOMMENDED for CTFs)

**Complete end-to-end automation**: Watch → Scan → Submit to CTF API

```bash
# Full automation with API submission
python -m flag_finders.automation_cli auto /downloads \
  --api-url https://ctf.example.com/api/submit \
  --token YOUR_API_TOKEN

# With team ID
python -m flag_finders.automation_cli auto /downloads \
  --api-url https://ctf.example.com/api/submit \
  --token YOUR_API_TOKEN \
  --team-id TEAM_12345

# Scan existing files first
python -m flag_finders.automation_cli auto /downloads \
  --api-url https://ctf.example.com/api/submit \
  --token YOUR_API_TOKEN \
  --scan-existing

# More workers for faster processing
python -m flag_finders.automation_cli auto /downloads \
  --api-url https://ctf.example.com/api/submit \
  --token YOUR_API_TOKEN \
  --workers 16 \
  --confidence 0.80
```

**Features**:
- ✅ File system monitoring
- ✅ Automatic scanning
- ✅ Queued submission with retry logic
- ✅ Rate limiting (respects CTF API limits)
- ✅ Status updates every 60 seconds
- ✅ Final statistics on exit

**Output Example**:
```
🤖 FULL AUTOMATION MODE
============================================================
Features: Watch + Process + Submit
============================================================

[Cache] Loaded 150 entries from flag_scan_cache.pkl
Scanning existing files...
[Scan] Found 12 flags in existing files
[Submit] Queued 12 flags for submission

[Watch] Monitoring /downloads for new files...

============================================================
STATUS UPDATE (1 min)
============================================================
Files scanned:   45
Flags found:     127
Flags submitted: 124
Submit queue:    3
Success rate:    98.4%
============================================================

[Watch] New file: challenge_046.zip
[Scan] Found 2 flags
[Submit] Queued 2 flags

============================================================
STATUS UPDATE (2 min)
============================================================
Files scanned:   46
Flags found:     129
Flags submitted: 127
Submit queue:    2
Success rate:    98.4%
============================================================
```

**Press Ctrl+C to stop**:
```
^C
Shutting down...

FINAL STATISTICS
============================================================
Files scanned:     67
Flags found:       198
Flags submitted:   195
Submission failed: 3
Success rate:      98.5%
Total uptime:      01:23:45
============================================================
```

### Mode 5: Performance Analytics

View performance statistics for flag finders:

```bash
# Basic performance stats
python -m flag_finders.automation_cli perf

# Detailed stats with file type strengths
python -m flag_finders.automation_cli perf --detailed
```

**Output Example**:
```
📊 PERFORMANCE ANALYTICS
============================================================

Total finders: 12

Top 10 Performers:
------------------------------------------------------------

1. RegexStandardFinder
   Success Rate:     85.3%
   Avg Confidence:   92.1%
   Avg Runtime:      0.023s
   Priority Score:   8.7/10
   Best file types:  txt, log, md

2. EntropyAnalyzer
   Success Rate:     73.2%
   Avg Confidence:   88.5%
   Avg Runtime:      0.145s
   Priority Score:   7.9/10
   Best file types:  bin, jpg, png

3. Base64Decoder
   Success Rate:     61.8%
   Avg Confidence:   79.3%
   Avg Runtime:      0.089s
   Priority Score:   7.2/10
   Best file types:  txt, json, xml
...
```

---

## 🎯 Real-World CTF Workflow

### Scenario: Live CTF Competition

```bash
# Terminal 1: Start full automation
cd C:\Users\recon\Bunk\security\ot-defrec-ctf\web\backend

# Set environment variables
export CTF_API_URL="https://ctfd.example.com/api/v1/flags"
export CTF_TOKEN="ctf_team_token_12345"

# Run full automation with existing file scan
python -m flag_finders.automation_cli auto ~/Downloads/ctf_challenges \
  --api-url $CTF_API_URL \
  --token $CTF_TOKEN \
  --scan-existing \
  --workers 16 \
  --confidence 0.85

# Terminal 2: Monitor cache statistics
watch -n 10 'python -c "
from flag_finders.cache_manager import CacheManager
c = CacheManager()
s = c.get_stats()
print(f\"Hit Rate: {s[\"hit_rate\"]:.1%}\")
print(f\"Entries: {s[\"entries\"]}\")
print(f\"Time Saved: {s[\"total_scan_time_saved\"]:.1f}s\")
"'

# Terminal 3: Quick manual scans as needed
python -m flag_finders.automation_cli quick suspicious_file.bin --verbose
```

### Scenario: Bug Bounty / Security Research

```bash
# Scan downloads folder for exposed credentials
python -m flag_finders.automation_cli batch ~/Downloads \
  --recursive \
  --confidence 0.90 \
  --workers 8

# Watch for new files in specific folder
python -m flag_finders.automation_cli watch ~/security_research/targets \
  --scan-existing
```

---

## 🔧 Advanced Configuration

### Environment Variables

Create `.env` file in `web/backend/`:

```bash
# CTF API Configuration
CTF_API_URL=https://ctf.example.com/api/v1/flags
CTF_TOKEN=your_api_token_here
CTF_TEAM_ID=team_12345

# Cache Configuration
CACHE_MAX_AGE_HOURS=24
CACHE_FILE_PATH=/tmp/ctf_flag_cache.pkl

# Processing Configuration
DEFAULT_WORKERS=8
DEFAULT_CONFIDENCE=0.75

# Logging
LOG_LEVEL=INFO
LOG_FILE=/tmp/ctf_automation.log
```

Load with:
```bash
# Install python-dotenv if not already installed
pip install python-dotenv

# Automatically loaded by automation_cli
python -m flag_finders.automation_cli auto /downloads
```

### Cache Management

```python
# View cache stats
from flag_finders.cache_manager import CacheManager

cache = CacheManager()
stats = cache.get_stats()

print(f"Cache hit rate: {stats['hit_rate']:.1%}")
print(f"Total entries: {stats['entries']}")
print(f"Time saved: {stats['total_scan_time_saved']:.1f}s")

# Export cache as JSON for inspection
cache.export_json('cache_export.json')

# Clear cache if needed
cache.clear()
cache.save()
```

### Deduplication Management

```python
from flag_finders.cache_manager import DeduplicationManager

dedup = DeduplicationManager()

# Check if flag is duplicate
is_dup = dedup.is_duplicate("flag{test123}")

# Get all unique flags
all_flags = dedup.get_all_flags()

# Get sources for a specific flag
sources = dedup.get_flag_sources("flag{test123}")

# Export deduplication data
dedup.export_json('dedup_export.json')
```

---

## 📊 System Architecture

```
┌──────────────────────────────────────────────┐
│  automation_cli.py (User Interface)          │
│  - Command routing                            │
│  - Argument parsing                           │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│  AutoWatcher (File System Monitor)           │
│  - watchdog.observers.Observer               │
│  - Monitors directories for new files        │
│  - Triggers scanning pipeline                │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│  CacheManager (SHA256 Deduplication)         │
│  - Checks file hash against cache            │
│  - Returns cached results if available       │
│  - 24-hour expiry (configurable)             │
└────────────┬─────────────────────────────────┘
             │ (cache miss)
             ▼
┌──────────────────────────────────────────────┐
│  IntelligentOrchestrator (Adaptive Scanning) │
│  - File type detection                        │
│  - Adaptive finder selection                  │
│  - Parallel execution                         │
│  - Performance tracking                       │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│  Flag Finders (12+ specialized scanners)     │
│  - RegexStandardFinder                        │
│  - EntropyAnalyzer                            │
│  - Base64Decoder                              │
│  - [9 more specialized finders]               │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│  DeduplicationManager                         │
│  - Filters duplicate flags                    │
│  - Tracks flag sources                        │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│  QueuedSubmitter (API Submission)            │
│  - Queue management                           │
│  - Retry logic with exponential backoff      │
│  - Rate limiting                              │
│  - Success/failure tracking                   │
└──────────────────────────────────────────────┘
```

---

## 🐛 Troubleshooting

### Issue: ImportError for relative imports

**Error**:
```
ImportError: attempted relative import with no known parent package
```

**Solution**: Always run as a module:
```bash
# ❌ Wrong
python automation_cli.py

# ✅ Correct
python -m flag_finders.automation_cli
```

### Issue: ModuleNotFoundError for 'watchdog'

**Error**:
```
ModuleNotFoundError: No module named 'watchdog'
```

**Solution**: Install dependencies:
```bash
pip install -r requirements_automation.txt
```

### Issue: Cache not persisting

**Check**:
```bash
# Verify cache file exists
ls -la flag_scan_cache.pkl

# Check permissions
chmod 644 flag_scan_cache.pkl
```

**Reset cache**:
```python
from flag_finders.cache_manager import CacheManager
cache = CacheManager()
cache.clear()
cache.save()
```

### Issue: API submission failing

**Debug**:
```bash
# Test API connection manually
curl -X POST https://ctf.example.com/api/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"flag":"flag{test123}"}'

# Check submission queue
# (Add debug logging to QueuedSubmitter)
```

---

## 🎓 Integration with Other Tools

### With Kali Tools

```bash
# 1. Run nmap scan and download results
nmap -sV target.com -oA scan_results

# 2. Watch scan output directory
python -m flag_finders.automation_cli watch . --scan-existing

# 3. Automatically find flags in scan results
```

### With Burp Suite

```bash
# 1. Configure Burp to save responses to /burp_responses/
# 2. Watch the directory
python -m flag_finders.automation_cli watch /burp_responses
```

### With Google Dorking (GHDB)

```bash
# 1. Run GHDB automation
python ghdb_automation.py custom target.com ~/dork_results/

# 2. Watch for downloaded files
python -m flag_finders.automation_cli watch ~/dork_results/downloads
```

---

## 📈 Performance Tips

### 1. Increase Workers for Large Batches
```bash
# Default: 8 workers
python -m flag_finders.automation_cli batch /large_dataset --workers 32
```

### 2. Adjust Confidence Threshold
```bash
# Higher = fewer false positives, might miss flags
--confidence 0.90

# Lower = more flags, more false positives
--confidence 0.60
```

### 3. Use Cache Effectively
```bash
# Cache hit rate should be >30% for efficiency
# Monitor with cache stats
```

### 4. Prioritize Critical Files
```bash
python -m flag_finders.automation_cli batch /urgent --priority critical
```

---

## 🔐 Security Considerations

⚠️ **IMPORTANT**: This system is designed for:
- ✅ Authorized CTF competitions
- ✅ Security research with permission
- ✅ Personal learning environments
- ✅ Bug bounty programs (authorized targets)

❌ **DO NOT**:
- Use on systems without authorization
- Submit flags to CTFs you're not participating in
- Use for malicious purposes

---

## 📚 Additional Documentation

- **cache_manager.py** - Caching and deduplication implementation
- **automation_cli.py** - CLI interface code
- **auto_watcher.py** - File system monitoring
- **auto_submitter.py** - API submission logic
- **orchestrator.py** - Intelligent scanning orchestration
- **parallel_processor.py** - Parallel processing system

---

## 🎯 Quick Command Reference

```bash
# Quick scan
python -m flag_finders.automation_cli quick FILE

# Watch directory
python -m flag_finders.automation_cli watch DIR [--scan-existing]

# Batch process
python -m flag_finders.automation_cli batch DIR [--workers N]

# Full automation
python -m flag_finders.automation_cli auto DIR --api-url URL --token TOKEN

# Performance stats
python -m flag_finders.automation_cli perf [--detailed]
```

---

*For CTF competitions and authorized security testing only*
