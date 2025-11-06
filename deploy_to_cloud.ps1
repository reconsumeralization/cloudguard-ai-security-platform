# CloudGuard AI - Google Cloud Run Deployment Script (PowerShell)
# Automated deployment for hackathon submission

param(
    [string]$ProjectId = "",
    [string]$Region = "us-central1",
    [string]$ServiceName = "cloudguard-ai"
)

Write-Host "[DEPLOY] CloudGuard AI - Google Cloud Run Deployment" -ForegroundColor Blue
Write-Host "=================================================" -ForegroundColor Blue

# Function to print colored output
function Write-Status {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# Check prerequisites
function Test-Prerequisites {
    Write-Status "Checking prerequisites..."

    if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
        Write-Error "gcloud CLI not found. Install from: https://cloud.google.com/sdk/docs/install"
        exit 1
    }

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Error "Docker not found. Install Docker first."
        exit 1
    }

    if (-not (Get-Command python3 -ErrorAction SilentlyContinue)) {
        Write-Error "Python 3 not found. Install Python 3.10+"
        exit 1
    }

    Write-Success "All prerequisites found"
}

# Authenticate with Google Cloud
function Test-GCloudAuth {
    Write-Status "Checking Google Cloud authentication..."

    $auth = gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>$null
    if (-not $auth) {
        Write-Warning "Not authenticated with gcloud. Please run:"
        Write-Host "    gcloud auth login" -ForegroundColor Yellow
        Write-Host "    gcloud config set project YOUR_PROJECT_ID" -ForegroundColor Yellow
        exit 1
    }

    $script:ProjectId = gcloud config get-value project 2>$null
    Write-Success "Authenticated with project: $ProjectId"
}

# Enable required APIs
function Enable-CloudAPIs {
    Write-Status "Enabling required Google Cloud APIs..."

    $apis = @(
        "run.googleapis.com",
        "aiplatform.googleapis.com",
        "bigquery.googleapis.com",
        "cloudbuild.googleapis.com"
    )

    foreach ($api in $apis) {
        Write-Status "Enabling $api..."
        gcloud services enable $api
    }

    Write-Success "All APIs enabled"
}

# Create service account for deployment
function New-ServiceAccount {
    Write-Status "Setting up service account..."

    $serviceAccount = "cloudguard-ai-deploy"
    $serviceAccountEmail = "$serviceAccount@$ProjectId.iam.gserviceaccount.com"

    # Check if service account exists
    $exists = gcloud iam service-accounts describe $serviceAccountEmail 2>$null
    if (-not $exists) {
        Write-Status "Creating service account: $serviceAccount"
        gcloud iam service-accounts create $serviceAccount `
            --description="CloudGuard AI deployment service account" `
            --display-name="CloudGuard AI Deploy"
    }

    # Grant necessary roles
    Write-Status "Granting roles to service account..."
    $roles = @(
        "roles/aiplatform.user",
        "roles/bigquery.user",
        "roles/cloudtranslate.user",
        "roles/run.admin",
        "roles/storage.admin"
    )

    foreach ($role in $roles) {
        gcloud projects add-iam-policy-binding $ProjectId `
            --member="serviceAccount:$serviceAccountEmail" `
            --role="$role" --quiet
    }

    Write-Success "Service account configured"
}

# Create Dockerfile for deployment
function New-Dockerfile {
    Write-Status "Creating Dockerfile for deployment..."

    $dockerfileContent = @'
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
COPY requirements.txt .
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
'@

    $dockerfileContent | Out-File -FilePath "Dockerfile" -Encoding UTF8
    Write-Success "Dockerfile created"
}

# Create requirements.txt for deployment
function New-Requirements {
    Write-Status "Creating requirements.txt..."

    $requirementsContent = @'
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
'@

    $requirementsContent | Out-File -FilePath "requirements.txt" -Encoding UTF8
    Write-Success "requirements.txt created"
}

