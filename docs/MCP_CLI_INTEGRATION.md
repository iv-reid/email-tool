# MCP CLI Integration Summary

## Overview

Added MCP server commands to the main `ivai-gmail` CLI for a unified command-line experience.

## New CLI Commands

### `ivai-gmail mcp-server`

Starts the MCP server in stdio mode for AI agent integration.

**Usage:**
```bash
ivai-gmail mcp-server
ivai-gmail mcp-server --config config.local.yaml
```

**Features:**
- Stdio transport for local MCP clients
- All 7 MCP tools available
- Rate limiting enabled
- Streaming progress support

**Help:**
```bash
ivai-gmail mcp-server --help
```

### `ivai-gmail mcp-monitor`

Starts the MCP server with a real-time TUI monitoring interface.

**Usage:**
```bash
ivai-gmail mcp-monitor
ivai-gmail mcp-monitor --config config.local.yaml
```

**Features:**
- All MCP server capabilities
- Real-time TUI showing:
  - MCP tool calls with timestamps
  - Streaming operation progress
  - Statistics (calls, errors, rate limits)
- Keyboard shortcuts (q=quit, c=clear, r=refresh)

**Help:**
```bash
ivai-gmail mcp-monitor --help
```

## Claude Desktop Configuration

### Recommended: Using CLI Commands

**Windows:**
```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "ivai-gmail",
      "args": ["mcp-server"],
      "env": {
        "CONFIG_PATH": "C:\\path\\to\\your\\config.yaml"
      }
    }
  }
}
```

**macOS/Linux:**
```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "ivai-gmail",
      "args": ["mcp-server"],
      "env": {
        "CONFIG_PATH": "/path/to/your/config.yaml"
      }
    }
  }
}
```

**Benefits:**
- Simpler command syntax
- No need to find executable path
- Works across Python installations
- Easier to maintain

### Legacy: Using Standalone Executables

**Windows:**
```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "C:\\Users\\YourUser\\AppData\\Local\\Programs\\Python\\Python311\\Scripts\\ivai-gmail-mcp.exe",
      "args": [],
      "env": {
        "CONFIG_PATH": "C:\\path\\to\\your\\config.yaml"
      }
    }
  }
}
```

**Note:** Standalone executables (`ivai-gmail-mcp`, `ivai-gmail-mcp-monitor`) remain available for backward compatibility.

## Implementation Details

### File Structure
```
src/gmail_triage/
├── cli/
│   ├── main.py                    # Updated: Registered MCP commands
│   └── commands/
│       ├── mcp.py                 # New: MCP command implementations
│       ├── triage.py
│       └── setup.py
└── mcp_server.py                  # Existing: Wrapped by CLI commands
```

### How It Works

1. **CLI Command Layer** (`cli/commands/mcp.py`):
   - Provides user-friendly command interface
   - Shows rich help text with examples
   - Handles errors gracefully

2. **MCP Server Layer** (`mcp_server.py`):
   - Core MCP server implementation
   - Tool and resource registration
   - Rate limiting and streaming

3. **Integration**:
   - CLI commands import and call `mcp_server.main()` and `mcp_server.main_with_monitor()`
   - Config path passed through
   - Clean separation of concerns

## Testing

### Verify CLI Commands
```bash
# Check main help
ivai-gmail --help

# Check MCP server help
ivai-gmail mcp-server --help

# Check MCP monitor help
ivai-gmail mcp-monitor --help
```

### Test MCP Server
```bash
# Start server (press Ctrl+C to stop)
ivai-gmail mcp-server

# Start with monitor (press 'q' to quit)
ivai-gmail mcp-monitor
```

## Benefits

### For Users
1. **Single Command**: All functionality under `ivai-gmail`
2. **Better Discovery**: `--help` shows all available commands
3. **Consistency**: Same command pattern for all operations
4. **Easier Setup**: Simpler Claude Desktop configuration

### For Developers
1. **Maintainability**: Single entry point to update
2. **Testability**: Easier to test CLI commands
3. **Documentation**: Integrated help system
4. **Backward Compatibility**: Legacy executables still work

## Migration Guide

### From Standalone Executables

**Before:**
```bash
ivai-gmail-mcp
ivai-gmail-mcp-monitor
```

**After:**
```bash
ivai-gmail mcp-server
ivai-gmail mcp-monitor
```

### Claude Desktop Config

**Before:**
```json
{
  "command": "C:\\...\\ivai-gmail-mcp.exe",
  "args": []
}
```

**After:**
```json
{
  "command": "ivai-gmail",
  "args": ["mcp-server"]
}
```

## Complete Command Reference

```bash
# Email triage
ivai-gmail run                    # Interactive triage
ivai-gmail run --account personal # Triage specific account

# Account management
ivai-gmail list-accounts          # List all accounts
ivai-gmail setup work work@company.com  # Add new account
ivai-gmail verify                 # Verify credentials
ivai-gmail list-gcloud            # List gcloud accounts

# MCP server (NEW)
ivai-gmail mcp-server             # Start MCP server
ivai-gmail mcp-monitor            # Start with TUI monitor

# Global options
ivai-gmail --help                 # Show all commands
ivai-gmail --config path.yaml     # Use custom config
ivai-gmail --verbose              # Enable debug logging
```

## Related Documentation

- [README.md](../README.md) - Main project documentation
- [MCP_INTEGRATION.md](../MCP_INTEGRATION.md) - Complete MCP documentation
- [TYPER_CLI_GUIDE.md](../TYPER_CLI_GUIDE.md) - CLI reference guide
- [.mcp/README.md](../.mcp/README.md) - MCP configuration guide

## Commits

- `d4c9bf1` - feat: Add MCP server commands to main ivai-gmail CLI
- `91a2b2c` - docs: Update README with comprehensive CLI and MCP functionality

---

**Status**: ✅ Complete and Production-Ready

**Date**: 2025-10-26
