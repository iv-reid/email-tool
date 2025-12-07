# MCP Integration Plan for Gmail Triage

## Overview

Integrate Model Context Protocol (MCP) server to expose Gmail Triage functionality to AI agents (Claude Desktop, etc.).

## Analysis of tmp/yourapp MCP Pattern

### Key Components

1. **mcp_server.py** - FastMCP server exposing tools via stdio
   - Uses `from mcp.server.fastmcp import FastMCP`
   - Decorators: `@mcp.tool()` for functions, `@mcp.resource()` for data
   - Runs via `mcp.run_stdio()` for local communication
   - Integrates with existing DI container (`build_services`)

2. **agent_view.py** - Textual TUI widget for visualizing agent calls
   - Shows real-time MCP tool invocations
   - Uses asyncio.Queue for event streaming
   - Updates terminal UI with timestamps

3. **mcp_integration.md** - Documentation and configuration
   - Example `mcp.json` for Claude Desktop
   - Security guidelines (stdio, validation, logging)

## Gmail Triage MCP Design

### Tools to Expose

#### 1. **triage_emails** - Main triage operation
```python
@mcp.tool()
async def triage_emails(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Max emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
) -> dict:
    """Triage emails for a Gmail account using LLM categorization.

    Returns summary of categorized emails.
    """
```

#### 2. **search_emails** - Search Gmail
```python
@mcp.tool()
async def search_emails(
    account: Annotated[str, "Account name from config"],
    query: Annotated[str, "Gmail search query"],
    max_results: Annotated[int, "Max results"] = 20
) -> dict:
    """Search emails in a Gmail account.

    Returns list of matching emails with metadata.
    """
```

#### 3. **list_accounts** - List configured accounts
```python
@mcp.tool()
def list_accounts() -> dict:
    """List all configured Gmail accounts.

    Returns account names, status, and configuration.
    """
```

#### 4. **get_account_stats** - Get account statistics
```python
@mcp.tool()
async def get_account_stats(
    account: Annotated[str, "Account name from config"]
) -> dict:
    """Get statistics for a Gmail account.

    Returns email counts by label, unread count, etc.
    """
```

#### 5. **verify_setup** - Verify account setup
```python
@mcp.tool()
async def verify_setup(
    account: Annotated[str, "Account name from config"]
) -> dict:
    """Verify Gmail API setup for an account.

    Checks credentials, token, and API connectivity.
    """
```

#### 6. **create_label** - Create Gmail label
```python
@mcp.tool()
async def create_label(
    account: Annotated[str, "Account name from config"],
    label_name: Annotated[str, "Label name to create"]
) -> dict:
    """Create a new Gmail label.

    Returns label ID and metadata.
    """
```

### Resources to Expose

#### 1. **ivai-gmail://status** - Server status
```python
@mcp.resource("ivai-gmail://status")
def status_resource() -> str:
    """Expose server and service status."""
```

#### 2. **ivai-gmail://config** - Configuration
```python
@mcp.resource("ivai-gmail://config")
def config_resource() -> str:
    """Expose sanitized configuration (no secrets)."""
```

#### 3. **ivai-gmail://categories** - Email categories
```python
@mcp.resource("ivai-gmail://categories")
def categories_resource() -> str:
    """Expose available email categories and their descriptions."""
```

### Streaming Tools (for long operations)

```python
@mcp.tool()
async def triage_emails_stream(
    account: str,
    max_emails: int = 10,
    dry_run: bool = True
):
    """Stream triage progress for real-time updates."""
    for i, result in enumerate(triage_process):
        yield f"Processing email {i+1}/{max_emails}: {result['subject']}"
```

## Implementation Plan

### Phase 1: Core MCP Server

**File**: `src/gmail_triage/mcp_server.py`

```python
from __future__ import annotations
import asyncio
from typing import Annotated
from mcp.server.fastmcp import FastMCP
from gmail_triage.runtime.di import build_container
from gmail_triage.config import Config

# Initialize MCP server
mcp = FastMCP("ivai-gmail")

# Load dependencies
container = build_container()
config = container.config
logger = container.logger

@mcp.tool()
async def triage_emails(
    account: Annotated[str, "Account name"],
    max_emails: Annotated[int, "Max emails"] = 10,
    dry_run: Annotated[bool, "Dry run mode"] = True
) -> dict:
    """Triage emails using LLM categorization."""
    # Implementation
    pass

@mcp.tool()
def list_accounts() -> dict:
    """List configured Gmail accounts."""
    accounts = config.get_accounts()
    return {
        "accounts": [
            {
                "name": acc["name"],
                "enabled": acc.get("enabled", True),
                "labels": list(acc["labels"].keys())
            }
            for acc in accounts
        ]
    }

@mcp.resource("ivai-gmail://status")
def status_resource() -> str:
    """Server status."""
    return "ok"

if __name__ == "__main__":
    mcp.run_stdio()
```

### Phase 2: Entry Point

**File**: `setup.py` (update)

```python
entry_points={
    "console_scripts": [
        "ivai-gmail=gmail_triage.cli.main:main",
        "ivai-gmail-mcp=gmail_triage.mcp_server:main",  # NEW
    ],
}
```

