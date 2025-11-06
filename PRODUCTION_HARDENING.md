# OT-DefRec CTF - Production Hardening Guide

## 🎯 Quick Wins Implemented (90 minutes)

### ✅ 1. True Role-Based Auth (JWT)

**File:** `web/backend/auth.py`

**Features:**
- JWT tokens with short TTL (60 min access, 7 day refresh)
- Three roles: `admin`, `judge`, `player`
- Emergency backdoor token (disable in production)
- Automatic token refresh
- Password hashing (SHA-256, upgrade to bcrypt recommended)

**Usage:**
```python
from auth import require_role, ROLE_ADMIN, ROLE_JUDGE

@app.route('/api/admin/submissions')
@require_role(ROLE_ADMIN, ROLE_JUDGE)
def get_submissions():
    # Only admin and judge can access
    pass
```

**Environment Variables:**
```bash
export FLASK_SECRET="your-secret-key-here"
export EMERGENCY_TOKEN="supersecretbackdoor"  # Optional, remove in prod
```

**API Changes:**
```bash
# Register (returns JWT)
POST /api/register
{
  "team_name": "Blue Team",
  "email": "team@example.com",
  "password": "SecurePass123"
}

# Response:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbG...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbG...",
  "expires_in": 3600,
  "token_type": "Bearer"
}

# Use token in requests:
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbG...

# Or query param (admin URLs):
GET /admin?token=<access_token>
```

### ✅ 2. Strict MIME Sniffing + YAML Depth Limits

**File:** `web/backend/security/enhanced_validator.py`

**Features:**
- Magic byte verification (YAML, JSON, CSV)
- YAML safety limits:
  - Max depth: 20 levels
  - Max nodes: 10,000
  - Max string length: 100KB
- JSON depth limit: 20 levels
- No compound archives allowed
- Executable permission check

**Validation Process:**
```python
from security.enhanced_validator import validate_upload_enhanced

result = validate_upload_enhanced(filepath, 'yaml')

if not result['valid']:
    # Delete file
    filepath.unlink()
    return jsonify({
        'error': 'File validation failed',
        'details': result['errors']
    }), 400
```

**Security Checks:**
1. File size limits (YAML: 5MB, JSON: 5MB, CSV: 10MB)
2. Magic bytes match declared type
3. Parse safety (no billion laughs, no bomb patterns)
4. Structure depth limits
5. No executable permissions

### ✅ 3. Rate Limiting (Token Bucket)

**File:** `web/backend/rate_limiter.py`

**Features:**
- Token bucket algorithm
- Per-team or per-IP limiting
- Configurable limits per endpoint type

**Default Limits:**
- Submissions: 10 per minute
- General API: 60 per second
- Login attempts: 5 per 5 minutes
- Downloads: 20 per minute

**Usage:**
```python
from rate_limiter import rate_limit_submit, rate_limit_login

@app.route('/api/submit/<challenge>', methods=['POST'])
@rate_limit_submit
@require_role(ROLE_PLAYER)
def submit_challenge(challenge):
    # Rate limited to 10/min per team
    pass

@app.route('/api/login', methods=['POST'])
@rate_limit_login
def login():
    # Rate limited to 5/5min per IP
    pass
```

**Response (when rate limited):**
```json
{
  "error": "Rate limit exceeded",
  "retry_after": 45,
  "limit_type": "submit",
  "message": "Please wait 45 seconds before retrying"
}
```

---

## 🔧 Medium Lifts (Implementation Ready)

### 1. Grader Plugin System

**Recommended Structure:**
```python
# web/backend/graders/plugin_base.py
class GraderPlugin:
    """Base class for all graders"""

    def __init__(self):
        self.name = "unknown"
        self.max_score = 200

    def grade(self, files: dict, context: dict) -> tuple:
        """
        Grade a submission

        Args:
            files: {"main": "path/to/file.yaml", "dr": "path/to/dr.yaml"}
            context: {"team_id": 1, "challenge": "p1"}

        Returns:
            (score: int, details: dict)
        """
        raise NotImplementedError
```

**Auto-discovery:**
```python
# In app.py
import importlib
from pathlib import Path

def load_graders():
    graders = {}
    grader_dir = Path(__file__).parent / 'graders'

    for file in grader_dir.glob('grade_*.py'):
        module_name = file.stem
        module = importlib.import_module(f'graders.{module_name}')

        if hasattr(module, 'grade'):
            challenge = module_name.replace('grade_', '')
            graders[challenge] = module.grade

    return graders

# Usage
GRADERS = load_graders()
score_data = GRADERS['p1'](str(filepath))
```

### 2. PostgreSQL + Alembic Migrations

**Dependencies:**
```bash
pip install psycopg2-binary alembic sqlalchemy
```

