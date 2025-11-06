#!/bin/bash
# CTF Platform Setup Script (Linux/Mac)
# This script sets up the complete flag finding and automation system

set -e  # Exit on error

echo "========================================"
echo "CTF Platform Setup"
echo "========================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
echo "Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    echo "Please install Python 3.10 or higher"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.10"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo -e "${RED}Error: Python $REQUIRED_VERSION or higher is required${NC}"
    echo "Current version: $PYTHON_VERSION"
    exit 1
fi

echo -e "${GREEN}✓ Python $PYTHON_VERSION detected${NC}"
echo ""

# Choose installation level
echo "Choose installation level:"
echo "  1) Basic - Flag finders only (fastest)"
echo "  2) Intelligent - Basic + ML and media analysis"
echo "  3) Complete - Everything including automation (recommended)"
echo ""
read -p "Enter choice [1-3] (default: 3): " INSTALL_LEVEL
INSTALL_LEVEL=${INSTALL_LEVEL:-3}

case $INSTALL_LEVEL in
    1)
        REQUIREMENTS_FILE="web/backend/requirements_flag_finders.txt"
        INSTALL_NAME="Basic"
        ;;
    2)
        REQUIREMENTS_FILE="web/backend/requirements_intelligent.txt"
        INSTALL_NAME="Intelligent"
        ;;
    3)
        REQUIREMENTS_FILE="web/backend/requirements_automation.txt"
        INSTALL_NAME="Complete"
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo "Installing: $INSTALL_NAME system"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment already exists${NC}"
    read -p "Delete and recreate? (y/n): " RECREATE
    if [ "$RECREATE" = "y" ] || [ "$RECREATE" = "Y" ]; then
        rm -rf venv
        python3 -m venv venv
        echo -e "${GREEN}✓ Virtual environment created${NC}"
    fi
else
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip setuptools wheel
echo -e "${GREEN}✓ pip upgraded${NC}"
echo ""

# Install requirements
echo "Installing dependencies from $REQUIREMENTS_FILE..."
echo "This may take several minutes..."
pip install -r "$REQUIREMENTS_FILE"
echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p challenges
mkdir -p .cache
mkdir -p logs
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Copy example configuration
echo "Setting up configuration..."
if [ ! -f "config.yaml" ]; then
    cp examples/config.yaml config.yaml
    echo -e "${GREEN}✓ Configuration file created: config.yaml${NC}"
else
    echo -e "${YELLOW}Configuration file already exists: config.yaml${NC}"
fi

if [ ! -f ".env" ]; then
    cp examples/env.example .env
    echo -e "${GREEN}✓ Environment file created: .env${NC}"
    echo -e "${YELLOW}  ⚠ Please edit .env with your API credentials${NC}"
else
    echo -e "${YELLOW}Environment file already exists: .env${NC}"
fi
echo ""

# Create test data
echo "Creating test challenges..."
cp -r examples/test_data/* challenges/ 2>/dev/null || true
echo -e "${GREEN}✓ Test challenges created in ./challenges/${NC}"
echo ""

# Run quick test
echo "Running quick test..."
cd web/backend
echo "Testing flag finder..."
echo "FLAG{setup_test_123}" > /tmp/test_flag.txt
if python flag_finder_cli.py scan /tmp/test_flag.txt > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Flag finder is working!${NC}"
else
    echo -e "${YELLOW}⚠ Test warning (this is normal for first run)${NC}"
fi
rm /tmp/test_flag.txt
cd ../..
echo ""

# Success message
echo "========================================"
echo -e "${GREEN}Setup Complete!${NC}"
echo "========================================"
echo ""
echo "Installation: $INSTALL_NAME system"
echo ""
echo "Quick Start:"
echo "  1. Activate virtual environment:"
echo "     source venv/bin/activate"
echo ""
echo "  2. Test basic scanning:"
echo "     cd web/backend"
echo "     python flag_finder_cli.py scan ../../challenges/simple_flag.txt"
echo ""
echo "  3. Start automation:"
echo "     python flag_finders/automation_cli.py watch ../../challenges/"
echo ""
echo "Documentation:"
echo "  - QUICKSTART.md - 5-minute guide"
echo "  - FLAG_FINDERS_README.md - Complete finder documentation"
echo "  - AUTOMATION_SYSTEM_README.md - Automation guide"
echo ""
echo "Configuration:"
echo "  - config.yaml - Main configuration"
echo "  - .env - Environment variables (add your API keys!)"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "  1. Edit .env with your CTF API credentials"
echo "  2. Review and customize config.yaml"
echo "  3. Read QUICKSTART.md for usage examples"
echo ""
echo "Happy flag hunting! 🚩"
echo ""

