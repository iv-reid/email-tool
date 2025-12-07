"""Example integration of MCP Monitor with MCP Server.

This demonstrates how to:
1. Create an event queue for MCP events
2. Push events from MCP tools to the queue
3. Run the monitor alongside the MCP server
"""

import asyncio
from datetime import datetime
from typing import Any, Dict

from gmail_triage.ui.mcp_monitor import run_monitor


# Global event queue for MCP events
mcp_event_queue = asyncio.Queue()


def push_event(event_type: str, **kwargs: Any) -> None:
    """Push an event to the MCP monitor queue.

    Args:
        event_type: Type of event (tool_call, tool_result, tool_error, rate_limit, progress)
        **kwargs: Additional event data
    """
    try:
        asyncio.create_task(
            mcp_event_queue.put({
                "type": event_type,
                "timestamp": datetime.now(),
                **kwargs
            })
        )
    except RuntimeError:
        # Event loop not running, queue directly
        asyncio.get_event_loop().call_soon_threadsafe(
            mcp_event_queue.put_nowait,
            {
                "type": event_type,
                "timestamp": datetime.now(),
                **kwargs
            }
        )


# Example: Wrapping an MCP tool with event tracking
async def example_tool_with_events(account: str, max_emails: int = 10) -> Dict[str, Any]:
    """Example MCP tool that pushes events to the monitor.

    Args:
        account: Account name
        max_emails: Maximum emails to process

    Returns:
        Tool result dictionary
    """
    start_time = datetime.now()

    # Push tool call event
    push_event(
        "tool_call",
        tool="example_tool",
        args={"account": account, "max_emails": max_emails}
    )

    try:
        # Simulate processing with progress updates
        for i in range(1, max_emails + 1):
            await asyncio.sleep(0.3)  # Simulate work

            # Push progress event
            push_event(
                "progress",
                stream_id=f"example_{account}",
                message=f"Processing email {i}/{max_emails}",
                current=i,
                total=max_emails
            )

        # Calculate duration
        duration = (datetime.now() - start_time).total_seconds()

        # Push success event
        push_event(
            "tool_result",
            tool="example_tool",
            duration=duration,
            summary=f"{max_emails} emails processed"
        )

        return {
            "account": account,
            "processed": max_emails,
            "duration": duration
        }

    except Exception as e:
        # Push error event
        push_event(
            "tool_error",
            tool="example_tool",
            error=str(e)
        )
        raise


# Example: Main function to run MCP server with monitor
async def run_mcp_server_with_monitor():
    """Run MCP server alongside the TUI monitor.

    This demonstrates concurrent execution of:
    1. The MCP monitor TUI
    2. Example MCP server operations
    """
    # Start the monitor in the background
    monitor_task = asyncio.create_task(run_monitor(mcp_event_queue))

    # Wait a moment for the monitor to initialize
    await asyncio.sleep(1)

    # Simulate MCP server operations
    try:
        # Example: Multiple tool calls
        await example_tool_with_events("personal", max_emails=5)
        await asyncio.sleep(1)

        await example_tool_with_events("work", max_emails=3)
        await asyncio.sleep(1)

        # Example: Rate limit event
        push_event(
            "rate_limit",
            tool="triage_emails",
            limit="5 requests/min"
        )

        await asyncio.sleep(1)

        # Example: Tool call that fails
        push_event(
            "tool_call",
            tool="search_emails",
            args={"account": "invalid", "query": "is:unread"}
        )

        await asyncio.sleep(0.5)

        push_event(
            "tool_error",
            tool="search_emails",
            error="Account 'invalid' not found in config"
        )

        # Let the monitor run until user quits
        await monitor_task

    except asyncio.CancelledError:
        # Monitor was closed by user
        pass


if __name__ == "__main__":
    """Run the example integration."""
    print("Starting MCP Monitor with example events...")
    print("Press 'q' to quit, 'c' to clear logs, 'r' to refresh stats")
    print()

    asyncio.run(run_mcp_server_with_monitor())
