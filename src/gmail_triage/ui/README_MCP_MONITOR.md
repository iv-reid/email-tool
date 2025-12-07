# MCP Monitor TUI

Real-time terminal UI for monitoring MCP (Model Context Protocol) server activity in Gmail Triage.

## Overview

The MCP Monitor is a Textual-based terminal user interface that provides real-time visualization of:
- MCP tool calls and their results
- Streaming progress for long-running operations
- Server statistics (call counts, rate limits, errors)
- Rate limit hits and errors

## Features

### 1. Header with Clock
- Shows current time
- Application title

### 2. Call Log Panel (60% height)
- Real-time display of all MCP events
- Color-coded event types:
  - **CALL** (cyan): Tool invocation
  - **OK** (green): Successful completion
  - **ERROR** (red): Error occurred
  - **RATE_LIMIT** (yellow): Rate limit exceeded
  - **PROGRESS** (blue): Streaming progress update
- Timestamps for all events
- Rich markup for better readability

### 3. Progress Panel (20% height)
- Shows active streaming operations
- Visual progress bars (█████░░░░░)
- Percentage and count display (e.g., 7/10 70%)
- Real-time status messages

### 4. Statistics Panel (20% height)
- Server uptime
- Total calls made
- Success/error counts
- Rate limit hits
- Calls per minute
- Tool-specific breakdown

### 5. Footer with Keyboard Shortcuts
- **q**: Quit the application
- **c**: Clear log panel
- **r**: Refresh statistics

## Usage

### Basic Usage

```python
import asyncio
from gmail_triage.ui import run_monitor

async def main():
    # Create event queue
    event_queue = asyncio.Queue()

    # Run the monitor
    await run_monitor(event_queue)

asyncio.run(main())
```

### Integration with MCP Server

```python
import asyncio
from datetime import datetime
from gmail_triage.ui import run_monitor

# Global event queue
mcp_event_queue = asyncio.Queue()

def push_event(event_type: str, **kwargs):
    """Push event to monitor."""
    asyncio.create_task(
        mcp_event_queue.put({
            "type": event_type,
            "timestamp": datetime.now(),
            **kwargs
        })
    )

async def run_with_monitor():
    # Start monitor
    monitor_task = asyncio.create_task(run_monitor(mcp_event_queue))

    # Your MCP server code here...
    # Push events as they occur

    await monitor_task

asyncio.run(run_with_monitor())
```

## Event Types

### 1. `tool_call` - Tool Invocation

Sent when an MCP tool is called.

```python
await event_queue.put({
    "type": "tool_call",
    "timestamp": datetime.now(),
    "tool": "triage_emails",
    "args": {
        "account": "personal",
        "max_emails": 10,
        "dry_run": True
    }
})
```

### 2. `tool_result` - Successful Result

Sent when a tool completes successfully.

```python
await event_queue.put({
    "type": "tool_result",
    "timestamp": datetime.now(),
    "tool": "triage_emails",
    "duration": 5.2,  # seconds
    "summary": "10 emails processed"  # optional
})
```

### 3. `tool_error` - Error Occurred

Sent when a tool encounters an error.

```python
await event_queue.put({
    "type": "tool_error",
    "timestamp": datetime.now(),
    "tool": "search_emails",
    "error": "Account 'work' not found in config"
})
```

### 4. `rate_limit` - Rate Limit Hit

Sent when a rate limit is exceeded.

```python
await event_queue.put({
    "type": "rate_limit",
    "timestamp": datetime.now(),
    "tool": "triage_emails",
    "limit": "5 requests/min"  # optional
})
```

### 5. `progress` - Streaming Progress Update

Sent during long-running operations to show progress.

```python
await event_queue.put({
    "type": "progress",
    "timestamp": datetime.now(),
    "stream_id": "triage_personal",  # unique identifier for this stream
    "message": "Processing email 5/10",
    "current": 5,
    "total": 10
})
```

## Example: Wrapping MCP Tools

Here's how to wrap an MCP tool to emit events:

```python
import asyncio
from datetime import datetime
from functools import wraps

def with_monitoring(tool_name: str):
    """Decorator to add monitoring to MCP tools."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = datetime.now()

            # Push tool call event
            push_event(
                "tool_call",
                tool=tool_name,
                args=kwargs
            )

            try:
                # Execute the tool
                result = await func(*args, **kwargs)

                # Calculate duration
                duration = (datetime.now() - start_time).total_seconds()

                # Push success event
                push_event(
                    "tool_result",
                    tool=tool_name,
                    duration=duration
                )

                return result

            except Exception as e:
                # Push error event
                push_event(
                    "tool_error",
                    tool=tool_name,
                    error=str(e)
                )
                raise

        return wrapper
    return decorator

# Usage
@with_monitoring("triage_emails")
async def triage_emails(account: str, max_emails: int = 10):
    # Tool implementation...
    pass
```

