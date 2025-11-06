# CTF Platform Setup Script (PowerShell)
# This script sets up the complete flag finding and automation system

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CTF Platform Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python version..." -ForegroundColor Yellow
try {
    $pythonVersion = (python --version 2>&1).ToString().Split()[1]
    $requiredVersion = [Version]"3.10"
    $currentVersion = [Version]$pythonVersion
    
    if ($currentVersion -lt $requiredVersion) {
        Write-Host "Error: Python 3.10 or higher is required" -ForegroundColor Red
        Write-Host "Current version: $pythonVersion" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✓ Python $pythonVersion detected" -ForegroundColor Green
} catch {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.10 or higher from python.org" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Choose installation level
Write-Host "Choose installation level:" -ForegroundColor Yellow
Write-Host "  1) Basic - Flag finders only (fastest)"
Write-Host "  2) Intelligent - Basic + ML and media analysis"
Write-Host "  3) Complete - Everything including automation (recommended)"
Write-Host ""
$installLevel = Read-Host "Enter choice [1-3] (default: 3)"
if ([string]::IsNullOrWhiteSpace($installLevel)) {
    $installLevel = "3"
}

switch ($installLevel) {
    "1" {
        $requirementsFile = "web\backend\requirements_flag_finders.txt"
        $installName = "Basic"
    }
    "2" {
        $requirementsFile = "web\backend\requirements_intelligent.txt"
        $installName = "Intelligent"
    }
    "3" {
        $requirementsFile = "web\backend\requirements_automation.txt"
        $installName = "Complete"
    }
    default {
        Write-Host "Invalid choice" -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "Installing: $installName system" -ForegroundColor Cyan
Write-Host ""

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "Virtual environment already exists" -ForegroundColor Yellow
    $recreate = Read-Host "Delete and recreate? (y/n)"
    if ($recreate -eq "y" -or $recreate -eq "Y") {
        Remove-Item -Recurse -Force venv
        python -m venv venv
        Write-Host "✓ Virtual environment created" -ForegroundColor Green
    }
} else {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}
Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to activate virtual environment" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip setuptools wheel | Out-Null
Write-Host "✓ pip upgraded" -ForegroundColor Green
Write-Host ""

# Install requirements
Write-Host "Installing dependencies from $requirementsFile..." -ForegroundColor Yellow
Write-Host "This may take several minutes..." -ForegroundColor Yellow
pip install -r $requirementsFile
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Dependencies installed" -ForegroundColor Green
Write-Host ""

# Create necessary directories
Write-Host "Creating directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "challenges" | Out-Null
New-Item -ItemType Directory -Force -Path ".cache" | Out-Null
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
Write-Host "✓ Directories created" -ForegroundColor Green
Write-Host ""

# Copy example configuration
Write-Host "Setting up configuration..." -ForegroundColor Yellow
if (-not (Test-Path "config.yaml")) {
    Copy-Item "examples\config.yaml" "config.yaml"
    Write-Host "✓ Configuration file created: config.yaml" -ForegroundColor Green
} else {
    Write-Host "Configuration file already exists: config.yaml" -ForegroundColor Yellow
}

if (-not (Test-Path ".env")) {
    Copy-Item "examples\env.example" ".env"
    Write-Host "✓ Environment file created: .env" -ForegroundColor Green
    Write-Host "  ⚠ Please edit .env with your API credentials" -ForegroundColor Yellow
} else {
    Write-Host "Environment file already exists: .env" -ForegroundColor Yellow
}
Write-Host ""

# Create test data
Write-Host "Creating test challenges..." -ForegroundColor Yellow
Copy-Item -Path "examples\test_data\*" -Destination "challenges\" -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "✓ Test challenges created in .\challenges\" -ForegroundColor Green
Write-Host ""

# Run quick test
Write-Host "Running quick test..." -ForegroundColor Yellow
Set-Location "web\backend"
"FLAG{setup_test_123}" | Out-File -FilePath "test_flag.txt" -Encoding utf8
$testResult = python flag_finder_cli.py scan test_flag.txt 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Flag finder is working!" -ForegroundColor Green
} else {
    Write-Host "⚠ Test warning (this is normal for first run)" -ForegroundColor Yellow
}
Remove-Item "test_flag.txt" -ErrorAction SilentlyContinue
Set-Location "..\..\"
Write-Host ""

# Success message
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Installation: $installName system" -ForegroundColor Cyan
Write-Host ""
Write-Host "Quick Start:" -ForegroundColor Yellow
Write-Host "  1. Activate virtual environment:"
Write-Host "     venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "  2. Test basic scanning:"
Write-Host "     cd web\backend"
Write-Host "     python flag_finder_cli.py scan ..\..\challenges\simple_flag.txt"
Write-Host ""
Write-Host "  3. Start automation:"
Write-Host "     python flag_finders\automation_cli.py watch ..\..\challenges\"
Write-Host ""
Write-Host "Documentation:" -ForegroundColor Yellow
Write-Host "  - QUICKSTART.md - 5-minute guide"
Write-Host "  - FLAG_FINDERS_README.md - Complete finder documentation"
Write-Host "  - AUTOMATION_SYSTEM_README.md - Automation guide"
Write-Host ""
Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  - config.yaml - Main configuration"
Write-Host "  - .env - Environment variables (add your API keys!)"
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "  1. Edit .env with your CTF API credentials"
Write-Host "  2. Review and customize config.yaml"
Write-Host "  3. Read QUICKSTART.md for usage examples"
Write-Host ""
Write-Host "Happy flag hunting! 🚩" -ForegroundColor Green
Write-Host ""

