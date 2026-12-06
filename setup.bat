@echo off
echo === MiniHarness One-Click Setup ===

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed. Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat
echo Installing document tools (PDF / DOCX)...
pip install -r requirements.txt -q

echo Running security tests...
python -m unittest discover -s tests
if errorlevel 1 (
    echo [ERROR] Tests failed.
    pause
    exit /b 1
)

echo Launching MiniHarness...
python main.py
pause
