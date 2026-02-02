#!/usr/bin/env bash
# Setup Python 3.12 environment with uv for Glazier project

set -e

# 1. Install Python 3.12 (if not already available)
uv python install 3.12

# 2. Create virtual environment with Python 3.12
uv venv --python 3.12

# 3. Sync project dependencies (if pyproject.toml exists)
if [ -f pyproject.toml ]; then
  uv sync
else
  # Otherwise install from requirements.txt if it exists
  if [ -f requirements.txt ]; then
    uv pip install -r requirements.txt
  fi
fi

echo ""
echo "Environment ready. Activate with:"
echo "  source .venv/bin/activate"
echo ""
echo "Or run without activating:"
echo "  uv run python main.py"