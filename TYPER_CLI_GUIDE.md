# Typer CLI Architecture Guide

## Overview

Gmail Triage has been enhanced with a modern Typer-based CLI that follows hexagonal architecture principles (Ports & Adapters pattern) inspired by professional CLI design patterns.

## Architecture

### Directory Structure

```
src/gmail_triage/
├── cli/                     # CLI layer (User Interface)
│   ├── __init__.py
│   ├── main.py             # Typer app and entry point
│   └── commands/           # Command modules
│       ├── __init__.py
│       ├── triage.py       # Triage commands
│       └── setup.py        # Setup commands
├── core/                   # Core domain (Business Logic)
│   ├── __init__.py
│   └── ports.py            # Protocol interfaces
├── runtime/                # Infrastructure layer
│   ├── __init__.py
│   └── di.py               # Dependency injection container
└── (existing modules)      # Adapters (Gmail, Ollama, Config)
```

### Key Components

#### 1. **Typer App** ([cli/main.py](src/gmail_triage/cli/main.py))

- Modern CLI framework built on Click
- Automatic help generation
- Type-safe command definitions
- Rich terminal output with colors and tables

**Entry Point**:
```bash
ivai-gmail [OPTIONS] COMMAND [ARGS]...
```

#### 2. **Command Modules**

##### Triage Commands ([cli/commands/triage.py](src/gmail_triage/cli/commands/triage.py:1))

- `run` - Run email triage with various options

**Features**:
- Interactive mode with account selection
- Non-interactive mode for automation
- Account filtering
- Full-scan support
- Dry-run mode
- Configuration summary display
- Beautiful result tables

##### Setup Commands ([cli/commands/setup.py](src/gmail_triage/cli/commands/setup.py:1))

- `setup` - Set up Gmail API for new accounts
- `list-accounts` - List configured accounts
- `verify` - Verify Gmail API credentials

#### 3. **Dependency Injection** ([runtime/di.py](src/gmail_triage/runtime/di.py:1))

**ServiceContainer** class provides:
- Lazy-loaded services (Config, Logger, Ollama, Console)
- Factory methods for creating GmailAccount instances
- CLI override support for config values
- Clean separation of concerns

**Usage**:
```python
container = build_container(config_path="config.yaml")
config = container.config
logger = container.logger
ollama = container.ollama
```

#### 4. **Protocol Interfaces** ([core/ports.py](src/gmail_triage/core/ports.py:1))

Defines contracts for:
- `EmailAccount` - Email account operations
- `LLMClient` - LLM categorization
- `ConfigProvider` - Configuration management
- `TriageService` - Triage service

These enable dependency inversion and testing.

## CLI Commands

### Global Options

```bash
--config, -c PATH    Path to configuration file [default: config.yaml]
--verbose, -v        Enable verbose logging (DEBUG level)
--help               Show help message
```

### Commands

#### 1. Run Triage

```bash
ivai-gmail run [OPTIONS]
```

**Options**:
- `--account, -a TEXT` - Specify account(s) to process (can be used multiple times)
- `--full-scan` - Process ALL emails (removes date filters)
- `--dry-run` - Preview changes without modifying emails
- `--max-emails INTEGER` - Maximum emails to process per account
- `--interactive / --no-interactive` - Run in interactive mode [default: interactive]

**Examples**:

```bash
# Interactive mode (default)
ivai-gmail run

# Process specific accounts
ivai-gmail run --account personal --account work

# Full scan with dry-run
ivai-gmail run --full-scan --dry-run

# Non-interactive mode for automation
ivai-gmail run --no-interactive --account personal --max-emails 10

# Custom config file
ivai-gmail --config custom.yaml run --account work
```

#### 2. Setup Account

```bash
ivai-gmail setup ACCOUNT_NAME EMAIL
```

**Native Python implementation** - fully cross-platform, no Bash required!

Guides you through:
- gcloud CLI installation check
- gcloud account authentication
- Creating Google Cloud project
- Enabling Gmail API
- Configuring OAuth consent screen (interactive browser steps)
- Creating OAuth credentials (interactive browser steps)
- Downloading and saving credentials file

**Example**:
```bash
ivai-gmail setup personal myemail@gmail.com
ivai-gmail setup work work@company.com
```

**Features**:
- ✅ Works on Windows, macOS, and Linux
- ✅ No Bash or external scripts required
- ✅ Interactive prompts with questionary
- ✅ Automatic browser opening for OAuth steps
- ✅ Credentials file naming and saving

#### 3. List Accounts

```bash
ivai-gmail list-accounts
```

Shows all Gmail Triage accounts configured in config.yaml:
- Account names
- Status (enabled/disabled)
- Credentials and token files
- Custom tags

#### 4. List Google Cloud Accounts

```bash
ivai-gmail list-gcloud
```

Shows all Google Cloud accounts configured in gcloud CLI:
- Email addresses
- Status (active/inactive)

Useful for:
- Checking which Google accounts are available for setup
- Verifying gcloud CLI installation
- Switching between Google accounts for multi-account setup

#### 5. Verify Setup

```bash
ivai-gmail verify
```

Checks:
- Configuration file existence
- Credentials files
- OAuth tokens
- Gmail API connectivity

## Design Patterns

