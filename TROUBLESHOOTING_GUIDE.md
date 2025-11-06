# Troubleshooting Guide - CloudGuard AI

## 🔧 **Common Issues & Solutions**

This guide covers common issues encountered when setting up, running, or deploying CloudGuard AI, along with step-by-step solutions.

---

## 🚀 **Installation Issues**

### **1. PNPM Not Found**
**Error**: `pnpm: command not found`
**Solution**:
```bash
# Install PNPM globally
npm install -g pnpm

# Alternative: Use npm instead
npm install

# Verify installation
pnpm --version
```

### **2. Node.js Version Issues**
**Error**: `Node.js version 18.0.0 is not supported`
**Solution**:
```bash
# Check current version
node --version

# Install Node.js 20+ (using nvm recommended)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
nvm install 20
nvm use 20

# Verify
node --version  # Should be 20.x.x
```

### **3. Python Dependencies**
**Error**: `Module 'xyz' not found`
**Solution**:
```bash
# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate    # Windows

# Install all requirements
pip install -r web/backend/requirements_automation.txt

# Check installation
python -c "import flag_finders.core; print('Core imports OK')"
```

---

## 🔌 **Runtime Issues**

### **1. Port Already in Use**
**Error**: `Port 8000 is already in use`
**Solution**:
```bash
# Find process using port 8000
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Kill the process
kill -9 PID_NUMBER  # Linux/Mac
taskkill /PID PID_NUMBER /F  # Windows

# Or use different port
python mcp-server/server.py --port 8001
```

### **2. Elasticsearch Connection Failed**
**Error**: `Connection refused to localhost:9200`
**Solution**:
```bash
# Start Elasticsearch
docker run -d -p 9200:9200 -e "discovery.type=single-node" elasticsearch:8.11.0

# Or check if running
curl http://localhost:9200

# Test connection
python -c "
from elasticsearch import Elasticsearch
es = Elasticsearch(['http://localhost:9200'])
print('Connected:', es.ping())
"
```

### **3. Google Cloud Authentication**
**Error**: `google.auth.exceptions.DefaultCredentialsError`
**Solution**:
```bash
# Set up authentication
gcloud auth application-default login

# Set environment variable
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Or use API key
export GOOGLE_AI_API_KEY=your-api-key-here
```

---

## 🔍 **Scanning Issues**

### **1. No Flags Found**
**Error**: Scanner returns empty results
**Solution**:
```bash
# Try lower confidence threshold
python flag_finder_cli.py scan file.txt --min-confidence 0.4

# Use intelligent mode
python flag_finder_cli.py intelligent file.txt --adaptive

# Check file format
file file.txt
hexdump -C file.txt | head -20

# Try specific finder
python flag_finder_cli.py scan file.txt --finder "Base64 Decoder"
```

### **2. Slow Scanning**
**Error**: Scanning takes too long
**Solution**:
```python
# Enable caching
from flag_finders.cache_manager import CacheManager
cache = CacheManager(cache_dir=".cache")
cache.enable_deduplication()

# Use parallel processing
processor = ParallelProcessor(workers=8)
processor.add_batch(files)

# Filter by file type
processor.add_task(file, file_type="text")
```

### **3. Memory Issues**
**Error**: `MemoryError` or high memory usage
**Solution**:
```python
# Reduce workers
processor = ParallelProcessor(workers=4)

# Process in smaller batches
batch_size = 50
for i in range(0, len(files), batch_size):
    batch = files[i:i+batch_size]
    processor.add_batch(batch)

# Enable memory monitoring
processor.enable_memory_monitoring(max_memory_percent=80)
```

---

## 🌐 **Network & Connectivity Issues**

### **1. API Rate Limiting**
**Error**: `429 Too Many Requests`
**Solution**:
```python
# Implement rate limiting in your code
from ratelimit import limits, sleep_and_retry

@sleep_and_retry
@limits(calls=10, period=60)  # 10 calls per minute
def api_call():
    # Your API call here
    pass

# Or use exponential backoff
import time
def api_call_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            return make_api_call()
        except RateLimitError:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)  # Exponential backoff
```