**Alembic Setup:**
```bash
cd web/backend
alembic init alembic

# Edit alembic.ini:
sqlalchemy.url = postgresql://user:pass@localhost/ctf_db

# Create first migration:
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

**SQLAlchemy Models:**
```python
# models.py
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

class Team(Base):
    __tablename__ = 'teams'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    email = Column(String)
    password_hash = Column(String, nullable=False)
    role = Column(String, default='player')
    created_at = Column(DateTime)
```

### 3. Background Jobs (RQ with Redis)

**Dependencies:**
```bash
pip install rq redis
```

**Setup:**
```python
# tasks.py
from rq import Queue
from redis import Redis

redis_conn = Redis()
q = Queue(connection=redis_conn)

def grade_submission_async(submission_id, filepath, challenge):
    """Background grading task"""
    from graders import GRADERS
    score_data = GRADERS[challenge](filepath)

    # Update database
    # ... update submission with score

    return score_data

# Enqueue job
job = q.enqueue(grade_submission_async, submission_id, filepath, challenge)
```

**Worker:**
```bash
# Start worker
rq worker --with-scheduler
```

**API Response:**
```json
{
  "success": true,
  "job_id": "abc123",
  "status": "queued",
  "message": "Grading in progress. Poll /api/submissions/<id> for results."
}
```

### 4. PCAP Ingestion (tshark)

**Dockerfile Addition:**
```dockerfile
# Install tshark
RUN apt-get update && apt-get install -y tshark
```

**PCAP Parser:**
```python
# pcap_parser.py
import subprocess
import csv
from pathlib import Path

def parse_pcap_to_flows(pcap_path: Path) -> Path:
    """Extract flows from PCAP using tshark"""

    output_path = pcap_path.with_suffix('.csv')

    cmd = [
        'tshark',
        '-r', str(pcap_path),
        '-T', 'fields',
        '-e', 'ip.src',
        '-e', 'ip.dst',
        '-e', '_ws.col.Protocol',
        '-e', 'tcp.dstport',
        '-e', 'udp.dstport',
        '-E', 'header=y',
        '-E', 'separator=,',
        '-E', 'quote=d'
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

    if result.returncode != 0:
        raise Exception(f"tshark failed: {result.stderr}")

    # Write normalized CSV
    with open(output_path, 'w') as f:
        f.write("src,dst,proto,port\n")
        for line in result.stdout.split('\n')[1:]:  # Skip header
            if line.strip():
                parts = line.split(',')
                src, dst, proto = parts[0], parts[1], parts[2]
                port = parts[3] if parts[3] else parts[4]  # TCP or UDP
                f.write(f"{src},{dst},{proto},{port}\n")

    return output_path
```

### 5. Observability Stack

**Prometheus Metrics:**
```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge, make_wsgi_app
from werkzeug.middleware.dispatcher import DispatcherMiddleware

# Metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'Request latency', ['endpoint'])
GRADING_TIME = Histogram('grading_duration_seconds', 'Grading time', ['challenge'])
ACTIVE_TEAMS = Gauge('active_teams_total', 'Number of active teams')
SUBMISSIONS_PENDING = Gauge('submissions_pending', 'Pending submissions')

# Middleware
@app.before_request
def start_timer():
    g.start_time = time.time()

@app.after_request
def record_metrics(response):
    if hasattr(g, 'start_time'):
        duration = time.time() - g.start_time
        REQUEST_LATENCY.labels(request.endpoint).observe(duration)
        REQUEST_COUNT.labels(request.method, request.endpoint, response.status_code).inc()

    return response

# Expose /metrics
app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {
    '/metrics': make_wsgi_app()
})
```

**Structured Logging:**
```python
# logging_config.py
import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }

        if hasattr(record, 'team_id'):
            log_data['team_id'] = record.team_id

        if hasattr(record, 'challenge'):
            log_data['challenge'] = record.challenge

        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)

