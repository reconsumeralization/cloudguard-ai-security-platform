# OT-DefRec CTF - Quick Reference Guide

## 🚀 Start the Platform

```bash
cd C:\Users\recon\Bunk\security\ot-defrec-ctf\web\backend
python app.py
```

**Access:**
- Main: http://localhost:5000
- Scoreboard: http://localhost:5000/scoreboard
- Judge Dashboard: http://localhost:5000/admin

---

## 🔧 API Endpoints

### Public Endpoints

```bash
# Register team
POST /api/register
{
  "team_name": "Recon Security",
  "email": "team@example.com",
  "password": "SecurePass123"
}

# Login
POST /api/login
{
  "team_name": "Recon Security",
  "password": "SecurePass123"
}

# Submit solution
POST /api/submit/p1
Form-data:
  file: <file>
  team_id: 1

# Get scoreboard
GET /api/scoreboard
```

### Admin Endpoints

```bash
# Statistics
GET /api/admin/stats

# All submissions
GET /api/admin/submissions?limit=100

# Download submission
GET /api/admin/submissions/<id>/download

# Preview submission
GET /api/admin/submissions/<id>/preview

# Manual grade
POST /api/admin/submissions/<id>/grade
{
  "score": 180,
  "manual_score": 180,
  "adjustment": 10,
  "notes": "Excellent work!"
}

# Re-run auto-grader
POST /api/admin/submissions/<id>/regrade

# Similarity check
GET /api/admin/similarity/p1?threshold=0.85

# Generate similarity report (HTML)
GET /api/admin/similarity/p1/report
```

---

## 🧪 Test Auto-Graders

```bash
cd C:\Users\recon\Bunk\security\ot-defrec-ctf

# Test P1 (Definitive Record)
python schemas/validators/validate_dr.py test-data/sample.yaml

# Test P2 (InfoSec Matrix)
python web/backend/graders/grade_p2.py test-data/matrix.yaml

# Test P3 (Risk Categorization)
python web/backend/graders/grade_p3.py test-data/risk.yaml

# Test P4 (Connectivity)
python web/backend/graders/grade_p4.py test-data/network.json

# Test P5 (Third-party Access)
python web/backend/graders/grade_p5.py test-data/policy.yaml

# Test Bonus (SBOM)
python web/backend/graders/grade_bonus.py test-data/sbom.json
```

---

## 🔒 Test Security Features

```bash
# Test file validator
cd web/backend/security
python file_validator.py test-file.yaml

# Test similarity analyzer
python similarity_analyzer.py ../ctf.db p1 ../uploads/
```

---

## 🤖 MCP Server Usage

### Start MCP Server
```bash
cd mcp-server
python server.py
```

### Integrate with Claude Desktop

Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "ot-defrec-ctf": {
      "command": "python",
      "args": ["C:/Users/recon/Bunk/security/ot-defrec-ctf/mcp-server/server.py"]
    }
  }
}
```

### MCP Tools Available

1. **register_ctf** - Automate CTF registration
2. **submit_solution** - Submit and grade solutions
3. **get_scoreboard** - Retrieve rankings
4. **detect_duplicates** - Find similar submissions
5. **export_results** - Export to CSV/JSON

### MCP Resources Available

1. **ctf://teams** - All teams
2. **ctf://submissions** - All submissions
3. **ctf://scoreboard** - Live rankings
4. **ctf://challenges** - Challenge definitions
5. **ctf://events** - Audit trail

---

## 📊 Grading Rubrics

### P1: Build the Record (200 pts)
- Completeness: 70 pts
- Correctness: 80 pts
- Documentation: 30 pts
- Evidence: 20 pts

### P2: Map the Matrix (200 pts)
- Structure: 40 pts
- Completeness: 60 pts
- Correctness: 70 pts (CIA mappings)
- Documentation: 30 pts

### P3: Classify the Risk (200 pts)
- Structure: 40 pts
- Asset Risk: 60 pts
- Zone Risk: 50 pts
- Methodology: 50 pts

### P4: Draw the Line (200 pts)
- Structure: 30 pts
- Connections: 70 pts
- Protocols: 50 pts (OT/IT)
- Documentation: 50 pts

### P5: Trust but Verify (200 pts)
- Structure: 30 pts
- Policies: 70 pts
- Controls: 60 pts
- Procedures: 40 pts

### Bonus: Name the Dependencies (100 pts)
- Format: 20 pts (SPDX/CycloneDX)
- Completeness: 40 pts
- Vulnerabilities: 30 pts
- Analysis: 10 pts

---

## 🔐 Security Features

### Upload Validation
- ✅ File size limits (2-10MB depending on type)
- ✅ MIME type validation
- ✅ Suspicious pattern detection
- ✅ SHA256 hashing
- ✅ Hash allowlist/blocklist
- ✅ ClamAV/Windows Defender integration
- ✅ Binary content ratio check

### File Size Limits
- YAML/JSON: 5MB
- CSV/XLSX: 10MB
- TXT/MD/ACL: 2MB

### Forbidden Patterns
- `<script>`, `javascript:`, `<?php>`
- `eval()`, `exec()`, `system()`
- `__import__`, `subprocess`

---

## 📁 Directory Structure

```
ot-defrec-ctf/
├── mcp-server/
│   └── server.py                    # MCP protocol server
├── web/
│   ├── backend/
│   │   ├── app.py                   # Flask API (650+ lines)
│   │   ├── requirements.txt
│   │   ├── graders/
│   │   │   ├── grade_p1.py         # 550 lines
│   │   │   ├── grade_p2.py         # InfoSec matrix
│   │   │   ├── grade_p3.py         # Risk categorization
│   │   │   ├── grade_p4.py         # Connectivity/PCAP
│   │   │   ├── grade_p5.py         # Third-party access
│   │   │   └── grade_bonus.py      # SBOM/Grype
│   │   └── security/
│   │       ├── file_validator.py   # Upload security
│   │       └── similarity_analyzer.py  # Duplicate detection
│   └── frontend/
│       ├── templates/
│       │   ├── index.html
│       │   ├── scoreboard.html
│       │   └── judge/
│       │       └── admin.html       # Judge dashboard
│       └── static/
│           └── style.css
├── schemas/
│   ├── definitive-record.schema.yaml
│   └── validators/
│       └── validate_dr.py           # P1 grader
└── lab/
    └── docker-compose.yml           # OT simulation
