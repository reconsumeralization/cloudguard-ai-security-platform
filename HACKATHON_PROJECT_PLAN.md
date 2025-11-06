# AI Accelerate Hackathon - Project Plan
## "CTF Intelligence Hub" - Fivetran Challenge Submission

**Hackathon**: AI Accelerate (Google Cloud + Fivetran)
**Challenge**: Fivetran Challenge
**Prize Pool**: $25,000 (1st: $12,500 | 2nd: $7,500 | 3rd: $5,000)

---

## 🎯 Project Overview

**Title**: CTF Intelligence Hub - AI-Powered CTF Challenge Analysis Platform

**Tagline**: "Transform CTF challenges into actionable intelligence using automated data pipelines and AI-powered analysis"

**Problem**: CTF teams waste hours manually analyzing challenges, searching for patterns, and managing solved flags across competitions.

**Solution**: Automated data pipeline that ingests CTF challenges, analyzes patterns using AI, and provides intelligent solving recommendations.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Data Sources (CTF Challenges)                          │
│  ├─ Local ot-defrec-ctf platform                        │
│  ├─ CTFtime.org API                                     │
│  ├─ Downloaded challenge files (/downloads)             │
│  └─ HackTheBox / TryHackMe (via scrapers)              │
└────────────┬────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────┐
│  Fivetran Custom Connector (Python SDK)                 │
│  ├─ Connector: CTF Challenge Ingestion                  │
│  ├─ Features:                                            │
│  │   - File hash deduplication (cache_manager.py)       │
│  │   - Metadata extraction (category, difficulty)       │
│  │   - Flag finding automation                          │
│  │   - Challenge file parsing                           │
│  └─ Schema: challenges, flags, solvers, statistics      │
└────────────┬────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────┐
│  Google Cloud BigQuery (Data Warehouse)                 │
│  ├─ Dataset: ctf_intelligence                           │
│  ├─ Tables:                                              │
│  │   - challenges (id, title, category, difficulty)     │
│  │   - flags (flag_text, challenge_id, found_at)        │
│  │   - file_hashes (sha256, file_path, scan_results)    │
│  │   - solver_stats (team, success_rate, avg_time)      │
│  │   - challenge_patterns (pattern_type, frequency)     │
│  └─ Analytics: Pattern analysis, difficulty scoring     │
└────────────┬────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────┐
│  Vertex AI + Gemini (AI Layer)                          │
│  ├─ Gemini Pro: Conversational CTF Assistant            │
│  │   - "What's the best approach for crypto challenges?"│
│  │   - "Show me similar challenges I've solved"         │
│  │   - "Predict difficulty of this new challenge"       │
│  ├─ Vertex AI Pipelines:                                 │
│  │   - Challenge categorization                         │
│  │   - Difficulty prediction model                      │
│  │   - Pattern recognition                              │
│  └─ Vector Search:                                       │
│      - Semantic search for similar challenges           │
│      - Solution methodology matching                    │
└────────────┬────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────┐
│  Frontend Application (Cloud Run)                       │
│  ├─ Tech: Flask + React                                 │
│  ├─ Features:                                            │
│  │   - Conversational AI assistant                      │
│  │   - Challenge dashboard                              │
│  │   - Real-time flag submission                        │
│  │   - Performance analytics                            │
│  │   - Team collaboration                               │
│  └─ Deployment: Google Cloud Run (serverless)           │
└─────────────────────────────────────────────────────────┘
```

---

## 📋 Google Cloud Services Used

### Required Services (Free Tier Available):

1. **BigQuery**
   - Data warehouse for CTF challenge data
   - SLA: 99.99% monthly uptime
   - Free tier: 1 TB queries/month, 10 GB storage

2. **Vertex AI**
   - Gemini Pro API for conversational interface
   - Custom models for difficulty prediction
   - SLA: 99.9% monthly uptime
   - Pricing: Pay-per-request

3. **Cloud Run**
   - Serverless deployment for web app
   - Auto-scaling based on demand
   - SLA: 99.95% monthly uptime
   - Free tier: 2 million requests/month

4. **Cloud Storage**
   - Store challenge files, datasets
   - SLA: 99.95% monthly uptime
   - Free tier: 5 GB standard storage

5. **Cloud Functions** (Optional)
   - Serverless data processing
   - Trigger on new file uploads
   - Free tier: 2 million invocations/month

6. **Secret Manager**
   - Store API keys (Fivetran, CTF APIs)
   - SLA: 99.95% monthly uptime

---

## 🔧 Technical Implementation

### Phase 1: Fivetran Custom Connector (Day 1-2)

**File**: `fivetran_ctf_connector.py`

```python
#!/usr/bin/env python3
"""
Fivetran Custom Connector for CTF Challenge Ingestion
Uses Fivetran Connector SDK
"""