## Running the Example

An example integration is provided in `example_integration.py`:

```bash
python -m gmail_triage.ui.example_integration
```

This will:
1. Start the MCP Monitor
2. Simulate various MCP events (tool calls, progress, errors, rate limits)
3. Display everything in real-time

## Keyboard Shortcuts

| Key | Action | Description |
|-----|--------|-------------|
| `q` | Quit | Exit the application |
| `c` | Clear Logs | Clear the call log panel |
| `r` | Refresh Stats | Manually refresh statistics |

## Visual Layout

```
┌─────────────────────────────────────────┐
│ MCP Monitor            🕐 10:30:45      │  Header
├─────────────────────────────────────────┤
│ MCP Call Log                            │
│ ┌─────────────────────────────────────┐ │
│ │ [10:30:40] CALL triage_emails()     │ │  60%
│ │ [10:30:42] PROGRESS [5/10] ...      │ │  Height
│ │ [10:30:45] OK triage_emails (5.2s)  │ │
│ └─────────────────────────────────────┘ │
├─────────────────────────────────────────┤
│ Streaming Progress                      │
│ ┌─────────────────────────────────────┐ │
│ │ triage_personal:                    │ │  20%
│ │ ███████████░░░ 7/10 (70%)          │ │  Height
│ │ Processing email 7/10               │ │
│ └─────────────────────────────────────┘ │
├─────────────────────────────────────────┤
│ Statistics                              │
│ ┌─────────────────────────────────────┐ │
│ │ Uptime: 0:05:23                     │ │  20%
│ │ Total Calls: 15                     │ │  Height
│ │ Success: 12 | Errors: 2             │ │
│ │ Rate Limits: 1                      │ │
│ └─────────────────────────────────────┘ │
├─────────────────────────────────────────┤
│ q Quit | c Clear Logs | r Refresh Stats│  Footer
└─────────────────────────────────────────┘
```

## Configuration

### Custom Styling

The monitor uses Textual CSS for styling. You can customize colors and layout by modifying the `CSS` property in the `MCPMonitor` class:

```python
class MCPMonitor(App):
    CSS = """
    #call-log-container {
        height: 60%;
        border: solid green;
    }
    """
```

### Update Intervals

The monitor polls the event queue every 100ms and updates statistics every 1 second. These can be adjusted in the `on_mount()` method:

```python
def on_mount(self) -> None:
    # Poll events every 100ms (0.1 seconds)
    self.set_interval(0.1, self.poll_events)

    # Update stats every 1 second
    self.set_interval(1.0, self.update_stats)
```

## Troubleshooting

### Monitor Not Displaying Events

**Problem**: Events are being pushed but not appearing in the monitor.

**Solution**:
- Ensure the event queue is the same instance used by both the monitor and the event pusher
- Check that events have the correct structure (type, timestamp, etc.)
- Verify the event loop is running

### High CPU Usage

**Problem**: Monitor consuming too much CPU.

**Solution**:
- Increase the polling interval (default: 100ms)
- Reduce event frequency
- Clear old logs periodically using the `c` key

### Events Appearing Out of Order

**Problem**: Events don't appear in chronological order.

**Solution**:
- This is expected when multiple async tasks push events concurrently
- The timestamp will show the actual event time
- Events are displayed in the order they are received from the queue

## Dependencies

- `textual>=0.47.0` - TUI framework
- `asyncio` - Async event handling (Python stdlib)
- `datetime` - Timestamps (Python stdlib)

## Related Files

- `mcp_monitor.py` - Main TUI application
- `example_integration.py` - Example usage and integration
- `../mcp/streaming.py` - Streaming utilities that can push events
- `../mcp/rate_limiter.py` - Rate limiter that can push rate limit events

## API Reference

### `MCPMonitor(event_queue: asyncio.Queue)`

Main TUI application class.

**Parameters**:
- `event_queue`: Async queue for receiving MCP events

**Methods**:
- `compose()`: Create TUI layout
- `on_mount()`: Initialize polling and updates
- `poll_events()`: Poll event queue
- `handle_mcp_event(event)`: Process MCP event
- `update_progress_panel()`: Update progress display
- `update_stats()`: Update statistics panel
- `action_clear_logs()`: Clear log panel
- `action_refresh_stats()`: Refresh statistics
- `action_quit()`: Exit application

### `run_monitor(event_queue: asyncio.Queue)`

Async function to run the monitor.

**Parameters**:
- `event_queue`: Async queue for receiving MCP events

**Returns**: None (runs until user quits)

## License

Part of Gmail Triage application.
