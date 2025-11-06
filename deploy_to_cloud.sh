#!/bin/bash
# CloudGuard AI - Google Cloud Run Deployment Script
# Automated deployment for hackathon submission

set -e  # Exit on any error

echo "[DEPLOY] CloudGuard AI - Google Cloud Run Deployment"
echo "================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."

    if ! command -v gcloud &> /dev/null; then
        print_error "gcloud CLI not found. Install from: https://cloud.google.com/sdk/docs/install"
        exit 1
    fi

    if ! command -v docker &> /dev/null; then
        print_error "Docker not found. Install Docker first."
        exit 1
    fi

    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found. Install Python 3.10+"
        exit 1
    fi

    print_success "All prerequisites found"
}

# Authenticate with Google Cloud
authenticate_gcloud() {
    print_status "Authenticating with Google Cloud..."

    if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
        print_warning "Not authenticated with gcloud. Please run:"
        echo "    gcloud auth login"
        echo "    gcloud config set project YOUR_PROJECT_ID"
        exit 1
    fi

    PROJECT_ID=$(gcloud config get-value project)
    print_success "Authenticated with project: $PROJECT_ID"
}

# Enable required APIs
enable_apis() {
    print_status "Enabling required Google Cloud APIs..."

    local apis=(
        "run.googleapis.com"
        "aiplatform.googleapis.com"
        "bigquery.googleapis.com"
        "cloudbuild.googleapis.com"
    )

    for api in "${apis[@]}"; do
        print_status "Enabling $api..."
        gcloud services enable $api
    done

    print_success "All APIs enabled"
}

# Create service account for deployment
create_service_account() {
    print_status "Setting up service account..."

    local service_account="cloudguard-ai-deploy"
    local service_account_email="$service_account@$PROJECT_ID.iam.gserviceaccount.com"

    # Check if service account exists
    if ! gcloud iam service-accounts describe $service_account_email &>/dev/null; then
        print_status "Creating service account: $service_account"
        gcloud iam service-accounts create $service_account \
            --description="CloudGuard AI deployment service account" \
            --display-name="CloudGuard AI Deploy"
    fi

    # Grant necessary roles
    print_status "Granting roles to service account..."
    local roles=(
        "roles/aiplatform.user"
        "roles/bigquery.user"
        "roles/cloudtranslate.user"
        "roles/run.admin"
        "roles/storage.admin"
    )

    for role in "${roles[@]}"; do
        gcloud projects add-iam-policy-binding $PROJECT_ID \
            --member="serviceAccount:$service_account_email" \
            --role="$role" --quiet
    done

    print_success "Service account configured"
}

# Create Dockerfile for deployment
create_dockerfile() {
    print_status "Creating Dockerfile for deployment..."

    cat > Dockerfile << 'EOF'
# CloudGuard AI - Production Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY web/backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Set environment variables
ENV PYTHONPATH=/app
ENV PORT=8080

# Create non-root user
RUN useradd --create-home --shell /bin/bash app
USER app

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Run the application
CMD ["python", "web/backend/app.py"]
EOF

    print_success "Dockerfile created"
}

# Create requirements.txt for deployment
create_requirements() {
    print_status "Creating requirements.txt..."

    cat > requirements.txt << 'EOF'
# Core dependencies
fastapi==0.104.1
uvicorn==0.24.0
python-multipart==0.0.6

# Google Cloud
google-cloud-aiplatform==1.35.0
google-cloud-bigquery==3.13.0
google-cloud-run==0.10.1

# Elastic
elasticsearch==8.11.0

# AI/ML
google-generativeai==0.3.2
transformers==4.35.0

# Security
cryptography==41.0.5
PyJWT==2.8.0

# Utilities
python-dotenv==1.0.0
requests==2.31.0
pydantic==2.5.0

# Development (remove in production)
pytest==7.4.3
black==23.11.0
flake8==6.1.0
EOF

    print_success "requirements.txt created"
}

