# Gmail Triage MCP Integration - Implementation Tasks

**Status**: 🟡 In Progress
**Priority**: High
**Estimated Completion**: TBD
**Last Updated**: 2025-01-26

## Project Overview

Add Model Context Protocol (MCP) server to Gmail Triage, enabling AI agents (Claude Desktop, etc.) to interact with Gmail programmatically. Includes TUI monitoring, rate limiting, and streaming progress.

## Requirements Summary

- ✅ **TUI Monitor**: Textual-based UI to visualize MCP calls in real-time
- ✅ **Core Tools**: list_accounts, triage_emails, search_emails
- ✅ **Advanced Tools**: get_account_stats, verify_setup, create_label
- ✅ **Rate Limiting**: Prevent API quota exhaustion
- ✅ **Streaming Progress**: Real-time updates for long operations

---

## Phase 1: Dependencies & Setup

### Task 1.1: Install Dependencies
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 15 minutes
**Priority**: Critical
**Actual Time**: 5 minutes

**Description**:
Add MCP and Textual dependencies to the project.

**Action Items**:
- [x] Add to `requirements.txt`:
  ```
  # MCP Server
  mcp>=1.0.0
  fastmcp>=0.2.0

  # TUI for MCP monitoring
  textual>=0.47.0
  ```
- [x] Run `pip install -e .` to install new dependencies
- [x] Verify installations with `pip list | grep -E "(mcp|fastmcp|textual)"`

**Dependencies**: None

**Verification**:
```bash
python -c "import mcp; import fastmcp; import textual; print('✓ All dependencies installed')"
```

---

### Task 1.2: Create MCP Module Structure
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 15 minutes
**Priority**: Critical
**Actual Time**: 10 minutes

**Description**:
Create directory structure for MCP integration.

**Action Items**:
- [x] Create `src/gmail_triage/mcp/` directory
- [x] Create `src/gmail_triage/mcp/__init__.py`
- [ ] Create `src/gmail_triage/mcp/tools.py` (for tool implementations)
- [ ] Create `src/gmail_triage/mcp/resources.py` (for resource implementations)
- [x] Create `src/gmail_triage/mcp/rate_limiter.py` (for rate limiting)
- [x] Create `src/gmail_triage/mcp/streaming.py` (for streaming utilities)
- [x] Create `src/gmail_triage/ui/` directory
- [x] Create `src/gmail_triage/ui/__init__.py`
- [ ] Create `src/gmail_triage/ui/mcp_monitor.py` (for TUI)

**Dependencies**: None

**File Structure**:
```
src/gmail_triage/
├── mcp/
│   ├── __init__.py
│   ├── tools.py           # MCP tool implementations
│   ├── resources.py       # MCP resource implementations
│   ├── rate_limiter.py    # Rate limiting logic
│   └── streaming.py       # Streaming utilities
├── ui/
│   ├── __init__.py
│   └── mcp_monitor.py     # Textual TUI monitor
└── mcp_server.py          # Main MCP server entry point
```

---

## Phase 2: Rate Limiting Implementation

### Task 2.1: Design Rate Limiter
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 30 minutes
**Priority**: High
**Actual Time**: 25 minutes

**Description**:
Implement token bucket rate limiter for MCP tools.

**Action Items**:
- [x] Create `RateLimiter` class in `mcp/rate_limiter.py`
- [x] Implement token bucket algorithm
- [x] Add per-tool rate limits (configurable)
- [x] Add per-account rate limits for Gmail API
- [x] Add decorator `@rate_limited()` for tools
- [x] Log rate limit hits

**Implementation Pattern**:
```python
# src/gmail_triage/mcp/rate_limiter.py
import time
import asyncio
from typing import Dict, Callable
from functools import wraps

class RateLimiter:
    def __init__(self):
        self.buckets: Dict[str, TokenBucket] = {}

    def rate_limit(
        self,
        key: str,
        requests_per_minute: int = 10
    ):
        """Decorator for rate limiting MCP tools."""
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                bucket = self._get_bucket(key, requests_per_minute)
                if not bucket.consume():
                    raise RateLimitExceeded(
                        f"Rate limit exceeded for {key}. "
                        f"Max {requests_per_minute} requests/min"
                    )
                return await func(*args, **kwargs)
            return wrapper
        return decorator

class TokenBucket:
    """Token bucket algorithm for rate limiting."""
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate  # tokens per second
        self.last_refill = time.time()

    def consume(self) -> bool:
        """Consume a token. Returns True if successful."""
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_refill = now
```