### **2. SSL/TLS Issues**
**Error**: `SSL: CERTIFICATE_VERIFY_FAILED`
**Solution**:
```python
import ssl
import urllib3

# Disable SSL verification (NOT recommended for production)
urllib3.disable_warnings()

# Or use custom SSL context
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE
```

### **3. Proxy Configuration**
**Error**: `Connection timeout` or `ProxyError`
**Solution**:
```python
import os

# Set proxy environment variables
os.environ['HTTP_PROXY'] = 'http://proxy.company.com:8080'
os.environ['HTTPS_PROXY'] = 'http://proxy.company.com:8080'
os.environ['NO_PROXY'] = 'localhost,127.0.0.1'

# Or configure requests
import requests
proxies = {
    'http': 'http://proxy.company.com:8080',
    'https': 'http://proxy.company.com:8080'
}
response = requests.get('https://api.example.com', proxies=proxies)
```

---

## 🐛 **Bug Reports & Debugging**

### **1. Enable Debug Logging**
```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Or configure specific loggers
logging.getLogger('flag_finders').setLevel(logging.DEBUG)
```

### **2. Create Debug Test Case**
```python
# Create minimal test case
def debug_test():
    try:
        # Your code here
        result = your_function()
        print(f"Success: {result}")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

# Run debug test
debug_test()
```

### **3. Check System Resources**
```bash
# Linux/Mac
top -p $(pgrep python)  # CPU/Memory usage
df -h                   # Disk space
free -h                 # Memory

# Windows
tasklist /FI "IMAGENAME eq python.exe"
wmic process where name="python.exe" get workingsetsize
```

---

## 🔧 **Configuration Issues**

### **1. Environment Variables Not Set**
**Error**: `KeyError` or missing environment variables
**Solution**:
```bash
# Check current environment
env | grep -i api  # Linux/Mac
set | findstr API  # Windows

# Create .env file
cat > .env << 'EOF'
GOOGLE_AI_API_KEY=your_key_here
ELASTIC_URL=http://localhost:9200
DATABASE_URL=postgresql://user:pass@localhost/db
EOF

# Load environment
source .env  # Linux/Mac
# or use python-dotenv
from dotenv import load_dotenv
load_dotenv()
```

### **2. Configuration File Issues**
**Error**: `FileNotFoundError` or `yaml.YAMLError`
**Solution**:
```python
# Validate YAML configuration
import yaml

try:
    with open('config.yaml') as f:
        config = yaml.safe_load(f)
    print("YAML is valid")
except yaml.YAMLError as e:
    print(f"YAML error: {e}")
except FileNotFoundError:
    print("Config file not found")
```

### **3. Database Connection Issues**
**Error**: `Connection refused` or `authentication failed`
**Solution**:
```python
# Test database connection
import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        database="ctf_platform",
        user="ctf_user",
        password="your_password"
    )
    print("Database connection successful")
    conn.close()
except Exception as e:
    print(f"Database error: {e}")

# Or use SQLAlchemy
from sqlalchemy import create_engine
engine = create_engine('postgresql://user:pass@localhost/db')
try:
    engine.connect()
    print("SQLAlchemy connection successful")
except Exception as e:
    print(f"SQLAlchemy error: {e}")
```

---

## 🚀 **Performance Issues**

### **1. Slow Startup**
**Error**: Application takes too long to start
**Solution**:
```python
# Enable lazy loading
from flag_finders.core import FlagFinderEngine

# Load only essential finders initially
engine = FlagFinderEngine(load_minimal=True)

# Load additional finders on demand
engine.load_finder("Base64 Decoder")
```

### **2. High Memory Usage**
**Error**: Memory consumption too high
**Solution**:
```python
# Monitor memory usage
import psutil

process = psutil.Process()
memory_info = process.memory_info()
print(f"Memory usage: {memory_info.rss / 1024 / 1024:.2f} MB")

# Optimize memory usage
cache = CacheManager(cache_dir=".cache", max_size_mb=500)
processor = ParallelProcessor(workers=4, max_memory_percent=70)
```

