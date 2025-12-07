# Gmail Triage Project Structure

This document describes the organization of the Gmail Triage project following Python best practices.

## Directory Structure

```
ivai-gmail/
│
├── src/
│   └── gmail_triage/          # Main package
│       ├── __init__.py         # Package initialization
│       ├── cli.py              # Command-line interface
│       ├── config.py           # Configuration management
│       ├── gmail_client.py     # Gmail API client
│       ├── ollama_client.py    # Ollama LLM client
│       ├── email_parser.py     # Email parsing utilities
│       ├── triage.py           # Core triage logic
│       ├── display.py          # Result display utilities
│       └── logging_utils.py    # Logging configuration
│
├── config/                     # Configuration examples
│   └── config.example.yaml     # Example configuration
│
├── docs/                       # Documentation
│   ├── PROJECT_STRUCTURE.md    # This file
│   ├── SETUP_GUIDE.md          # Setup instructions
│   └── MIGRATION_GUIDE.md      # Migration from old structure
│
├── scripts/                    # Utility scripts
│   ├── setup_gmail_api.ps1     # PowerShell setup script
│   └── setup_gmail_api.sh      # Bash setup script
│
├── tests/                      # Test files (future)
│   └── test_*.py
│
├── logs/                       # Log files (gitignored)
│   └── gmail_triage.log
│
├── data/                       # Data files (gitignored)
│
├── config.local.yaml           # Local configuration (gitignored)
├── credentials.json            # OAuth credentials (gitignored)
├── token.json                  # OAuth token (gitignored)
├── .env                        # Environment variables (gitignored)
│
├── gmail_triage_cli.py         # Main entry point
├── setup.py                    # Package installation
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
├── .env.example                # Example environment variables
└── README.md                   # Project README
```

## Module Descriptions

### src/gmail_triage/

#### `__init__.py`
Package initialization file that exports main classes and functions.

#### `cli.py`
Command-line interface entry point. Orchestrates the entire triage workflow:
- Loads configuration
- Sets up logging
- Initializes Ollama client
- Processes accounts
- Displays results

#### `config.py`
Configuration management with support for:
- YAML configuration files
- Environment variable overrides
- Multi-account settings
- Default values

#### `gmail_client.py`
Gmail API client handling:
- OAuth authentication
- Email search
- Message retrieval
- Label management

#### `ollama_client.py`
Ollama LLM integration for:
- Email categorization
- JSON response parsing
- Retry logic

#### `email_parser.py`
Email parsing utilities:
- Plain text extraction
- Header parsing
- Multi-part message handling

#### `triage.py`
Core triage logic:
- Account processing
- Email categorization
- Label application
- Statistics tracking

#### `display.py`
Result display using Rich library:
- Formatted tables
- Color-coded output
- Summary statistics

#### `logging_utils.py`
Logging configuration:
- File logging
- Console logging
- Rich formatting

## Key Design Principles

### 1. Separation of Concerns
Each module has a single, well-defined responsibility:
- `config.py` - Configuration only
- `gmail_client.py` - Gmail API only
- `ollama_client.py` - LLM integration only
- etc.

### 2. Dependency Injection
Dependencies are injected rather than created internally:
```python
def triage_account(account, ollama, config, logger):
    # account, ollama, config, and logger are injected
    pass
```

### 3. Configuration Hierarchy
1. Environment variables (highest priority)
2. `config.local.yaml` (user-specific)
3. `config.yaml` (defaults)

### 4. Type Hints
All functions use type hints for better code clarity and IDE support:
```python
def categorize(self, email_text: str, email_subject: str = "") -> Dict:
    pass
```

### 5. Error Handling
- Retry logic using `tenacity`
- Graceful degradation
- Detailed logging

### 6. Testing-Friendly
- Pure functions where possible
- Dependency injection
- Separate modules for easy mocking

## Running the Application

### Method 1: Using the CLI script
```bash
python gmail_triage_cli.py
```

### Method 2: After installation
```bash
pip install -e .
ivai-gmail
```

### Method 3: As a module
```bash
python -m gmail_triage.cli
```

## Configuration

### Environment Variables
Create a `.env` file based on `.env.example`:
```env
OLLAMA_MODEL=ivai-gmail
DRY_RUN=true
LOG_LEVEL=INFO
```

### YAML Configuration
Create `config.local.yaml` based on `config/config.example.yaml`:
```yaml
ollama:
  model: "ivai-gmail"

runtime:
  dry_run: true
  max_emails_per_account: 10

accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials.json"
    token_file: "token.json"
```

## Adding New Features

### Adding a New Email Filter
1. Update `email_parser.py` with new parsing logic
2. Modify `triage.py` to use the new filter
3. Add tests in `tests/test_email_parser.py`

### Adding a New LLM Provider
1. Create new file `src/gmail_triage/new_llm_client.py`
2. Implement the same interface as `OllamaClient`
3. Update `cli.py` to support the new provider
4. Add configuration options in `config.py`

### Adding New Categorization Logic
1. Update `SYSTEM_PROMPT` in `ollama_client.py`
2. Modify response parsing as needed
3. Update display logic in `display.py`

## Best Practices

1. **Always use type hints**
2. **Write docstrings for all public functions**
3. **Keep functions small and focused**
4. **Use dependency injection**
5. **Log important events**
6. **Handle errors gracefully**
7. **Write tests for new features**
8. **Keep sensitive data in .gitignore**
9. **Use environment variables for secrets**
10. **Document API changes**