import fivetran_connector_sdk as sdk
from pathlib import Path
import hashlib
import json
from datetime import datetime

# Leverage your existing cache_manager!
from flag_finders.cache_manager import CacheManager

class CTFConnector:
    """Custom Fivetran connector for CTF data"""

    def __init__(self):
        self.cache = CacheManager()
        self.source_dir = Path("/downloads")

    def schema(self) -> sdk.SchemaResponse:
        """Define BigQuery schema"""
        return sdk.SchemaResponse(
            schema={
                "challenges": {
                    "primary_key": ["challenge_id"],
                    "columns": {
                        "challenge_id": sdk.Column.string(),
                        "title": sdk.Column.string(),
                        "category": sdk.Column.string(),
                        "difficulty": sdk.Column.string(),
                        "points": sdk.Column.int(),
                        "description": sdk.Column.string(),
                        "created_at": sdk.Column.utc_date_time(),
                    }
                },
                "flags": {
                    "primary_key": ["flag_id"],
                    "columns": {
                        "flag_id": sdk.Column.string(),
                        "challenge_id": sdk.Column.string(),
                        "flag_text": sdk.Column.string(),
                        "confidence": sdk.Column.decimal(),
                        "finder_name": sdk.Column.string(),
                        "found_at": sdk.Column.utc_date_time(),
                    }
                },
                "file_hashes": {
                    "primary_key": ["file_hash"],
                    "columns": {
                        "file_hash": sdk.Column.string(),
                        "file_path": sdk.Column.string(),
                        "file_size": sdk.Column.int(),
                        "scan_time": sdk.Column.decimal(),
                        "flags_count": sdk.Column.int(),
                        "cached": sdk.Column.boolean(),
                    }
                }
            }
        )

    def update(self, configuration: dict, state: dict) -> sdk.UpdateResponse:
        """Sync CTF data to BigQuery"""
        # Use your automation system to find flags
        from flag_finders.automation_cli import AutomationCLI

        # Process new challenges
        for challenge_file in self.source_dir.glob("*.zip"):
            # Check cache (your existing system!)
            file_hash = self.cache.get_file_hash(challenge_file.read_bytes())

            if file_hash in self.cache.cache:
                # Use cached results
                cached_entry = self.cache.cache[file_hash]
                yield sdk.UpsertOp("file_hashes", {
                    "file_hash": file_hash,
                    "cached": True,
                    # ... more fields
                })
            else:
                # Scan new file
                # ... scanning logic using your flag finders
                pass

        return sdk.UpdateResponse(state={}, has_more=False)


# Fivetran SDK entry points
def schema(configuration: dict):
    connector = CTFConnector()
    return connector.schema()

def update(configuration: dict, state: dict):
    connector = CTFConnector()
    return connector.update(configuration, state)
```

**Key Features**:
- ✅ Leverages your existing `cache_manager.py` for deduplication
- ✅ Uses your `automation_cli` for flag finding
- ✅ Fivetran handles infrastructure, scaling, retries
- ✅ You just write the data extraction logic

### Phase 2: BigQuery Setup (Day 2)

**SQL Schema**:
```sql
-- Create dataset
CREATE SCHEMA ctf_intelligence;

-- Challenges table
CREATE TABLE ctf_intelligence.challenges (
  challenge_id STRING NOT NULL,
  title STRING,
  category STRING,
  difficulty STRING,
  points INT64,
  description STRING,
  file_hash STRING,
  created_at TIMESTAMP,
  PRIMARY KEY (challenge_id) NOT ENFORCED
);