### **3. CPU Usage Too High**
**Error**: High CPU utilization
**Solution**:
```python
# Reduce parallel workers
processor = ParallelProcessor(workers=2)

# Add delays between operations
import time
time.sleep(0.1)  # 100ms delay

# Use async processing
async def process_files():
    # Your async processing code
    pass
```

---

## 🔒 **Security Issues**

### **1. API Key Exposure**
**Error**: API keys visible in logs or code
**Solution**:
```python
# Use environment variables, not hardcoded keys
import os
api_key = os.getenv('GOOGLE_AI_API_KEY')

# Never log sensitive information
logger.info("API call successful")  # Good
logger.info(f"API key: {api_key}")   # Bad - security risk

# Use secret management
from google.cloud import secretmanager
client = secretmanager.SecretManagerServiceClient()
secret_name = client.secret_version_path(project, secret, version)
response = client.access_secret_version(request={"name": secret_name})
api_key = response.payload.data.decode("UTF-8")
```

### **2. Insecure File Permissions**
**Error**: Sensitive files accessible to unauthorized users
**Solution**:
```bash
# Set secure file permissions
chmod 600 .env  # Owner read/write only
chmod 600 config.yaml
chmod 700 scripts/

# Check permissions
ls -la .env  # Should be -rw-------
```

### **3. Insecure Network Communication**
**Error**: Unencrypted communication
**Solution**:
```python
# Use HTTPS for all external communication
import requests

# Good - HTTPS
response = requests.get('https://api.example.com/data')

# Bad - HTTP
response = requests.get('http://api.example.com/data')  # Security risk

# Enable SSL verification
response = requests.get('https://api.example.com/data', verify=True)
```

---

## 🧪 **Testing Issues**

### **1. Test Failures**
**Error**: Tests failing unexpectedly
**Solution**:
```bash
# Run tests in verbose mode
pytest -v web/backend/flag_finders/test_suite.py

# Run specific test
pytest web/backend/flag_finders/test_suite.py::TestBase64Decoder -v

# Check test environment
pytest --collect-only  # See all available tests

# Debug failing test
pytest -s -v web/backend/flag_finders/test_suite.py::TestBase64Decoder::test_scan_file
```

### **2. Mock Data Issues**
**Error**: Tests failing due to missing mock data
**Solution**:
```python
# Create proper test fixtures
import pytest

@pytest.fixture
def sample_file():
    return "test content with FLAG{test_123}"

@pytest.fixture
def mock_finder():
    # Your mock finder setup
    pass

def test_finder_with_mock(sample_file, mock_finder):
    result = mock_finder.scan("test.txt", sample_file.encode())
    assert len(result) > 0
```

### **3. Integration Test Issues**
**Error**: Integration tests failing
**Solution**:
```bash
# Run integration tests
pytest web/backend/flag_finders/test_suite.py::test_full_pipeline -v

# Check external dependencies
pytest --tb=short --durations=10  # Show test duration

# Use test containers
docker run -d -p 9200:9200 elasticsearch:8.11.0
```

---

## 🚀 **Deployment Issues**

### **1. Docker Build Failures**
**Error**: Docker build fails
**Solution**:
```bash
# Check Dockerfile syntax
docker build --no-cache -t cloudguard-ai .

# Debug layer by layer
docker build --no-cache --target base -t cloudguard-ai:base .

# Check for missing dependencies
pip list | grep -i missing_package

# Use multi-stage build for optimization
FROM python:3.10-slim as base
# ... dependencies
FROM base as production
# ... application
```

### **2. Container Runtime Issues**
**Error**: Container fails to start
**Solution**:
```bash
# Check container logs
docker logs container_name

# Check resource limits
docker stats

# Increase memory/CPU limits
docker run --memory=2g --cpus=2 cloudguard-ai

# Check port mapping
docker run -p 8000:8000 cloudguard-ai
```

### **3. Cloud Deployment Issues**
**Error**: Cloud deployment fails
**Solution**:
```bash
# Check Google Cloud authentication
gcloud auth list

# Check project and region
gcloud config list

# Check quotas and limits
gcloud compute regions describe us-central1 | grep -A5 QUOTA

# Enable required APIs
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
```

---

## 📊 **Monitoring & Debugging**