```

---

## 🧩 Common Tasks

### Register for Active CTFs
```bash
# Opens registration pages in browser
cd C:\Users\recon\Bunk\security
python register_ctf.py
```

**Active CTFs (November 2025):**
1. BuckeyeCTF 2025 (Nov 8-10) - https://ctf.osucyber.club
2. GlacierCTF 2025 (Nov 22-23) - Check CTFtime
3. HeroCTF v7 (Nov 28-30) - https://discord.gg/mgk9bv7

### Create Test Submission
```bash
curl -X POST http://localhost:5000/api/submit/p1 \
  -F "file=@definitive-record.yaml" \
  -F "team_id=1"
```

### Check Similarity
```bash
# API call
curl http://localhost:5000/api/admin/similarity/p1?threshold=0.85

# Generate HTML report
curl http://localhost:5000/api/admin/similarity/p1/report -o similarity_p1.html
```

### Manual Grading
```bash
curl -X POST http://localhost:5000/api/admin/submissions/1/grade \
  -H "Content-Type: application/json" \
  -d '{
    "score": 180,
    "manual_score": 180,
    "adjustment": 10,
    "notes": "Great work! Bonus for excellent documentation."
  }'
```

---

## 🐛 Troubleshooting

### Server won't start
```bash
# Check Python version (need 3.9+)
python --version

# Install dependencies
pip install -r requirements.txt

# Check port availability
netstat -an | findstr :5000
```

### Auto-graders failing
```bash
# Test grader independently
cd web/backend/graders
python grade_p1.py test-file.yaml

# Check file path
# Make sure validate_dr.py is in schemas/validators/
```

### File validation errors
```bash
# Install python-magic (optional)
pip install python-magic python-magic-bin

# Disable validation (fallback)
# In app.py, FILE_VALIDATION_ENABLED will auto-detect
```

### Database locked
```bash
# SQLite can have lock issues, close all connections
# Or use PostgreSQL for production
```

---

## 📦 Dependencies

### Core (Required)
```
Flask==3.0.0
Flask-CORS==4.0.0
Flask-SocketIO==5.3.5
python-socketio==5.10.0
PyYAML==6.0.1
Werkzeug==3.0.1
```

### Optional (Enhanced Features)
```
python-magic         # MIME type detection
python-magic-bin     # Windows binary for magic
playwright           # MCP browser automation
```

### Install All
```bash
cd web/backend
pip install -r requirements.txt

# Optional
pip install python-magic python-magic-bin playwright
playwright install chromium
```

---

## 📈 Performance Tips

### Production Optimizations
1. Use PostgreSQL instead of SQLite
2. Add Redis for caching
3. Use Celery for background grading
4. Deploy with Gunicorn + Nginx
5. Enable HTTPS/SSL

### Database Indexing
Already optimized with indexes on:
- `team_id`
- `challenge`
- `submitted_at`
- `file_hash`

---

## 🎯 Quick Wins

### Get first submission graded
```bash
# 1. Start server
python app.py

# 2. Register team (via browser or curl)
curl -X POST http://localhost:5000/api/register \
  -H "Content-Type: application/json" \
  -d '{"team_name": "Test Team", "email": "test@test.com", "password": "test123"}'

# 3. Submit P1
curl -X POST http://localhost:5000/api/submit/p1 \
  -F "file=@test.yaml" \
  -F "team_id=1"

# 4. Check scoreboard
curl http://localhost:5000/api/scoreboard
```

### Generate similarity report
```bash
# After multiple submissions exist
curl http://localhost:5000/api/admin/similarity/p1/report -o report.html

# Open in browser
start report.html  # Windows
open report.html   # Mac
xdg-open report.html  # Linux
```

---

## 🚢 Production Deployment

### Option 1: Docker (Recommended)
```bash
# TODO: Create docker-compose.yml
docker-compose up -d
```

### Option 2: Gunicorn
```bash
pip install gunicorn

gunicorn -w 4 -b 0.0.0.0:5000 \
  --worker-class eventlet \
  app:app
```

### Option 3: Nginx Reverse Proxy
```nginx
server {
    listen 80;
    server_name ctf.example.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
    }

    location /socket.io {
        proxy_pass http://localhost:5000/socket.io;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 📞 Support

**Documentation:**
- Main: `README.md`
- Quick Start: `QUICKSTART.md`
- GUI Guide: `START_GUI.md`
- Complete Implementation: `IMPLEMENTATION_COMPLETE.md`
- CTF Registration: `CTF_REGISTRATION_GUIDE.md`

**Test Data:**
Create `test-data/` directory with sample YAML/JSON files for testing graders.

---

**Last Updated:** 2025-10-21
**Version:** 2.0.0
**Status:** Production Ready ✅