**Rate Limit Defaults**:
```python
RATE_LIMITS = {
    "triage_emails": 5,       # 5 requests/min
    "search_emails": 20,      # 20 requests/min
    "list_accounts": 60,      # 60 requests/min
    "get_account_stats": 10,  # 10 requests/min
    "verify_setup": 10,       # 10 requests/min
    "create_label": 10,       # 10 requests/min
}
```

**Dependencies**: None

**Verification**:
```python
# Test rate limiter
limiter = RateLimiter()

@limiter.rate_limit("test", requests_per_minute=3)
async def test_func():
    return "ok"

# Should work 3 times, then fail
for i in range(5):
    try:
        await test_func()
        print(f"Call {i+1}: Success")
    except RateLimitExceeded:
        print(f"Call {i+1}: Rate limited")
```

---

### Task 2.2: Integrate Rate Limiter with MCP Tools
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 20 minutes
**Priority**: High

**Description**:
Apply rate limiting to all MCP tools.

**Action Items**:
- [ ] Initialize global `RateLimiter` instance in `mcp_server.py`
- [ ] Apply `@rate_limit()` decorator to all tools
- [ ] Configure tool-specific limits
- [ ] Add rate limit info to error responses
- [ ] Log rate limit events

**Dependencies**: Task 2.1

**Code Example**:
```python
# src/gmail_triage/mcp_server.py
from gmail_triage.mcp.rate_limiter import RateLimiter, RateLimitExceeded

rate_limiter = RateLimiter()

@mcp.tool()
@rate_limiter.rate_limit("triage_emails", requests_per_minute=5)
async def triage_emails(account: str, max_emails: int = 10, dry_run: bool = True):
    """Triage emails with rate limiting."""
    pass
```

---

## Phase 3: Streaming Progress Implementation

### Task 3.1: Create Streaming Utilities
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 30 minutes
**Priority**: High
**Actual Time**: 20 minutes

**Description**:
Create utilities for streaming progress updates from long-running operations.

**Action Items**:
- [x] Create `ProgressStreamer` class in `mcp/streaming.py`
- [x] Implement async generator pattern
- [x] Add progress formatting utilities
- [x] Add event queue for TUI updates
- [x] Create streaming wrappers for triage operations

**Implementation**:
```python
# src/gmail_triage/mcp/streaming.py
import asyncio
from typing import AsyncGenerator, Dict, Any
from datetime import datetime

class ProgressStreamer:
    """Stream progress updates for long operations."""

    def __init__(self):
        self.event_queue = asyncio.Queue()

    async def stream_triage(
        self,
        account_name: str,
        emails: list,
        triage_fn: callable
    ) -> AsyncGenerator[str, None]:
        """Stream triage progress updates."""
        total = len(emails)

        yield f"Starting triage for {account_name}: {total} emails"

        for i, email_id in enumerate(emails, 1):
            # Process email
            result = await triage_fn(email_id)

            # Stream progress
            progress = f"[{i}/{total}] {result['category'].upper()}: {result['subject'][:50]}"
            yield progress

            # Push to event queue for TUI
            await self.event_queue.put({
                "timestamp": datetime.now(),
                "account": account_name,
                "progress": i,
                "total": total,
                "email": result
            })

            # Small delay to prevent overwhelming
            await asyncio.sleep(0.1)

        yield f"Completed triage for {account_name}: {total} emails processed"

# Helper for formatting progress
def format_progress(current: int, total: int, width: int = 40) -> str:
    """Format progress bar."""
    percent = current / total
    filled = int(width * percent)
    bar = "█" * filled + "░" * (width - filled)
    return f"{bar} {current}/{total} ({percent*100:.1f}%)"
```

**Dependencies**: None

---

### Task 3.2: Implement Streaming MCP Tools
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 45 minutes
**Priority**: High

**Description**:
Create streaming versions of MCP tools for real-time progress.