-- Flags table
CREATE TABLE ctf_intelligence.flags (
  flag_id STRING NOT NULL,
  challenge_id STRING,
  flag_text STRING,
  confidence FLOAT64,
  finder_name STRING,
  found_at TIMESTAMP,
  PRIMARY KEY (flag_id) NOT ENFORCED
);

-- File hashes (deduplication from cache_manager.py)
CREATE TABLE ctf_intelligence.file_hashes (
  file_hash STRING NOT NULL,
  file_path STRING,
  file_size INT64,
  scan_time FLOAT64,
  flags_count INT64,
  cached BOOLEAN,
  timestamp TIMESTAMP,
  PRIMARY KEY (file_hash) NOT ENFORCED
);

-- Analytics view: Challenge difficulty analysis
CREATE VIEW ctf_intelligence.difficulty_analysis AS
SELECT
  category,
  difficulty,
  COUNT(*) as total_challenges,
  AVG(points) as avg_points,
  AVG(scan_time) as avg_solve_time
FROM ctf_intelligence.challenges c
JOIN ctf_intelligence.file_hashes f ON c.file_hash = f.file_hash
GROUP BY category, difficulty;
```

### Phase 3: Vertex AI Integration (Day 3)

**File**: `vertex_ai_assistant.py`

```python
#!/usr/bin/env python3
"""
Vertex AI + Gemini CTF Assistant
"""

import vertexai
from vertexai.preview.generative_models import GenerativeModel
from google.cloud import bigquery

class CTFAssistant:
    """AI-powered CTF assistant using Gemini"""

    def __init__(self, project_id: str):
        vertexai.init(project=project_id, location="us-central1")
        self.model = GenerativeModel("gemini-pro")
        self.bq_client = bigquery.Client()

    def ask(self, question: str) -> str:
        """Ask the AI assistant a question"""
        # Get relevant context from BigQuery
        context = self._get_context(question)

        # Build prompt
        prompt = f"""You are a CTF (Capture The Flag) security expert assistant.

Context from our CTF challenge database:
{context}

User question: {question}

Provide a detailed, actionable response based on our historical CTF data and general CTF solving techniques."""

        response = self.model.generate_content(prompt)
        return response.text

    def _get_context(self, question: str) -> str:
        """Retrieve relevant context from BigQuery"""
        # Analyze question for keywords
        if "crypto" in question.lower():
            query = """
            SELECT title, description, difficulty
            FROM ctf_intelligence.challenges
            WHERE category = 'Cryptography'
            ORDER BY points DESC
            LIMIT 5
            """
        elif "web" in question.lower():
            query = """
            SELECT title, description, difficulty
            FROM ctf_intelligence.challenges
            WHERE category = 'Web'
            ORDER BY points DESC
            LIMIT 5
            """
        else:
            # Generic recent challenges
            query = """
            SELECT title, category, difficulty, points
            FROM ctf_intelligence.challenges
            ORDER BY created_at DESC
            LIMIT 10
            """

        results = self.bq_client.query(query).to_dataframe()
        return results.to_string()

    def predict_difficulty(self, challenge_description: str) -> dict:
        """Predict challenge difficulty using AI"""
        prompt = f"""Based on this CTF challenge description, predict the difficulty level and category:

Description: {challenge_description}

Respond in JSON format:
{{
  "difficulty": "easy|medium|hard|expert",
  "category": "web|crypto|reverse|pwn|forensics|misc",
  "estimated_points": <number>,
  "recommended_approach": "<brief strategy>",
  "confidence": <0.0-1.0>
}}"""

        response = self.model.generate_content(prompt)
        return response.text


# Example usage
if __name__ == "__main__":
    assistant = CTFAssistant(project_id="your-gcp-project")

    # Conversational queries
    print(assistant.ask("What's the best approach for web exploitation challenges?"))
    print(assistant.ask("Show me crypto challenges similar to RSA factorization"))

    # Difficulty prediction
    result = assistant.predict_difficulty("Binary with custom encryption scheme")
    print(result)
