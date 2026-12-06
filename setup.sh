#!/usr/bin/env bash
set -e

echo "=== MiniHarness One-Click Setup ==="

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] Python 3 is not installed. Please install Python 3.10+."
    exit 1
fi

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate
echo "Installing document tools (PDF / DOCX)..."
pip install -r requirements.txt -q

echo "Running security tests..."
python -m unittest discover -s tests

echo "Launching MiniHarness..."
python main.py