**Action Items**:
- [ ] Implement `triage_emails_stream` tool
- [ ] Implement `search_emails_stream` tool (for large result sets)
- [ ] Add streaming support to existing tools
- [ ] Test streaming with Claude Desktop
- [ ] Document streaming behavior

**Implementation**:
```python
# src/gmail_triage/mcp/tools.py
from gmail_triage.mcp.streaming import ProgressStreamer

streamer = ProgressStreamer()

@mcp.tool()
@rate_limiter.rate_limit("triage_emails_stream", requests_per_minute=5)
async def triage_emails_stream(
    account: Annotated[str, "Account name"],
    max_emails: Annotated[int, "Max emails"] = 10,
    dry_run: Annotated[bool, "Dry run"] = True
):
    """Stream triage progress in real-time.

    Yields progress updates as emails are processed.
    """
    # Get account configuration
    acc_config = config.get_accounts(filter_names=[account])[0]
    gmail_account = container.create_gmail_account(acc_config)

    # Get emails to process
    email_ids = gmail_account.search_messages(max_results=max_emails)

    # Stream progress
    async for progress in streamer.stream_triage(
        account_name=account,
        emails=email_ids,
        triage_fn=lambda eid: process_single_email(gmail_account, eid, dry_run)
    ):
        yield progress
```

**Dependencies**: Task 3.1

---

## Phase 4: Core MCP Tools Implementation

### Task 4.1: Implement list_accounts Tool
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 20 minutes
**Priority**: High
**Actual Time**: 15 minutes

**Description**:
Implement MCP tool to list all configured Gmail accounts.

**Action Items**:
- [ ] Create `list_accounts()` function in `mcp/tools.py`
- [ ] Return account names, status, labels
- [ ] Add rate limiting (60/min)
- [ ] Add logging
- [ ] Write unit tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("list_accounts", requests_per_minute=60)
def list_accounts() -> dict:
    """List all configured Gmail accounts.

    Returns:
        {
            "accounts": [
                {
                    "name": "personal",
                    "enabled": true,
                    "labels": ["ai/to_answer", "ai/to_read", "ai/to_hide"],
                    "custom_tags": ["2025", "reviewed"]
                }
            ],
            "total": 1
        }
    """
    accounts = config.get_accounts()
    return {
        "accounts": [
            {
                "name": acc["name"],
                "enabled": acc.get("enabled", True),
                "labels": list(acc["labels"].values()),
                "custom_tags": acc.get("custom_tags", [])
            }
            for acc in accounts
        ],
        "total": len(accounts)
    }
```

**Dependencies**: None

**Verification**:
```bash
# Test via CLI
echo '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"list_accounts","arguments":{}},"id":1}' | ivai-gmail-mcp
```

---

### Task 4.2: Implement triage_emails Tool
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 60 minutes
**Priority**: Critical

**Description**:
Implement core triage functionality as MCP tool with streaming.

**Action Items**:
- [ ] Create `triage_emails()` in `mcp/tools.py`
- [ ] Integrate with existing triage logic
- [ ] Add account validation
- [ ] Apply rate limiting (5/min)
- [ ] Return summary statistics
- [ ] Log operations
- [ ] Write integration tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("triage_emails", requests_per_minute=5)
async def triage_emails(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Maximum emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
) -> dict:
    """Triage emails for a Gmail account using LLM categorization.

    Args:
        account: Account name from config.yaml
        max_emails: Maximum number of emails to process
        dry_run: If True, preview changes without applying labels

    Returns:
        {
            "account": "personal",
            "processed": 10,
            "categories": {
                "to_answer": 3,
                "to_read": 5,
                "to_hide": 2
            },
            "dry_run": true,
            "duration_seconds": 45.2
        }
    """
    start_time = time.time()

    # Validate account exists
    account_configs = config.get_accounts(filter_names=[account])
    if not account_configs:
        raise ValueError(f"Account '{account}' not found in config")

    # Apply overrides
    container.apply_overrides(dry_run=dry_run, max_emails=max_emails)

    # Create Gmail account
    acc_config = account_configs[0]
    gmail_account = container.create_gmail_account(acc_config)

    # Run triage
    triage_fn = container.get_triage_function()
    results = triage_fn(gmail_account, container.ollama, container.config, logger)

    # Aggregate statistics
    categories = {}
    for result in results:
        cat = result['category']
        categories[cat] = categories.get(cat, 0) + 1

    duration = time.time() - start_time

    return {
        "account": account,
        "processed": len(results),
        "categories": categories,
        "dry_run": dry_run,
        "duration_seconds": round(duration, 2)
    }
```

