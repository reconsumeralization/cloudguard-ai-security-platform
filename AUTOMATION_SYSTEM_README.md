# Automation System Documentation

## 🤖 Overview

The Automation System provides real-time flag detection, submission, and monitoring capabilities. It transforms the flag finding system from a manual tool into an autonomous agent that continuously hunts for flags.

## 🏗️ Architecture

### Components

```
automation/
├── auto_watcher.py       # File system monitoring daemon
├── auto_submitter.py     # Intelligent flag submission
├── parallel_processor.py # Multi-file batch processing
├── cache_manager.py      # Smart result caching
├── monitor_dashboard.py  # Real-time terminal UI
├── webhook_triggers.py   # External notifications
└── automation_cli.py     # Command-line interface
```

### Data Flow

```
New File Detected (watchdog)
    ↓
Priority Queue (parallel_processor)
    ↓
Intelligent Scanning (orchestrator)
    ↓
Cache Check (cache_manager)
    ↓
Flag Detection
    ↓
Confidence Evaluation
    ↓
Auto-Submit (if threshold met)
    ↓
Webhook Notification
    ↓
Dashboard Update
```

## 🚀 Quick Start

### Installation

```bash
pip install -r requirements_automation.txt
```

### Start Watching

```bash
python automation_cli.py watch ./challenges/ \
    --auto-submit \
    --min-confidence 0.75 \
    --workers 8
```

### Dashboard Monitoring

```bash
python monitor_dashboard.py
```

## 📋 Auto Watcher

Monitors directories for new/modified files and triggers automatic scanning.

### Basic Usage

```python
from flag_finders.auto_watcher import FileWatcher

watcher = FileWatcher(
    watch_paths=["./challenges", "./downloads"],
    auto_submit=True,
    min_confidence=0.65,
    debounce_seconds=2.0
)

# Start monitoring (runs in background)
watcher.start()

# Check status
stats = watcher.get_stats()
print(f"Files scanned: {stats['files_scanned']}")
print(f"Flags found: {stats['flags_found']}")
print(f"Auto-submitted: {stats['auto_submitted']}")

# Stop when done
watcher.stop()
```

### Advanced Configuration

```python
watcher = FileWatcher(
    watch_paths=["./challenges"],
    auto_submit=True,
    min_confidence=0.75,
    debounce_seconds=3.0,
    
    # File filters
    file_patterns=["*.txt", "*.pcap", "*.zip"],
    ignore_patterns=["*.tmp", "*.log"],
    
    # Scan options
    recursive=True,
    max_file_size_mb=100,
    
    # Parallel processing
    parallel_workers=8,
    queue_priority="high",
    
    # Notifications
    webhook_url="https://your-server.com/hooks/flags",
    slack_webhook="https://hooks.slack.com/...",
    
    # Logging
    log_file="./watcher.log",
    log_level="INFO"
)
```

### Event Callbacks

```python
def on_flag_found(flag_result):
    print(f"🎉 Flag: {flag_result.flag}")
    # Custom handling

def on_file_error(file_path, error):
    print(f"❌ Error processing {file_path}: {error}")

watcher = FileWatcher(watch_paths=["./challenges"])
watcher.on("flag_found", on_flag_found)
watcher.on("file_error", on_file_error)
watcher.start()
```

## 📤 Auto Submitter

Automatically submits high-confidence flags with rate limiting and retry logic.

### Basic Usage

```python
from flag_finders.auto_submitter import AutoSubmitter

submitter = AutoSubmitter(
    api_url="https://ctf.example.com/api/submit",
    api_token="your_token_here",
    min_confidence=0.75
)

# Submit flag
success = submitter.submit_flag(
    flag="FLAG{example}",
    challenge_id="ch001",
    confidence=0.85
)
```

### Rate Limiting

```python
submitter = AutoSubmitter(
    api_url="https://ctf.example.com/api/submit",
    api_token="your_token",
    
    # Rate limits
    max_submissions_per_minute=10,
    max_submissions_per_hour=100,
    
    # Retry logic
    max_retries=3,
    retry_delay=5.0,
    exponential_backoff=True
)
```