# Create FastAPI application
create_fastapi_app() {
    print_status "Creating FastAPI application..."

    mkdir -p web/backend

    cat > web/backend/app.py << 'EOF'
"""
CloudGuard AI - FastAPI Application for Google Cloud Run
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
import os
from pathlib import Path
import tempfile
from flag_finders.core import FlagFinderEngine
from gemini_assistant import SecurityAssistant
from elastic_integration import ElasticSecurity

# Initialize FastAPI app
app = FastAPI(
    title="CloudGuard AI",
    description="AI-Powered Cloud Security Assistant",
    version="1.0.0"
)

# Initialize services
finder_engine = FlagFinderEngine()
security_assistant = SecurityAssistant()
elastic_client = ElasticSecurity()

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "CloudGuard AI - AI-Powered Cloud Security Assistant",
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.post("/scan")
async def scan_file(file: UploadFile = File(...)):
    """Scan uploaded file for security vulnerabilities"""
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        # Scan the file
        results = finder_engine.scan_file(temp_file_path)

        # Clean up temp file
        os.unlink(temp_file_path)

        return {
            "filename": file.filename,
            "findings": len(results),
            "results": [
                {
                    "flag": result.flag,
                    "confidence": result.confidence,
                    "severity": result.severity,
                    "description": result.description
                }
                for result in results
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze")
async def analyze_text(text: str):
    """Analyze text using Gemini AI"""
    try:
        response = security_assistant.ask(text)
        return {"analysis": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/elastic/search")
async def elastic_search(query: str, index: str = "cloudguard-vulns"):
    """Search Elastic index"""
    try:
        results = elastic_client.search_similar_vulnerabilities(query)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
EOF

    print_success "FastAPI application created"
}

# Create .dockerignore
create_dockerignore() {
    print_status "Creating .dockerignore..."

    cat > .dockerignore << 'EOF'
# Git
.git
.gitignore

# Python
__pycache__
*.pyc
*.pyo
*.pyd
.Python
env
venv
.venv
pip-log.txt
pip-delete-this-directory.txt

# Documentation
*.md
docs/

# Tests
tests/
test_*

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Environment files
.env
.env.local
.env.production

# Deployment
deploy_to_cloud.sh
README_HACKATHON.md
EOF

    print_success ".dockerignore created"
}

# Build and deploy to Cloud Run
deploy_to_cloud_run() {
    print_status "Building and deploying to Google Cloud Run..."

    local service_name="cloudguard-ai"
    local region="us-central1"

    print_status "Building Docker image..."
    gcloud builds submit --tag gcr.io/$PROJECT_ID/$service_name

    print_status "Deploying to Cloud Run..."
    gcloud run deploy $service_name \
        --image gcr.io/$PROJECT_ID/$service_name \
        --platform managed \
        --region $region \
        --allow-unauthenticated \
        --port 8080 \
        --memory 2Gi \
        --cpu 2 \
        --max-instances 10 \
        --timeout 300 \
        --set-env-vars="PYTHONPATH=/app"

    # Get the service URL
    SERVICE_URL=$(gcloud run services describe $service_name \
        --region=$region \
        --format="value(status.url)")

    print_success "Deployment complete!"
    print_success "Service URL: $SERVICE_URL"
    print_success "API Documentation: $SERVICE_URL/docs"
}

# Create demo script for testing deployment
create_demo_script() {
    print_status "Creating demo script for testing..."

    cat > test_deployment.py << 'EOF'
#!/usr/bin/env python3
"""
Test script for deployed CloudGuard AI
"""

import requests
import json
import sys

def test_health_check(base_url):
    """Test health check endpoint"""
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("[SUCCESS] Health check passed")
            return True
        else:
            print(f"[ERROR] Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] Health check error: {e}")
        return False

def test_scan_endpoint(base_url):
    """Test file scan endpoint"""
    try:
        # Create test file
        test_content = "FLAG{test_vulnerability_detected}"
        files = {'file': ('test.txt', test_content, 'text/plain')}

        response = requests.post(f"{base_url}/scan", files=files)

        if response.status_code == 200:
            data = response.json()
            print(f"[SUCCESS] Scan endpoint working - found {data['findings']} vulnerabilities")
            return True
        else:
            print(f"[ERROR] Scan endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] Scan endpoint error: {e}")
        return False

def test_elastic_search(base_url):
    """Test Elastic search endpoint"""
    try:
        response = requests.get(f"{base_url}/elastic/search", params={"query": "critical"})

        if response.status_code == 200:
            print("[SUCCESS] Elastic search endpoint working")
            return True
        else:
            print(f"[ERROR] Elastic search failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"[ERROR] Elastic search error: {e}")
        return False

def main():
    if len(sys.argv) != 2:
        print("Usage: python test_deployment.py <SERVICE_URL>")
        sys.exit(1)

    base_url = sys.argv[1].rstrip('/')
    print(f"🧪 Testing deployment at: {base_url}")

    tests = [
        ("Health Check", test_health_check),
        ("File Scan", test_scan_endpoint),
        ("Elastic Search", test_elastic_search)
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n[TEST] Running {test_name}...")
        if test_func(base_url):
            passed += 1

    print(f"\n[RESULTS] Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("[SUCCESS] All tests passed! Deployment is ready for hackathon submission.")
    else:
        print("[WARNING] Some tests failed. Check deployment logs.")

if __name__ == "__main__":
    main()
EOF

    print_success "Demo script created"
}

# Main deployment function
main() {
    print_status "Starting deployment process..."

    check_prerequisites
    authenticate_gcloud
    enable_apis
    create_service_account
    create_dockerfile
    create_requirements
    create_fastapi_app
    create_dockerignore
    deploy_to_cloud_run
    create_demo_script

    print_success "[SUCCESS] Deployment complete!"
    print_success "Next steps:"
    echo "1. Test your deployment: python test_deployment.py <SERVICE_URL>"
    echo "2. Check API docs: <SERVICE_URL>/docs"
    echo "3. Update DEVPOST_SUBMISSIONS.md with your service URL"
    echo "4. Record demo video showing the live deployment"
}

# Run main function
main "$@"