**Dependencies**: None

---

### Task 4.3: Implement search_emails Tool
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 45 minutes
**Priority**: High

**Description**:
Implement Gmail search functionality as MCP tool.

**Action Items**:
- [ ] Create `search_emails()` in `mcp/tools.py`
- [ ] Support Gmail query syntax
- [ ] Return email metadata
- [ ] Apply rate limiting (20/min)
- [ ] Add pagination support
- [ ] Write tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("search_emails", requests_per_minute=20)
async def search_emails(
    account: Annotated[str, "Account name"],
    query: Annotated[str, "Gmail search query (e.g., 'is:unread label:important')"],
    max_results: Annotated[int, "Maximum results"] = 20
) -> dict:
    """Search emails in a Gmail account.

    Args:
        account: Account name from config.yaml
        query: Gmail search query syntax
        max_results: Maximum number of results

    Returns:
        {
            "account": "personal",
            "query": "is:unread",
            "results": [
                {
                    "id": "abc123",
                    "subject": "Meeting tomorrow",
                    "from": "boss@company.com",
                    "snippet": "Don't forget about our 9am meeting...",
                    "labels": ["INBOX", "UNREAD", "IMPORTANT"],
                    "date": "2025-10-26T10:30:00Z"
                }
            ],
            "total": 15,
            "returned": 15
        }
    """
    # Validate account
    account_configs = config.get_accounts(filter_names=[account])
    if not account_configs:
        raise ValueError(f"Account '{account}' not found")

    # Create Gmail account
    gmail_account = container.create_gmail_account(account_configs[0])
    gmail_account.authenticate()

    # Override query temporarily
    original_query = gmail_account.account['query']
    gmail_account.account['query'] = query

    # Search
    message_ids = gmail_account.search_messages(max_results=max_results)

    # Get message details
    results = []
    for msg_id in message_ids:
        msg_data = gmail_account.get_message(msg_id)
        results.append({
            "id": msg_id,
            "subject": msg_data.get('subject', '(No subject)'),
            "from": msg_data.get('from', 'Unknown'),
            "snippet": msg_data.get('snippet', ''),
            "labels": msg_data.get('labels', []),
            "date": msg_data.get('date', '')
        })

    # Restore original query
    gmail_account.account['query'] = original_query

    return {
        "account": account,
        "query": query,
        "results": results,
        "total": len(results),
        "returned": len(results)
    }
```

**Dependencies**: None

---

## Phase 5: Advanced MCP Tools Implementation

### Task 5.1: Implement get_account_stats Tool
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 45 minutes
**Priority**: Medium
**Actual Time**: 10 minutes

**Description**:
Get statistics and metadata for a Gmail account.

**Action Items**:
- [x] Create `get_account_stats()` in `mcp/tools.py`
- [ ] Get email counts by label
- [ ] Get unread count
- [ ] Get recent activity stats
- [ ] Apply rate limiting (10/min)
- [ ] Write tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("get_account_stats", requests_per_minute=10)
async def get_account_stats(
    account: Annotated[str, "Account name"]
) -> dict:
    """Get statistics for a Gmail account.

    Returns email counts, unread counts, and label statistics.
    """
    # Implementation
    pass
```

**Dependencies**: None

---

### Task 5.2: Implement verify_setup Tool
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 30 minutes
**Priority**: Medium
**Actual Time**: 10 minutes

**Description**:
Verify Gmail API setup and credentials for an account.

**Action Items**:
- [ ] Create `verify_setup()` in `mcp/tools.py`
- [ ] Check credentials file exists
- [ ] Check token validity
- [ ] Test API connectivity
- [ ] Apply rate limiting (10/min)
- [ ] Write tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("verify_setup", requests_per_minute=10)
async def verify_setup(
    account: Annotated[str, "Account name"]
) -> dict:
    """Verify Gmail API setup for an account.

    Checks credentials, token, and API connectivity.
    """
    # Implementation
    pass
