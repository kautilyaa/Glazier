# Quick Start Guide

## Using uv (Recommended - Fastest)

### 1. Install uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Set up the project

```bash
# Navigate to project directory
cd Glazier

# Create virtual environment and install dependencies
uv sync

# Activate the environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Run the application

```bash
# Using uv (recommended)
uv run python main.py

# Or activate environment first, then run
source .venv/bin/activate
python main.py
```

### 4. Run tests

```bash
uv run pytest tests/
```

## Using pip (Traditional Method)

### 1. Create virtual environment

```bash
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the application

```bash
python main.py
```

## Why uv?

- **10-100x faster** than pip for dependency resolution
- **Automatic virtual environment management**
- **Better dependency resolution** (no conflicts)
- **Cross-platform** (works on macOS, Linux, Windows)
- **Drop-in replacement** for pip

## Troubleshooting

### uv not found

Make sure uv is in your PATH. After installation, restart your terminal or run:

```bash
# macOS/Linux
export PATH="$HOME/.cargo/bin:$PATH"

# Or add to ~/.bashrc or ~/.zshrc
echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.zshrc
```

### Python version issues

uv will automatically use Python 3.12 as specified in `.python-version`. If you need to install Python 3.12:

```bash
# With uv
uv python install 3.12

# Or manually install Python 3.12 from python.org
```

### Virtual environment location

uv creates a `.venv` directory in your project root. This is automatically activated when you use `uv run`.