**File**: `src/gmail_triage/mcp_server.py` (add main function)

```python
def main():
    """Entry point for MCP server."""
    logger.info("Starting Gmail Triage MCP Server...")
    mcp.run_stdio()

if __name__ == "__main__":
    main()
```

### Phase 3: Configuration Example

**File**: `.mcp/config.example.json`

```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "ivai-gmail-mcp",
      "args": [],
      "env": {
        "CONFIG_PATH": "config.yaml"
      }
    }
  }
}
```

**File**: `claude_desktop_config.json` (example for Claude Desktop)

```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "C:\\Users\\YourUser\\AppData\\Local\\Programs\\Python\\Python311\\Scripts\\ivai-gmail-mcp.exe",
      "args": []
    }
  }
}
```

### Phase 4: Documentation

**File**: `MCP_INTEGRATION.md`

- Overview of MCP integration
- Available tools and resources
- Configuration examples
- Security considerations
- Usage examples with Claude Desktop

## Directory Structure

```
src/gmail_triage/
├── cli/                    # Existing CLI
├── mcp_server.py          # NEW: MCP server
├── mcp/                   # NEW: MCP-specific modules
│   ├── __init__.py
│   ├── tools.py           # MCP tool implementations
│   └── resources.py       # MCP resource implementations
└── ...
```

## Security Considerations

1. **Stdio Transport**: Use stdio for local-only communication
2. **Input Validation**: Validate all account names and parameters
3. **No Secrets in Resources**: Never expose credentials/tokens
4. **Rate Limiting**: Consider rate limits for API-heavy tools
5. **Logging**: Log all MCP tool invocations for audit trail
6. **Dry-Run Default**: Make dry_run=True the default for safety

## Dependencies

Add to `requirements.txt`:
```
mcp>=0.1.0
fastmcp>=0.1.0
```

## Testing Strategy

1. **Unit Tests**: Test each MCP tool independently
2. **Integration Tests**: Test MCP server with mock agents
3. **Manual Testing**: Test with Claude Desktop
4. **Error Handling**: Test invalid inputs, missing accounts, API errors

## Benefits

1. **AI Agent Integration**: Claude Desktop can trigger triage operations
2. **Automation**: Agents can schedule and orchestrate email management
3. **Monitoring**: Agents can check status and stats
4. **Extensibility**: Easy to add new tools for agent workflows
5. **Standard Protocol**: MCP is becoming industry standard

## Example Agent Workflows

### Workflow 1: Morning Email Triage
```
Agent: Check my personal Gmail
→ ivai-gmail MCP: get_account_stats(account="personal")
→ Result: 47 unread emails

Agent: Triage my personal emails
→ ivai-gmail MCP: triage_emails(account="personal", max_emails=50, dry_run=False)
→ Result: Categorized 47 emails (12 to_answer, 30 to_read, 5 to_hide)

Agent: Show me important emails
→ ivai-gmail MCP: search_emails(account="personal", query="label:ai/to_answer")
→ Result: 12 emails requiring action
```

### Workflow 2: Multi-Account Check
```
Agent: List all my email accounts
→ ivai-gmail MCP: list_accounts()
→ Result: personal, work, side-project

Agent: Check all accounts for urgent emails
→ ivai-gmail MCP: search_emails(account="personal", query="is:important is:unread")
→ ivai-gmail MCP: search_emails(account="work", query="is:important is:unread")
→ ivai-gmail MCP: search_emails(account="side-project", query="is:important is:unread")
```

## Implementation Steps

1. ✅ Analyze tmp/yourapp MCP pattern
2. ✅ Design Gmail Triage MCP tools and resources
3. ✅ Clean up root directory
4. ✅ Add MCP dependencies to requirements.txt
5. ✅ Create MCP module structure (mcp/, ui/)
6. ✅ Implement rate limiter with token bucket
7. ✅ Implement streaming utilities
8. ⏳ Create MCP tools implementations
9. ⏳ Create MCP resources implementations
10. ⏳ Create `src/gmail_triage/mcp_server.py`
11. ⏳ Add entry point to setup.py
12. ⏳ Create configuration examples
13. ⏳ Test with Claude Desktop
14. ⏳ Write documentation (MCP_INTEGRATION.md)
15. ⏳ Update README with MCP section

## Open Questions

1. **Should we implement a TUI for monitoring?** (like agent_view.py)
   - Pros: Visual feedback for MCP calls
   - Cons: Adds complexity, not needed for CLI-first users

2. **Rate limiting?**
   - Should we limit MCP tool calls to prevent API quota exhaustion?

3. **Authentication for MCP?**
   - Stdio is local-only, but should we add any auth layer?

4. **Streaming tools?**
   - Should triage operations stream progress or return all at once?

5. **Error recovery?**
   - How should MCP tools handle Gmail API errors?

## Next Steps

1. Install FastMCP: `pip install fastmcp mcp`
2. Create basic MCP server with list_accounts tool
3. Test with Claude Desktop integration
4. Iterate based on agent usage patterns