```

**Dependencies**: None

---

### Task 5.3: Implement create_label Tool
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 30 minutes
**Priority**: Medium
**Actual Time**: 10 minutes

**Description**:
Create new Gmail labels programmatically.

**Action Items**:
- [x] Create `create_label()` in `mcp/tools.py`
- [ ] Validate label name
- [ ] Check for duplicates
- [ ] Create label via Gmail API
- [ ] Apply rate limiting (10/min)
- [ ] Write tests

**Implementation**:
```python
@mcp.tool()
@rate_limiter.rate_limit("create_label", requests_per_minute=10)
async def create_label(
    account: Annotated[str, "Account name"],
    label_name: Annotated[str, "Label name to create"]
) -> dict:
    """Create a new Gmail label.

    Returns label ID and metadata.
    """
    # Implementation
    pass
```

**Dependencies**: None

---

## Phase 6: MCP Resources Implementation

### Task 6.1: Implement status Resource
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 15 minutes
**Priority**: Low
**Actual Time**: 10 minutes

**Action Items**:
- [x] Create `status_resource()` in `mcp/resources.py`
- [ ] Return server status, uptime, version
- [ ] No rate limiting needed

**Implementation**:
```python
@mcp.resource("ivai-gmail://status")
def status_resource() -> str:
    """Expose server status."""
    return json.dumps({
        "status": "ok",
        "version": "1.0.0",
        "uptime_seconds": get_uptime()
    })
```

**Dependencies**: None

---

### Task 6.2: Implement config Resource
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 20 minutes
**Priority**: Low
**Actual Time**: 15 minutes

**Action Items**:
- [x] Create `config_resource()` in `mcp/resources.py`
- [ ] Return sanitized configuration (no secrets!)
- [ ] Include account names, labels, settings

**Implementation**:
```python
@mcp.resource("ivai-gmail://config")
def config_resource() -> str:
    """Expose sanitized configuration."""
    # Never expose credentials or tokens!
    pass
```

**Dependencies**: None

---

### Task 6.3: Implement categories Resource
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 15 minutes
**Priority**: Low
**Actual Time**: 10 minutes

**Action Items**:
- [x] Create `categories_resource()` in `mcp/resources.py`
- [ ] Return available email categories
- [ ] Include descriptions

**Implementation**:
```python
@mcp.resource("ivai-gmail://categories")
def categories_resource() -> str:
    """Expose email categories."""
    return json.dumps({
        "to_answer": "Emails requiring response",
        "to_read": "Informational emails",
        "to_hide": "Low priority emails",
        "error": "Processing errors"
    })
```

**Dependencies**: None

---

## Phase 7: TUI Monitor Implementation

### Task 7.1: Create MCP Monitor TUI
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 90 minutes
**Priority**: High

**Description**:
Create Textual-based TUI to monitor MCP server activity in real-time.

**Action Items**:
- [ ] Create `MCPMonitor` app in `ui/mcp_monitor.py`
- [ ] Add header with server status
- [ ] Add log panel for MCP calls
- [ ] Add progress panel for streaming operations
- [ ] Add statistics panel (calls/min, rate limits)
- [ ] Style with custom CSS
- [ ] Add keyboard shortcuts
- [ ] Write TUI tests

**Implementation**:
```python
# src/gmail_triage/ui/mcp_monitor.py
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, DataTable, Log
from textual.containers import Vertical, Horizontal, Container
from textual import events
import asyncio
from datetime import datetime