### **1. Enable Detailed Logging**
```python
# Configure comprehensive logging
import logging.config

LOGGING_CONFIG = {
    'version': 1,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'detailed'
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'cloudguard.log',
            'formatter': 'detailed'
        }
    },
    'loggers': {
        'flag_finders': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG'
        }
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
```

### **2. Performance Profiling**
```python
# Profile code performance
import cProfile
import pstats

def profile_function():
    # Your function to profile
    pass

# Profile execution
profiler = cProfile.Profile()
profiler.enable()

profile_function()

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 functions
```

### **3. Memory Profiling**
```python
# Profile memory usage
import tracemalloc

tracemalloc.start()

# Your code here

current, peak = tracemalloc.get_traced_memory()
print(f"Current memory: {current / 1024 / 1024:.2f} MB")
print(f"Peak memory: {peak / 1024 / 1024:.2f} MB")

tracemalloc.stop()
```

---

## 🆘 **Getting Help**

### **1. Check Documentation**
- [README.md](README.md) - Main overview
- [QUICKSTART.md](QUICKSTART.md) - 5-minute setup
- [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md) - This guide

### **2. Search Existing Issues**
- Check [GitHub Issues](https://github.com/your-repo/issues)
- Search for similar problems
- Check closed issues for solutions

### **3. Community Support**
- Join [CTF Discord servers](https://discord.gg/ctf)
- Post in [r/securityCTF](https://reddit.com/r/securityCTF)
- Ask in [Stack Overflow](https://stackoverflow.com/questions/tagged/ctf)

### **4. Create Debug Report**
```python
# Generate debug information
def create_debug_report():
    report = {
        "timestamp": datetime.now().isoformat(),
        "platform": platform.platform(),
        "python_version": sys.version,
        "dependencies": get_installed_packages(),
        "environment": dict(os.environ),
        "error_details": get_last_error(),
        "system_resources": get_system_resources()
    }

    with open('debug_report.json', 'w') as f:
        json.dump(report, f, indent=2)

    print("Debug report saved to debug_report.json")
    print("Please include this file when reporting issues")
```

---

## 🔧 **Advanced Debugging**

### **1. Use Debug Mode**
```bash
# Enable debug mode
export DEBUG=1
python flag_finder_cli.py scan file.txt --debug

# Or in code
import os
os.environ['DEBUG'] = '1'
```

### **2. Remote Debugging**
```python
# Enable remote debugging
import debugpy

# Listen for debugger connection
debugpy.listen(("0.0.0.0", 5678))
print("Waiting for debugger...")

# Your code here
debugpy.wait_for_client()
```

### **3. Performance Analysis**
```python
# Analyze performance bottlenecks
import time
import functools

def time_function(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"{func.__name__} took {end - start:.2f} seconds")
        return result
    return wrapper

# Use decorator
@time_function
def slow_operation():
    # Your slow operation
    pass
```

---

## 📞 **Support Channels**

### **Immediate Issues**
- Check this troubleshooting guide first
- Search GitHub issues for similar problems
- Check system requirements and dependencies

### **Community Support**
- [GitHub Issues](https://github.com/your-repo/issues) - Bug reports and feature requests
- [CTF Discord](https://discord.gg/ctf) - Real-time help and discussions
- [Stack Overflow](https://stackoverflow.com/questions/tagged/ctf) - Technical questions

### **Professional Support**
- For enterprise deployments: enterprise@cloudguard.ai
- For security consulting: security@cloudguard.ai
- For training and workshops: training@cloudguard.ai

---

## 🔄 **Common Issue Resolution Flow**

```
Issue Occurs
    ↓
Check This Guide
    ↓
Search GitHub Issues
    ↓
Check System Requirements
    ↓
Verify Dependencies
    ↓
Run Debug Script
    ↓
Create Debug Report
    ↓
Contact Support (if needed)
```

---

**Status**: 🔧 **TROUBLESHOOTING READY**

This guide covers the most common issues encountered when setting up and running CloudGuard AI. If you encounter an issue not covered here, please create a debug report and submit it through the appropriate support channel.

---

*Troubleshooting guide for CloudGuard AI - October 2025*