```

### Phase 4: Web Application (Day 4)

**File**: `app.py` (Flask + Cloud Run)

```python
#!/usr/bin/env python3
"""
CTF Intelligence Hub - Web Application
Deploy to Google Cloud Run
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from vertex_ai_assistant import CTFAssistant
from google.cloud import bigquery
import os

app = Flask(__name__)
CORS(app)

# Initialize services
assistant = CTFAssistant(project_id=os.getenv("GCP_PROJECT_ID"))
bq_client = bigquery.Client()

@app.route("/")
def index():
    """Dashboard homepage"""
    return render_template("dashboard.html")

@app.route("/api/ask", methods=["POST"])
def ask_assistant():
    """Ask the AI assistant"""
    data = request.json
    question = data.get("question", "")

    response = assistant.ask(question)

    return jsonify({
        "answer": response,
        "timestamp": datetime.now().isoformat()
    })

@app.route("/api/challenges", methods=["GET"])
def get_challenges():
    """Get recent challenges"""
    query = """
    SELECT *
    FROM ctf_intelligence.challenges
    ORDER BY created_at DESC
    LIMIT 50
    """

    results = bq_client.query(query).to_dataframe()
    return jsonify(results.to_dict(orient="records"))

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Get platform statistics"""
    query = """
    SELECT
      COUNT(DISTINCT challenge_id) as total_challenges,
      COUNT(DISTINCT flag_id) as total_flags,
      COUNT(DISTINCT category) as categories,
      AVG(scan_time) as avg_scan_time
    FROM ctf_intelligence.challenges c
    LEFT JOIN ctf_intelligence.flags f ON c.challenge_id = f.challenge_id
    LEFT JOIN ctf_intelligence.file_hashes h ON c.file_hash = h.file_hash
    """

    results = bq_client.query(query).to_dataframe()
    return jsonify(results.to_dict(orient="records")[0])

@app.route("/api/predict", methods=["POST"])
def predict_difficulty():
    """Predict challenge difficulty"""
    data = request.json
    description = data.get("description", "")

    prediction = assistant.predict_difficulty(description)

    return jsonify(prediction)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
```

**Dockerfile** (for Cloud Run):
```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 app:app
```

**Deploy to Cloud Run**:
```bash
gcloud run deploy ctf-intelligence-hub \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

---

## 📊 Demo Scenarios

### Scenario 1: Conversational Assistant

**User**: "What's the best way to approach binary exploitation challenges?"

**AI Response**:
```
Based on our database of 147 pwn challenges:

1. Start with checksec to identify protections (NX, PIE, RELRO)
2. For 73% of our solved challenges, the vulnerability was buffer overflow
3. Recommended tools: pwntools, gdb with pwndbg, ROPgadget
4. Average solve time: 2.3 hours for medium difficulty

Similar challenges you've solved:
- Challenge #42: "Stack Overflow Basics" (Easy, 100pts)
- Challenge #89: "Return to Libc" (Medium, 300pts)

Would you like me to show you the solution patterns for these?
```

### Scenario 2: Challenge Upload & Analysis

**User**: Uploads `mystery_challenge.zip`

**System**:
1. Fivetran connector ingests file
2. Cache check (SHA256 hash)
3. If new: Flag finders scan automatically
4. Results loaded to BigQuery
5. AI predicts:
   - Category: Reverse Engineering
   - Difficulty: Hard
   - Estimated points: 500
   - Recommended approach: "Use Ghidra for decompilation, look for custom encoding scheme"

### Scenario 3: Team Performance Analytics

**Dashboard shows**:
- Cache hit rate: 42% (2.3 hours saved)
- Flags found automatically: 89/150 challenges (59%)
- Best performing finder: RegexStandardFinder (85% success)
- Top category: Web Exploitation (45 challenges)

---

## 🎥 Demo Video Script (3 minutes)

**[0:00-0:30] Hook & Problem**
- "CTF teams waste hours on repetitive tasks"
- Show cluttered downloads folder, manual flag searching
- "What if AI could do the heavy lifting?"