# Setup
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
app.logger.addHandler(handler)
app.logger.setLevel(logging.INFO)
```

---

## 🔐 Security Hardening Checklist

### Immediate (Before First Event)

- [ ] Replace SHA-256 password hashing with bcrypt
  ```python
  import bcrypt
  password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
  verified = bcrypt.checkpw(password.encode(), password_hash)
  ```

- [ ] Set strong secrets in environment
  ```bash
  export FLASK_SECRET=$(python -c "import secrets; print(secrets.token_hex(32))")
  export EMERGENCY_TOKEN=""  # Disable backdoor
  ```

- [ ] Enable HTTPS/SSL
  ```nginx
  server {
      listen 443 ssl http2;
      ssl_certificate /etc/letsencrypt/live/ctf.example.com/fullchain.pem;
      ssl_certificate_key /etc/letsencrypt/live/ctf.example.com/privkey.pem;
      ssl_protocols TLSv1.2 TLSv1.3;
  }
  ```

- [ ] Add security headers
  ```python
  @app.after_request
  def set_security_headers(response):
      response.headers['X-Content-Type-Options'] = 'nosniff'
      response.headers['X-Frame-Options'] = 'DENY'
      response.headers['X-XSS-Protection'] = '1; mode=block'
      response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
      response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'"
      return response
  ```

- [ ] Configure CORS properly
  ```python
  from flask_cors import CORS

  CORS(app, resources={
      r"/api/*": {
          "origins": ["https://ctf.example.com"],
          "methods": ["GET", "POST"],
          "allow_headers": ["Content-Type", "Authorization"]
      }
  })
  ```

- [ ] Add CSRF protection for forms
  ```python
  from flask_wtf.csrf import CSRFProtect

  csrf = CSRFProtect(app)

  # Exempt API endpoints
  @csrf.exempt
  @app.route('/api/submit/<challenge>')
  def submit_challenge(challenge):
      pass
  ```

### Production Deployment

- [ ] Switch to PostgreSQL
- [ ] Add Redis for rate limiting and caching
- [ ] Deploy with Gunicorn + Nginx
- [ ] Enable centralized logging (ELK, Loki, or CloudWatch)
- [ ] Set up monitoring (Prometheus + Grafana)
- [ ] Configure automated backups
- [ ] Add error tracking (Sentry)
- [ ] Implement log rotation
- [ ] Set up health checks
- [ ] Configure auto-scaling (if using cloud)

---

## 📊 Updated Requirements

**Core Dependencies:**
```
Flask==3.0.0
Flask-CORS==4.0.0
Flask-SocketIO==5.3.5
python-socketio==5.10.0
PyYAML==6.0.1
Werkzeug==3.0.1
PyJWT==2.8.0           # NEW: JWT auth
bcrypt==4.1.0          # NEW: Password hashing
```

**Optional (Production):**
```
psycopg2-binary==2.9.9  # PostgreSQL
alembic==1.12.1         # Migrations
sqlalchemy==2.0.23      # ORM
redis==5.0.1            # Caching/queue
rq==1.15.1              # Background jobs
prometheus-client==0.19.0  # Metrics
sentry-sdk[flask]==1.39.1  # Error tracking
gunicorn==21.2.0        # Production server
```

---

## 🚀 Production Deployment

### Docker Compose (Enhanced)

```yaml
version: '3.8'

services:
  backend:
    build: ./web/backend
    environment:
      - FLASK_SECRET=${FLASK_SECRET}
      - DATABASE_URL=postgresql://ctf:${DB_PASSWORD}@postgres:5432/ctf_db
      - REDIS_URL=redis://redis:6379/0
      - EMERGENCY_TOKEN=  # Disabled
    ports:
      - "5000:5000"
    depends_on:
      - postgres
      - redis
    volumes:
      - ./uploads:/app/uploads

  worker:
    build: ./web/backend
    command: rq worker --with-scheduler
    environment:
      - DATABASE_URL=postgresql://ctf:${DB_PASSWORD}@postgres:5432/ctf_db
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:15
    environment:
      - POSTGRES_USER=ctf
      - POSTGRES_PASSWORD=${DB_PASSWORD}
      - POSTGRES_DB=ctf_db
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

### Gunicorn Production Config

```python
# gunicorn.conf.py
bind = "0.0.0.0:5000"
workers = 4
worker_class = "eventlet"
worker_connections = 1000
timeout = 30
keepalive = 2

# Logging
accesslog = "/var/log/gunicorn/access.log"
errorlog = "/var/log/gunicorn/error.log"
loglevel = "info"

# Security
limit_request_line = 4094
limit_request_fields = 100
limit_request_field_size = 8190
```

---

## 📈 Performance Benchmarks

**Target Metrics (Per Server):**
- Request latency (p50): < 100ms
- Request latency (p99): < 500ms
- Grading time (simple): < 2s
- Grading time (complex): < 10s
- Concurrent teams supported: 100+
- Submissions per minute: 1000+

**Load Testing:**
```bash
# Install locust
pip install locust

# Run load test
locust -f load_test.py --host http://localhost:5000
```

---

## 🎯 Next Steps

1. **Immediate (Today):**
   - Update `app.py` to integrate auth, rate limiting, enhanced validation
   - Update `requirements.txt` with new dependencies
   - Test JWT auth flow
   - Test rate limiting

2. **This Week:**
   - Migrate to PostgreSQL
   - Add background job queue
   - Implement grader plugin system
   - Add Prometheus metrics

3. **Before Event:**
   - Full security audit
   - Load testing
   - Backup/restore testing
   - Deploy to staging environment
   - Create runbooks

---

**Status:** Production hardening modules complete, integration pending
**Version:** 3.0.0
**Last Updated:** 2025-10-21