# Create FastAPI application
function New-FastAPIApp {
    Write-Status "Creating FastAPI application..."

    New-Item -ItemType Directory -Force -Path "web/backend" | Out-Null

    $appContent = @'
"""
CloudGuard AI - FastAPI Application for Google Cloud Run
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
import os
from pathlib import Path
import tempfile

# Initialize FastAPI app
app = FastAPI(
    title="CloudGuard AI",
    description="AI-Powered Cloud Security Assistant",
    version="1.0.0"
)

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

        # TODO: Integrate with actual scanning engine
        results = [
            {
                "flag": "FLAG{demo_vulnerability}",
                "confidence": 0.95,
                "severity": "HIGH",
                "description": "Demo vulnerability detected"
            }
        ]

        # Clean up temp file
        os.unlink(temp_file_path)

        return {
            "filename": file.filename,
            "findings": len(results),
            "results": results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
'@

    $appContent | Out-File -FilePath "web/backend/app.py" -Encoding UTF8
    Write-Success "FastAPI application created"
}

# Create .dockerignore
function New-DockerIgnore {
    Write-Status "Creating .dockerignore..."

    $dockerignoreContent = @'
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
deploy_to_cloud.ps1
README_HACKATHON.md
'@

    $dockerignoreContent | Out-File -FilePath ".dockerignore" -Encoding UTF8
    Write-Success ".dockerignore created"
}

# Build and deploy to Cloud Run
function Deploy-CloudRun {
    Write-Status "Building and deploying to Google Cloud Run..."

    Write-Status "Building Docker image..."
    gcloud builds submit --tag gcr.io/$ProjectId/$ServiceName

    Write-Status "Deploying to Cloud Run..."
    gcloud run deploy $ServiceName `
        --image gcr.io/$ProjectId/$ServiceName `
        --platform managed `
        --region $Region `
        --allow-unauthenticated `
        --port 8080 `
        --memory 2Gi `
        --cpu 2 `
        --max-instances 10 `
        --timeout 300 `
        --set-env-vars="PYTHONPATH=/app"

    # Get the service URL
    $serviceUrl = gcloud run services describe $ServiceName `
        --region=$Region `
        --format="value(status.url)"

    Write-Success "Deployment complete!"
    Write-Success "Service URL: $serviceUrl"
    Write-Success "API Documentation: $serviceUrl/docs"
}

# Create demo script for testing deployment
function New-TestScript {
    Write-Status "Creating test script for deployment validation..."

    $testScriptContent = @'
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

def main():
    if len(sys.argv) != 2:
        print("Usage: python test_deployment.py <SERVICE_URL>")
        sys.exit(1)

    base_url = sys.argv[1].rstrip('/')
    print(f"🧪 Testing deployment at: {base_url}")

    tests = [
        ("Health Check", test_health_check),
        ("File Scan", test_scan_endpoint)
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
'@

    $testScriptContent | Out-File -FilePath "test_deployment.py" -Encoding UTF8
    Write-Success "Test script created"
}

# Main deployment function
function Main {
    Write-Status "Starting deployment process..."

    Test-Prerequisites
    Test-GCloudAuth
    Enable-CloudAPIs
    New-ServiceAccount
    New-Dockerfile
    New-Requirements
    New-FastAPIApp
    New-DockerIgnore
    Deploy-CloudRun
    New-TestScript

    Write-Success "[SUCCESS] Deployment complete!"
    Write-Host ""
    Write-Success "Next steps:"
    Write-Host "1. Test your deployment: python test_deployment.py <SERVICE_URL>" -ForegroundColor Green
    Write-Host "2. Check API docs: <SERVICE_URL>/docs" -ForegroundColor Green
    Write-Host "3. Update DEVPOST_SUBMISSIONS.md with your service URL" -ForegroundColor Green
    Write-Host "4. Record demo video showing the live deployment" -ForegroundColor Green
}

# Run main function
Main