**[0:30-1:00] Solution Overview**
- Show architecture diagram
- "Automated data pipeline from challenges to insights"
- Highlight Fivetran + Google Cloud + AI

**[1:00-2:00] Live Demo**
- Upload challenge file
- Watch automatic processing
- Ask AI: "How should I solve this?"
- Show intelligent recommendations
- Display analytics dashboard

**[2:00-2:45] Technical Highlights**
- Show Fivetran connector code
- BigQuery schema
- Vertex AI integration
- Cache efficiency (your cache_manager!)

**[2:45-3:00] Impact & CTA**
- "42% cache hit rate = 2.3 hours saved"
- "AI-powered recommendations in seconds"
- "Try it: [demo-url]"
- "Open source: [github-repo]"

---

## 📦 Deliverables Checklist

### Required Submissions:

- [ ] **GitHub Repository** (Public, Open Source License)
  - [ ] Source code
  - [ ] README with setup instructions
  - [ ] Architecture diagram
  - [ ] API documentation

- [ ] **Hosted Demo** (Google Cloud Run)
  - [ ] Public URL for judges
  - [ ] Working conversational interface
  - [ ] Sample data loaded

- [ ] **Demo Video** (3 min, YouTube/Vimeo)
  - [ ] Clear problem statement
  - [ ] Live demo of features
  - [ ] Technical explanation
  - [ ] Impact metrics

- [ ] **Devpost Submission**
  - [ ] Project description
  - [ ] Challenge selection: Fivetran
  - [ ] Links to repo, demo, video
  - [ ] Screenshots

---

## 💰 Budget (Google Cloud Free Tier)

All services fit within Google Cloud free tier for hackathon:

| Service | Free Tier | Estimated Usage |
|---------|-----------|-----------------|
| BigQuery | 1 TB queries/month | ~10 GB (well under) |
| Vertex AI (Gemini) | Pay-per-request | ~$5 for demo |
| Cloud Run | 2M requests/month | <1000 requests |
| Cloud Storage | 5 GB | ~2 GB challenge files |
| **Total** | **~$5-10** | **Hackathon budget** |

---

## 🏆 Winning Strategy

### Technical Excellence (40%)
- ✅ Clean, production-ready code
- ✅ Proper error handling
- ✅ Security best practices
- ✅ Performance optimization (cache!)

### Innovation (30%)
- ✅ Novel use of AI for CTF analysis
- ✅ Intelligent caching system
- ✅ Conversational interface

### Business Value (20%)
- ✅ Solves real problem for CTF teams
- ✅ Clear ROI (time saved)
- ✅ Scalable architecture

### Presentation (10%)
- ✅ Compelling demo video
- ✅ Clear documentation
- ✅ Professional polish

---

## 🚀 Next Steps (This Weekend)

### Saturday (Day 1-2):
1. ✅ Set up Google Cloud project
2. ✅ Build Fivetran connector
3. ✅ Create BigQuery schema
4. ✅ Load sample CTF data

### Sunday (Day 3-4):
1. ✅ Integrate Vertex AI/Gemini
2. ✅ Build web application
3. ✅ Deploy to Cloud Run
4. ✅ Record demo video

### Monday (Final day):
1. ✅ Polish documentation
2. ✅ Submit to Devpost
3. ✅ Test all links
4. ✅ Final review

---

## 📞 Support & Resources

- **Fivetran Connector SDK**: https://fivetran.com/docs/connectors/connector-sdk
- **Google Cloud Vertex AI**: https://cloud.google.com/vertex-ai/docs
- **BigQuery**: https://cloud.google.com/bigquery/docs
- **Cloud Run**: https://cloud.google.com/run/docs

**Your Existing Assets**:
- ✅ cache_manager.py (deduplication system)
- ✅ automation_cli.py (flag finding automation)
- ✅ ot-defrec-ctf platform (sample CTF data)
- ✅ 12+ flag finders (intelligence data)

---

**Ready to build the winning submission?** 🏆

Let me know if you want me to:
1. Generate the complete Fivetran connector code
2. Create the BigQuery schema and queries
3. Build the Vertex AI integration
4. Write the demo video script
5. All of the above!
