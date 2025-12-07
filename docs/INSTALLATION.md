# Installation Guide

Gmail Triage can be installed in several ways, from anywhere:

## Quick Installation

### Method 1: From Local Directory (Development)

If you have the project locally:

```bash
# Clone or navigate to the project directory
cd email

# Install in development mode (editable)
pip install -e .

# Or install normally
pip install .
```

### Method 2: Install from Git Repository

Install directly from GitHub (or any Git repository):

```bash
# Install from main branch
pip install git+https://github.com/yourusername/ivai-gmail.git

# Install from a specific branch
pip install git+https://github.com/yourusername/ivai-gmail.git@branch-name

# Install from a specific tag/version
pip install git+https://github.com/yourusername/ivai-gmail.git@v1.0.0
```

### Method 3: Build Distribution Package

Build a distribution package that can be installed anywhere:

```bash
# Build wheel and source distribution
python -m pip install build
python -m build

# This creates:
# dist/gmail_triage-1.0.0-py3-none-any.whl
# dist/gmail_triage-1.0.0.tar.gz

# Install from wheel
pip install dist/gmail_triage-1.0.0-py3-none-any.whl

# Install from source distribution
pip install dist/gmail_triage-1.0.0.tar.gz
```

### Method 4: Share the Package

After building, you can share the `.whl` file:

```bash
# Send the wheel file to another machine and install
pip install gmail_triage-1.0.0-py3-none-any.whl
```

## After Installation

Once installed, the following commands are available globally:

```bash
# Main CLI
ivai-gmail --help

# MCP Server
ivai-gmail-mcp

# MCP Server with monitor
ivai-gmail-mcp-monitor
```

## Verification

Check that installation worked:

```bash
# Check if commands are available
which ivai-gmail

# Check version
ivai-gmail --version

# Test import
python -c "import gmail_triage; print('✓ Installed successfully')"
```

## Updating

To update an existing installation:

```bash
# From Git
pip install --upgrade git+https://github.com/yourusername/ivai-gmail.git

# From wheel
pip install --upgrade gmail_triage-1.0.0-py3-none-any.whl
```

## Uninstalling

```bash
pip uninstall ivai-gmail
```

## Docker Alternative

If you prefer containerized deployment, you can create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copy source code
COPY . .

# Install package
RUN pip install .

# Set entrypoint
ENTRYPOINT ["ivai-gmail"]

# Example usage
# docker build -t ivai-gmail .
# docker run -it -v $(pwd)/config:/app/config ivai-gmail --help
```

## Requirements

- Python 3.8 or higher
- Internet connection (for initial installation of dependencies)
- Ollama running locally (for LLM features)