### Submission Strategies

```python
# Conservative (only very high confidence)
submitter.set_strategy("conservative", min_confidence=0.9)

# Aggressive (submit everything reasonable)
submitter.set_strategy("aggressive", min_confidence=0.6)

# Adaptive (learns from success/failure)
submitter.set_strategy("adaptive", learning_rate=0.1)
```

## ⚡ Parallel Processor

Batch process multiple files with priority queuing.

### Basic Usage

```python
from flag_finders.parallel_processor import ParallelProcessor

processor = ParallelProcessor(workers=8)

# Add files
processor.add_task("challenge1.txt", priority="high")
processor.add_task("challenge2.pcap", priority="normal")
processor.add_batch(["file3.zip", "file4.pdf"])

# Process all
results = processor.process_all()

for file_path, flags in results.items():
    print(f"{file_path}: {len(flags)} flags found")
```

### Priority Management

```python
# Priority levels (highest to lowest)
processor.add_task(file, priority="critical")  # 100
processor.add_task(file, priority="high")      # 75
processor.add_task(file, priority="normal")    # 50
processor.add_task(file, priority="low")       # 25
```

### Performance Tuning

```python
processor = ParallelProcessor(
    workers=multiprocessing.cpu_count(),
    queue_size=1000,
    timeout_seconds=300,
    
    # Memory management
    max_memory_percent=80,
    chunk_size=100,
    
    # Progress tracking
    show_progress=True,
    progress_callback=lambda p: print(f"{p:.1%} complete")
)
```

## 🎯 Cache Manager

Smart caching and deduplication to avoid redundant scanning.

### Basic Usage

```python
from flag_finders.cache_manager import CacheManager

cache = CacheManager(cache_dir=".cache")

# Check cache
if cache.has_result(file_path):
    flags = cache.get_result(file_path)
else:
    flags = scan_file(file_path)
    cache.store_result(file_path, flags)
```

### Deduplication

```python
cache = CacheManager(cache_dir=".cache")
cache.enable_deduplication()

# Identical files (by hash) won't be rescanned
file_hash = cache.get_file_hash("file.txt")
if cache.is_duplicate(file_hash):
    print("Already scanned an identical file")
    flags = cache.get_by_hash(file_hash)
```

### Cache Management

```python
# Clear old entries
cache.clear_older_than(days=7)

# Clear specific patterns
cache.clear_pattern("*.tmp")

# Get statistics
stats = cache.get_stats()
print(f"Cache hit rate: {stats['hit_rate']:.1%}")
print(f"Space saved: {stats['scans_avoided']} scans")

# Export cache
cache.export_to_file("cache_backup.json")
```

## 📊 Monitor Dashboard

Real-time terminal UI for monitoring automation status.

### Features

- Live flag detection feed
- Performance metrics
- System resource usage
- Queue statistics
- Success/failure rates

### Usage

```bash
# Start dashboard
python monitor_dashboard.py

# With custom refresh rate
python monitor_dashboard.py --refresh 1.0

# With log tail
python monitor_dashboard.py --show-logs
```

### Programmatic Access

```python
from flag_finders.monitor_dashboard import DashboardServer

dashboard = DashboardServer(port=8080)
dashboard.start()

# Update stats
dashboard.update_stat("flags_found", 42)
dashboard.update_stat("success_rate", 0.75)

# Add event
dashboard.add_event("Flag found in challenge.txt")
```

## 🔗 Webhook Triggers

Send notifications to external services when flags are found.

### Basic Usage

```python
from flag_finders.webhook_triggers import WebhookManager

webhook = WebhookManager()
webhook.add_endpoint("https://your-server.com/api/flags")

# Send notification
webhook.trigger_on_flag_found({
    "flag": "FLAG{example}",
    "confidence": 0.85,
    "file": "challenge.txt",
    "timestamp": "2025-10-22T12:00:00Z"
})
```

### Integrations

#### Slack

```python
webhook.add_slack_webhook(
    url="https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
    channel="#flags",
    username="FlagBot"
)
```

#### Discord

