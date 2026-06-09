#!/usr/bin/env bash
# Run Ghana School Management System on your local machine.
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is not installed. Install Python 3.8+ first."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

echo ""
echo "Starting server at http://127.0.0.1:5000"
echo "Demo login: admin / admin123"
echo "Press Ctrl+C to stop."
echo ""

python3 app.py