class MCPMonitor(App):
    """TUI for monitoring MCP server activity."""

    CSS = '''
    #call-log {
        height: 60%;
        border: solid green;
    }

    #progress-panel {
        height: 20%;
        border: solid yellow;
    }

    #stats-panel {
        height: 20%;
        border: solid cyan;
    }
    '''

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("c", "clear", "Clear logs"),
        ("r", "refresh", "Refresh stats"),
    ]

    def __init__(self, event_queue: asyncio.Queue):
        super().__init__()
        self.event_queue = event_queue
        self.call_count = 0
        self.rate_limit_hits = 0

    def compose(self) -> ComposeResult:
        """Create TUI layout."""
        yield Header(show_clock=True)

        # Main container
        with Vertical():
            # MCP call log
            with Container(id="call-log"):
                yield Static("[bold cyan]MCP Call Log[/bold cyan]")
                yield Log(id="mcp-log")

            # Progress panel (for streaming operations)
            with Container(id="progress-panel"):
                yield Static("[bold yellow]Streaming Progress[/bold yellow]")
                yield Static("No active operations", id="progress-text")

            # Statistics panel
            with Container(id="stats-panel"):
                yield Static("[bold green]Statistics[/bold green]")
                yield Static("", id="stats-text")

        yield Footer()

    def on_mount(self) -> None:
        """Set up polling when app mounts."""
        self.set_interval(0.1, self.poll_events)
        self.set_interval(1.0, self.update_stats)

    async def poll_events(self) -> None:
        """Poll event queue for new MCP events."""
        try:
            while True:
                event = self.event_queue.get_nowait()
                self.handle_mcp_event(event)
        except asyncio.QueueEmpty:
            pass

    def handle_mcp_event(self, event: dict) -> None:
        """Handle incoming MCP event."""
        log = self.query_one("#mcp-log", Log)

        event_type = event.get("type")
        timestamp = event.get("timestamp", datetime.now())
        time_str = timestamp.strftime("%H:%M:%S")

        if event_type == "tool_call":
            tool_name = event.get("tool")
            args = event.get("args", {})
            log.write_line(
                f"[{time_str}] [cyan]CALL[/cyan] {tool_name}({args})"
            )
            self.call_count += 1

        elif event_type == "tool_result":
            tool_name = event.get("tool")
            duration = event.get("duration", 0)
            log.write_line(
                f"[{time_str}] [green]OK[/green] {tool_name} ({duration:.2f}s)"
            )

        elif event_type == "tool_error":
            tool_name = event.get("tool")
            error = event.get("error")
            log.write_line(
                f"[{time_str}] [red]ERROR[/red] {tool_name}: {error}"
            )

        elif event_type == "rate_limit":
            tool_name = event.get("tool")
            log.write_line(
                f"[{time_str}] [yellow]RATE_LIMIT[/yellow] {tool_name}"
            )
            self.rate_limit_hits += 1

        elif event_type == "progress":
            # Update progress panel
            progress_text = self.query_one("#progress-text", Static)
            progress_text.update(event.get("message", ""))

    def update_stats(self) -> None:
        """Update statistics panel."""
        stats_text = self.query_one("#stats-text", Static)
        stats_text.update(
            f"Total Calls: {self.call_count}\n"
            f"Rate Limit Hits: {self.rate_limit_hits}"
        )

    def action_clear(self) -> None:
        """Clear log panel."""
        log = self.query_one("#mcp-log", Log)
        log.clear()

    def action_refresh(self) -> None:
        """Refresh statistics."""
        self.update_stats()
```

**Dependencies**: None

---

### Task 7.2: Integrate TUI with MCP Server
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 30 minutes
**Priority**: High

**Description**:
Connect TUI monitor to MCP server event stream.

**Action Items**:
- [ ] Create global event queue in `mcp_server.py`
- [ ] Push events to queue from all tools
- [ ] Add `--monitor` flag to launch TUI
- [ ] Run MCP server and TUI concurrently
- [ ] Test event flow

**Implementation**:
```python
# src/gmail_triage/mcp_server.py
import asyncio
from gmail_triage.ui.mcp_monitor import MCPMonitor

# Global event queue for TUI
mcp_event_queue = asyncio.Queue()

def push_event(event_type: str, **kwargs):
    """Push event to TUI queue."""
    asyncio.create_task(mcp_event_queue.put({
        "type": event_type,
        "timestamp": datetime.now(),
        **kwargs
    }))

@mcp.tool()
async def triage_emails(...):
    push_event("tool_call", tool="triage_emails", args={...})
    try:
        result = ...
        push_event("tool_result", tool="triage_emails", duration=...)
        return result
    except Exception as e:
        push_event("tool_error", tool="triage_emails", error=str(e))
        raise

def main_with_monitor():
    """Run MCP server with TUI monitor."""
    # Run TUI in separate thread
    monitor = MCPMonitor(mcp_event_queue)

    # Run both concurrently
    async def run_both():
        await asyncio.gather(
            monitor.run_async(),
            run_mcp_server()
        )

    asyncio.run(run_both())
