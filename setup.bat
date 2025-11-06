@echo off
REM CTF Platform Setup Script (Windows)
REM This script sets up the complete flag finding and automation system

echo ========================================
echo CTF Platform Setup
echo ========================================
echo.

REM Check Python version
echo Checking Python version...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.10 or higher from python.org
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python %PYTHON_VERSION% detected
echo.

REM Choose installation level
echo Choose installation level:
echo   1^) Basic - Flag finders only ^(fastest^)
echo   2^) Intelligent - Basic + ML and media analysis
echo   3^) Complete - Everything including automation ^(recommended^)
echo.
set /p INSTALL_LEVEL="Enter choice [1-3] (default: 3): "
if "%INSTALL_LEVEL%"=="" set INSTALL_LEVEL=3

if "%INSTALL_LEVEL%"=="1" (
    set REQUIREMENTS_FILE=web\backend\requirements_flag_finders.txt
    set INSTALL_NAME=Basic
) else if "%INSTALL_LEVEL%"=="2" (
    set REQUIREMENTS_FILE=web\backend\requirements_intelligent.txt
    set INSTALL_NAME=Intelligent
) else if "%INSTALL_LEVEL%"=="3" (
    set REQUIREMENTS_FILE=web\backend\requirements_automation.txt
    set INSTALL_NAME=Complete
) else (
    echo Invalid choice
    pause
    exit /b 1
)

echo.
echo Installing: %INSTALL_NAME% system
echo.

REM Create virtual environment
echo Creating virtual environment...
if exist venv (
    echo Virtual environment already exists
    set /p RECREATE="Delete and recreate? (y/n): "
    if /i "%RECREATE%"=="y" (
        rmdir /s /q venv
        python -m venv venv
        echo Virtual environment created
    )
) else (
    python -m venv venv
    echo Virtual environment created
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo Error: Failed to activate virtual environment
    pause
    exit /b 1
)
echo Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip setuptools wheel
echo pip upgraded
echo.

REM Install requirements
echo Installing dependencies from %REQUIREMENTS_FILE%...
echo This may take several minutes...
pip install -r %REQUIREMENTS_FILE%
if %errorlevel% neq 0 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)
echo Dependencies installed
echo.

REM Create necessary directories
echo Creating directories...
if not exist challenges mkdir challenges
if not exist .cache mkdir .cache
if not exist logs mkdir logs
echo Directories created
echo.

REM Copy example configuration
echo Setting up configuration...
if not exist config.yaml (
    copy examples\config.yaml config.yaml >nul
    echo Configuration file created: config.yaml
) else (
    echo Configuration file already exists: config.yaml
)

if not exist .env (
    copy examples\env.example .env >nul
    echo Environment file created: .env
    echo   WARNING: Please edit .env with your API credentials
) else (
    echo Environment file already exists: .env
)
echo.

REM Create test data
echo Creating test challenges...
xcopy /s /q /y examples\test_data\* challenges\ >nul 2>&1
echo Test challenges created in .\challenges\
echo.

REM Run quick test
echo Running quick test...
cd web\backend
echo FLAG{setup_test_123}> test_flag.txt
python flag_finder_cli.py scan test_flag.txt >nul 2>&1
if %errorlevel%==0 (
    echo Flag finder is working!
) else (
    echo Test warning ^(this is normal for first run^)
)
del test_flag.txt
cd ..\..
echo.

REM Success message
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Installation: %INSTALL_NAME% system
echo.
echo Quick Start:
echo   1. Activate virtual environment:
echo      venv\Scripts\activate
echo.
echo   2. Test basic scanning:
echo      cd web\backend
echo      python flag_finder_cli.py scan ..\..\challenges\simple_flag.txt
echo.
echo   3. Start automation:
echo      python flag_finders\automation_cli.py watch ..\..\challenges\
echo.
echo Documentation:
echo   - QUICKSTART.md - 5-minute guide
echo   - FLAG_FINDERS_README.md - Complete finder documentation
echo   - AUTOMATION_SYSTEM_README.md - Automation guide
echo.
echo Configuration:
echo   - config.yaml - Main configuration
echo   - .env - Environment variables ^(add your API keys!^)
echo.
echo Next Steps:
echo   1. Edit .env with your CTF API credentials
echo   2. Review and customize config.yaml
echo   3. Read QUICKSTART.md for usage examples
echo.
echo Happy flag hunting! 🚩
echo.
pause