### 1. Hexagonal Architecture (Ports & Adapters)

```
┌─────────────────────────────────────────────────┐
│                 CLI Layer                        │
│  (Typer commands, Rich output)                  │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│            Application Core                      │
│  (Triage logic, Business rules)                 │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│              Adapters                            │
│  (Gmail API, Ollama, Config, Logging)           │
└─────────────────────────────────────────────────┘
```

**Benefits**:
- Testable business logic
- Swappable adapters (can replace Gmail with another email provider)
- Clear separation of concerns
- Easy to mock dependencies

### 2. Dependency Injection

The `ServiceContainer` acts as a factory and dependency injector:

```python
class ServiceContainer:
    @property
    def config(self) -> Config:
        """Lazy-load configuration"""
        if self._config is None:
            self._config = Config(self.config_path)
        return self._config
```

**Benefits**:
- Lazy loading (only create what you need)
- Centralized dependency management
- Easy to override for testing
- Clean initialization

### 3. Protocol-Based Interfaces

Using Python's `Protocol` for type checking without inheritance:

```python
from typing import Protocol

class EmailAccount(Protocol):
    def authenticate(self) -> None: ...
    def search_messages(self, max_results: int) -> List[str]: ...
```

**Benefits**:
- Structural typing (duck typing with type safety)
- No coupling through inheritance
- Easy to implement new adapters
- Better IDE support

### 4. Context Passing

Typer's context system for passing shared state:

```python
@app.callback()
def common(ctx: typer.Context, config: str = ...):
    container = build_container(config)
    ctx.obj = container  # Pass to all commands

@app.command()
def run(ctx: typer.Context, ...):
    container: ServiceContainer = ctx.obj
    # Use container
```

**Benefits**:
- Clean command signatures
- Shared configuration across commands
- Easy to test commands

## Comparison with Previous CLI

### Before (argparse)

```python
parser = argparse.ArgumentParser()
parser.add_argument('--account', action='append')
args = parser.parse_args()
# Manual validation and execution
```

### After (Typer)

```python
@app.command()
def run(
    accounts: Optional[List[str]] = typer.Option(None, "--account", "-a"),
):
    # Automatic parsing, validation, and help generation
```

**Improvements**:
- ✅ Type-safe command definitions
- ✅ Automatic help generation with rich formatting
- ✅ Better error messages
- ✅ Subcommand support
- ✅ Automatic validation
- ✅ Beautiful terminal output
- ✅ Easier to extend

## Configuration Hierarchy

1. **CLI Arguments** (highest priority)
   ```bash
   ivai-gmail run --dry-run --max-emails 5
   ```

2. **Environment Variables**
   ```bash
   export DRY_RUN=true
   ```

3. **Config File** (config.yaml)
   ```yaml
   runtime:
     dry_run: true
   ```

4. **Defaults** (lowest priority)
   - Defined in code

## Testing the New CLI

### Unit Testing

```python
from typer.testing import CliRunner
from gmail_triage.cli.main import app

runner = CliRunner()

def test_run_command():
    result = runner.invoke(app, ["run", "--help"])
    assert result.exit_code == 0
    assert "Run email triage" in result.output
```

### Integration Testing

```bash
# Test help
ivai-gmail --help

# Test command help
ivai-gmail run --help

# Test list accounts
ivai-gmail list-accounts

# Test dry-run
ivai-gmail run --no-interactive --account personal --dry-run --max-emails 3
```

## Migration Guide

### For Users

**Old Command**:
```bash
python gmail_triage_cli.py --full-scan --dry-run --max-emails 3
```

**New Command**:
```bash
ivai-gmail run --full-scan --dry-run --max-emails 3
```

**Changes**:
- Install package: `pip install -e .`
- Use `ivai-gmail` command instead of Python script
- Interactive mode is now default (use `--no-interactive` to disable)

### For Developers

1. **Import CLI**:
   ```python
   from gmail_triage.cli.main import app
   ```

2. **Add New Command**:
   ```python
   # In cli/commands/mycommand.py
   def my_command(ctx: typer.Context, ...):
       container = ctx.obj
       # Implementation

   # In cli/main.py
   from .commands import mycommand
   app.command(name="my-command")(mycommand.my_command)
   ```

3. **Use Dependency Injection**:
   ```python
   container = ctx.obj
   config = container.config
   logger = container.logger
   ```

## Best Practices

1. **Use Type Hints**: Leverage Typer's automatic validation
2. **Rich Output**: Use console.print() for colored output
3. **Error Handling**: Use typer.Exit(1) for errors
4. **Help Text**: Provide detailed docstrings for commands
5. **Examples**: Include usage examples in docstrings
6. **Dependencies**: Inject via ServiceContainer
7. **Testing**: Use CliRunner for command testing

## Future Enhancements

- [ ] Add command aliases
- [ ] Add progress bars for long operations
- [ ] Add configuration wizard
- [ ] Add command completion
- [ ] Add logging to file via CLI option
- [ ] Add JSON output mode for scripting

## References

- [Typer Documentation](https://typer.tiangolo.com/)
- [Rich Documentation](https://rich.readthedocs.io/)
- [Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture/)
- [Dependency Injection in Python](https://python-dependency-injector.ets-labs.org/)