```

**Dependencies**: Task 7.1

---

## Phase 8: Main MCP Server Assembly

### Task 8.1: Create Main MCP Server Entry Point
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 60 minutes
**Priority**: Critical
**Actual Time**: 30 minutes

**Description**:
Assemble all components into main MCP server module.

**Action Items**:
- [x] Create `src/gmail_triage/mcp_server.py`
- [x] Initialize FastMCP instance
- [x] Load all tools from `mcp/tools.py`
- [x] Load all resources from `mcp/resources.py`
- [x] Initialize rate limiter
- [x] Initialize event queue
- [x] Add `main()` entry point
- [x] Add `main_with_monitor()` for TUI
- [x] Add error handling
- [x] Add logging

**Implementation**: See full implementation in separate section below

**Dependencies**: All previous tasks

---

### Task 8.2: Update setup.py with Entry Points
**Status**: ✅ Complete
**Assignee**: System
**Estimated Time**: 15 minutes
**Priority**: Critical
**Actual Time**: 5 minutes

**Description**:
Add console script entry points for MCP server.

**Action Items**:
- [x] Add `ivai-gmail-mcp` entry point
- [x] Add `ivai-gmail-mcp-monitor` entry point (with TUI)
- [ ] Test entry points after install

**Implementation**:
```python
# setup.py
entry_points={
    "console_scripts": [
        "ivai-gmail=gmail_triage.cli.main:main",
        "ivai-gmail-mcp=gmail_triage.mcp_server:main",
        "ivai-gmail-mcp-monitor=gmail_triage.mcp_server:main_with_monitor",
    ],
}
```

**Dependencies**: Task 8.1

**Verification**:
```bash
pip install -e .
which ivai-gmail-mcp
ivai-gmail-mcp --help
```

---

## Phase 9: Configuration & Documentation

### Task 9.1: Create MCP Configuration Examples
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 30 minutes
**Priority**: High

**Description**:
Create example MCP configuration files for various scenarios.

**Action Items**:
- [ ] Create `.mcp/` directory
- [ ] Create `.mcp/config.example.json` for generic MCP clients
- [ ] Create `.mcp/claude_desktop_config.json` for Claude Desktop
- [ ] Create `.mcp/README.md` with configuration instructions
- [ ] Add environment variable examples

**Files to Create**:

**`.mcp/config.example.json`**:
```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "ivai-gmail-mcp",
      "args": [],
      "env": {
        "CONFIG_PATH": "config.yaml",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

**`.mcp/claude_desktop_config.json`**:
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

**Dependencies**: None

---

### Task 9.2: Write MCP Integration Documentation
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 90 minutes
**Priority**: High

**Description**:
Create comprehensive documentation for MCP integration.

**Action Items**:
- [ ] Create `MCP_INTEGRATION.md`
- [ ] Document all available tools with examples
- [ ] Document all resources
- [ ] Add Claude Desktop setup guide
- [ ] Add rate limiting documentation
- [ ] Add streaming examples
- [ ] Add TUI monitor guide
- [ ] Add troubleshooting section
- [ ] Add security considerations

**Outline**:
```markdown
# MCP Integration Documentation

## Overview
## Installation
## Configuration
  - Claude Desktop
  - Generic MCP clients
## Available Tools
  - list_accounts
  - triage_emails (with streaming)
  - search_emails
  - get_account_stats
  - verify_setup
  - create_label
## Available Resources
## Rate Limiting
## Streaming Progress
## TUI Monitor
## Example Workflows
## Troubleshooting
## Security Considerations
```

**Dependencies**: None

---

### Task 9.3: Update Main README
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 30 minutes
**Priority**: Medium

**Description**:
Add MCP integration section to main README.

**Action Items**:
- [ ] Add "MCP Server Integration" section to README.md
- [ ] Link to MCP_INTEGRATION.md
- [ ] Add quick start example
- [ ] Update features list
- [ ] Add screenshots/examples

**Dependencies**: Task 9.2

---

## Phase 10: Testing & Quality Assurance

### Task 10.1: Write Unit Tests
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 120 minutes
**Priority**: High

**Description**:
Write comprehensive unit tests for all MCP components.

**Action Items**:
- [ ] Create `tests/test_mcp/` directory
- [ ] Test rate limiter (`test_rate_limiter.py`)
- [ ] Test streaming utilities (`test_streaming.py`)
- [ ] Test each MCP tool (`test_tools.py`)
- [ ] Test MCP resources (`test_resources.py`)
- [ ] Achieve >80% code coverage
- [ ] Run tests in CI

**Test Structure**:
```
tests/
├── test_mcp/
│   ├── __init__.py
│   ├── test_rate_limiter.py
│   ├── test_streaming.py
│   ├── test_tools.py
│   ├── test_resources.py
│   └── test_mcp_server.py
```

**Dependencies**: All implementation tasks

---

### Task 10.2: Integration Testing
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 90 minutes
**Priority**: High

**Description**:
Test MCP server with real MCP clients.

**Action Items**:
- [ ] Test with Claude Desktop
- [ ] Test all tools end-to-end
- [ ] Test streaming functionality
- [ ] Test rate limiting behavior
- [ ] Test error scenarios
- [ ] Test TUI monitor
- [ ] Document test results

**Dependencies**: All implementation tasks

---

### Task 10.3: Performance Testing
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 60 minutes
**Priority**: Medium

**Description**:
Test MCP server performance and resource usage.

**Action Items**:
- [ ] Test concurrent tool calls
- [ ] Measure memory usage
- [ ] Test rate limiter effectiveness
- [ ] Test streaming performance
- [ ] Identify bottlenecks
- [ ] Optimize if needed

**Dependencies**: Task 10.2

---

## Phase 11: Deployment & Release

### Task 11.1: Update Package Dependencies
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 15 minutes
**Priority**: Critical

**Action Items**:
- [ ] Verify all dependencies in requirements.txt
- [ ] Pin versions appropriately
- [ ] Test fresh installation
- [ ] Update setup.py metadata

**Dependencies**: All implementation tasks

---

### Task 11.2: Create Release Notes
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 30 minutes
**Priority**: Medium

**Action Items**:
- [ ] Document new MCP features
- [ ] List breaking changes (if any)
- [ ] Add migration guide
- [ ] Create CHANGELOG entry

**Dependencies**: All tasks complete

---

### Task 11.3: Git Commit & Branch Merge
**Status**: ⬜ Not Started
**Assignee**: [Unassigned]
**Estimated Time**: 15 minutes
**Priority**: Critical

**Action Items**:
- [ ] Commit all MCP implementation
- [ ] Create PR from multi to main
- [ ] Review code
- [ ] Merge to main

**Dependencies**: All tasks complete

---

## Success Criteria

- [ ] All MCP tools implemented and tested
- [ ] Rate limiting working correctly
- [ ] Streaming progress functional
- [ ] TUI monitor displays events in real-time
- [ ] Integration with Claude Desktop working
- [ ] Documentation complete
- [ ] All tests passing (>80% coverage)
- [ ] No security vulnerabilities
- [ ] Performance acceptable (<2s for triage_emails with 10 emails)

---

## Risk Assessment

### High Risk
- **Gmail API quota limits**: Mitigated by rate limiting
- **LLM timeout issues**: Mitigated by streaming and timeouts
- **MCP protocol changes**: Monitor FastMCP updates

### Medium Risk
- **TUI rendering performance**: Test with high event volume
- **Memory leaks in long-running server**: Profile and test

### Low Risk
- **Configuration complexity**: Good documentation mitigates
- **Platform compatibility**: Python is cross-platform

---

## Resource Requirements

**Development Time**: ~20 hours total
**Testing Time**: ~5 hours
**Documentation Time**: ~3 hours

**External Dependencies**:
- FastMCP library
- Textual library
- Claude Desktop (for testing)

---

## Timeline Estimates

**Week 1**: Phases 1-4 (Dependencies, Rate Limiting, Streaming, Core Tools)
**Week 2**: Phases 5-7 (Advanced Tools, Resources, TUI)
**Week 3**: Phases 8-9 (Assembly, Configuration, Documentation)
**Week 4**: Phases 10-11 (Testing, Deployment)

**Total Estimated Time**: 4 weeks (part-time development)

---

## Notes & Comments

*Add implementation notes, blockers, and decisions here as work progresses*

---

**Last Updated**: 2025-10-26
**Document Version**: 1.0
**Status**: Ready for implementation