```python
webhook.add_discord_webhook(
    url="https://discord.com/api/webhooks/YOUR/WEBHOOK",
    username="FlagFinder",
    avatar_url="https://example.com/avatar.png"
)
```

#### Custom

```python
def custom_handler(flag_data):
    # Your custom logic
    send_email(f"Flag found: {flag_data['flag']}")

webhook.add_custom_handler(custom_handler)
```

### Filtering

```python
# Only trigger for high confidence
webhook.set_confidence_threshold(0.8)

# Only specific file types
webhook.set_file_filter(["*.pcap", "*.zip"])

# Rate limiting
webhook.set_rate_limit(max_per_minute=10)
```

## 🛠️ Command-Line Interface

### Commands

```bash
# Start file watcher
automation_cli.py watch <directory> [options]

# Batch process
automation_cli.py batch <directory> [options]

# Start dashboard
automation_cli.py dashboard [options]

# Show statistics
automation_cli.py stats

# Clear cache
automation_cli.py clear-cache

# Export results
automation_cli.py export --format json --output results.json
```

### Common Options

```bash
--auto-submit          # Enable automatic submission
--min-confidence 0.75  # Minimum confidence threshold
--workers 8            # Number of parallel workers
--webhook <url>        # Webhook notification URL
--config <file>        # Load configuration file
--verbose             # Detailed logging
```

### Configuration File

```yaml
# config.yaml
watcher:
  paths:
    - ./challenges
    - ./downloads
  auto_submit: true
  min_confidence: 0.75
  debounce: 2.0

submitter:
  api_url: https://ctf.example.com/api/submit
  api_token: ${CTF_TOKEN}
  rate_limit: 10

processor:
  workers: 8
  timeout: 300

cache:
  enabled: true
  directory: .cache
  ttl_days: 7

webhooks:
  - url: https://your-server.com/hooks
    type: generic
  - url: https://hooks.slack.com/...
    type: slack
    channel: "#flags"

logging:
  level: INFO
  file: automation.log
```

Load config:

```bash
automation_cli.py watch --config config.yaml
```

## 📈 Performance Optimization

### Best Practices

1. **Adjust workers based on CPU**
   ```python
   workers = multiprocessing.cpu_count() - 1
   ```

2. **Enable caching**
   ```python
   cache.enable_deduplication()
   ```

3. **Use priority queues**
   ```python
   processor.add_task(urgent_file, priority="critical")
   ```

4. **Set appropriate confidence thresholds**
   ```python
   submitter.min_confidence = 0.8  # Avoid false positives
   ```

5. **Monitor resource usage**
   ```bash
   python monitor_dashboard.py
   ```

## 🧪 Testing

```bash
# Test auto watcher
pytest test_automation.py::test_auto_watcher -v

# Test parallel processing
pytest test_automation.py::test_parallel_processor -v

# Integration tests
pytest test_automation.py::test_full_pipeline -v
```

## 🐛 Troubleshooting

### Watcher not detecting files

- Check file permissions
- Verify watch paths exist
- Check file pattern filters
- Enable verbose logging

### High CPU usage

- Reduce number of workers
- Increase debounce time
- Enable caching
- Filter file types

### Memory issues

- Set max memory limit
- Process in smaller batches
- Clear cache regularly
- Reduce queue size

### Submission failures

- Check API token
- Verify rate limits
- Enable retry logic
- Check network connectivity

## 📚 Examples

See `examples/automation/` for complete examples:
- `basic_watcher.py` - Simple file monitoring
- `advanced_pipeline.py` - Full automation pipeline
- `custom_webhooks.py` - Custom notification handlers
- `distributed_scanning.py` - Multi-machine setup

## 🤝 Integration with Other Systems

### CI/CD Pipeline

```yaml
# .github/workflows/flag-finder.yml
name: Auto Flag Finder
on: [push]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Scan for flags
        run: |
          pip install -r requirements_automation.txt
          python automation_cli.py batch ./challenges
```

### Docker

```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements_automation.txt .
RUN pip install -r requirements_automation.txt
COPY . .
CMD ["python", "automation_cli.py", "watch", "/data"]
```

---

**Automate Everything! 🤖**
