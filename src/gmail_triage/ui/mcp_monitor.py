"""Textual TUI monitor for MCP server activity.

Real-time visualization of MCP tool calls, streaming progress, and statistics.
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, Optional

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, Log
from textual.containers import Vertical, Container
from textual.binding import Binding


class MCPMonitor(App):
    """TUI for monitoring MCP server activity in real-time.

    Features:
    - Header with clock
    - Call log panel (60% height) - shows MCP tool calls/results/errors
    - Progress panel (20% height) - shows streaming progress
    - Statistics panel (20% height) - shows call counts, rate limits
    - Footer with keyboard shortcuts
    """

    CSS = """
    #call-log-container {
        height: 60%;
        border: solid green;
        padding: 1;
    }

    #progress-panel-container {
        height: 20%;
        border: solid yellow;
        padding: 1;
    }

    #stats-panel-container {
        height: 20%;
        border: solid cyan;
        padding: 1;
    }

    .panel-title {
        text-style: bold;
        margin-bottom: 1;
    }

    #mcp-log {
        height: 100%;
        background: $surface;
        border: none;
    }

    #progress-text {
        height: 100%;
        background: $surface;
    }

    #stats-text {
        height: 100%;
        background: $surface;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("c", "clear_logs", "Clear Logs", show=True),
        Binding("r", "refresh_stats", "Refresh Stats", show=True),
    ]

    def __init__(self, event_queue: asyncio.Queue):
        """Initialize MCP Monitor.

        Args:
            event_queue: Async queue for receiving MCP events
        """
        super().__init__()
        self.event_queue = event_queue

        # Statistics tracking
        self.call_count = 0
        self.success_count = 0
        self.error_count = 0
        self.rate_limit_hits = 0
        self.start_time = datetime.now()

        # Tool-specific counters
        self.tool_calls: Dict[str, int] = {}

        # Current streaming operations
        self.active_streams: Dict[str, Dict[str, Any]] = {}

    def compose(self) -> ComposeResult:
        """Create TUI layout."""
        yield Header(show_clock=True)

        # Main container
        with Vertical():
            # MCP call log (60%)
            with Container(id="call-log-container"):
                yield Static("[bold cyan]MCP Call Log[/bold cyan]", classes="panel-title")
                yield Log(id="mcp-log", highlight=True, markup=True)

            # Progress panel (20%) for streaming operations
            with Container(id="progress-panel-container"):
                yield Static("[bold yellow]Streaming Progress[/bold yellow]", classes="panel-title")
                yield Static("No active operations", id="progress-text")

            # Statistics panel (20%)
            with Container(id="stats-panel-container"):
                yield Static("[bold green]Statistics[/bold green]", classes="panel-title")
                yield Static("", id="stats-text")

        yield Footer()

    def on_mount(self) -> None:
        """Set up polling and periodic updates when app mounts."""
        # Poll event queue every 100ms
        self.set_interval(0.1, self.poll_events)

        # Update stats every 1 second
        self.set_interval(1.0, self.update_stats)

        # Log startup
        log = self.query_one("#mcp-log", Log)
        log.write_line("[bold green]MCP Monitor Started[/bold green]")
        log.write_line(f"[dim]Waiting for MCP events...[/dim]")

    async def poll_events(self) -> None:
        """Poll event queue for new MCP events."""
        try:
            # Process all available events without blocking
            while True:
                event = self.event_queue.get_nowait()
                self.handle_mcp_event(event)
        except asyncio.QueueEmpty:
            # No more events to process
            pass

    def handle_mcp_event(self, event: Dict[str, Any]) -> None:
        """Handle incoming MCP event.

        Args:
            event: Event dictionary with type, timestamp, and event-specific data
        """
        log = self.query_one("#mcp-log", Log)

        event_type = event.get("type")
        timestamp = event.get("timestamp", datetime.now())
        time_str = timestamp.strftime("%H:%M:%S")

        if event_type == "tool_call":
            # Tool invocation
            tool_name = event.get("tool", "unknown")
            args = event.get("args", {})

            # Format arguments for display
            args_str = ", ".join(f"{k}={v}" for k, v in args.items())
            if len(args_str) > 60:
                args_str = args_str[:57] + "..."

            log.write_line(
                f"[{time_str}] [cyan]CALL[/cyan] {tool_name}({args_str})"
            )

            self.call_count += 1
            self.tool_calls[tool_name] = self.tool_calls.get(tool_name, 0) + 1

        elif event_type == "tool_result":
            # Successful result
            tool_name = event.get("tool", "unknown")
            duration = event.get("duration", 0)
            result_summary = event.get("summary", "")

            log.write_line(
                f"[{time_str}] [green]OK[/green] {tool_name} ({duration:.2f}s) {result_summary}"
            )

            self.success_count += 1

        elif event_type == "tool_error":
            # Error occurred
            tool_name = event.get("tool", "unknown")
            error = event.get("error", "Unknown error")

            # Truncate long error messages
            if len(error) > 80:
                error = error[:77] + "..."

            log.write_line(
                f"[{time_str}] [red]ERROR[/red] {tool_name}: {error}"
            )

            self.error_count += 1

        elif event_type == "rate_limit":
            # Rate limit hit
            tool_name = event.get("tool", "unknown")
            limit = event.get("limit", "")

            log.write_line(
                f"[{time_str}] [yellow]RATE_LIMIT[/yellow] {tool_name} ({limit})"
            )

            self.rate_limit_hits += 1

        elif event_type == "progress":
            # Streaming progress update
            stream_id = event.get("stream_id", "default")
            message = event.get("message", "")
            current = event.get("current", 0)
            total = event.get("total", 0)

            # Update active streams
            self.active_streams[stream_id] = {
                "message": message,
                "current": current,
                "total": total,
                "timestamp": timestamp
            }

            # Update progress panel
            self.update_progress_panel()

            # Also log progress
            if total > 0:
                percent = (current / total) * 100
                log.write_line(
                    f"[{time_str}] [blue]PROGRESS[/blue] [{current}/{total} {percent:.0f}%] {message}"
                )
            else:
                log.write_line(
                    f"[{time_str}] [blue]PROGRESS[/blue] {message}"
                )

        else:
            # Unknown event type
            log.write_line(
                f"[{time_str}] [dim]UNKNOWN[/dim] {event_type}: {event}"
            )

    def update_progress_panel(self) -> None:
        """Update the progress panel with active streaming operations."""
        progress_text = self.query_one("#progress-text", Static)

        if not self.active_streams:
            progress_text.update("No active operations")
            return

        # Build progress display
        lines = []
        for stream_id, stream_data in self.active_streams.items():
            message = stream_data["message"]
            current = stream_data["current"]
            total = stream_data["total"]

            if total > 0:
                # Show progress bar
                percent = current / total
                bar_width = 30
                filled = int(bar_width * percent)
                bar = "█" * filled + "░" * (bar_width - filled)

                lines.append(f"[bold]{stream_id}:[/bold]")
                lines.append(f"{bar} {current}/{total} ({percent*100:.0f}%)")
                lines.append(f"[dim]{message}[/dim]")
            else:
                lines.append(f"[bold]{stream_id}:[/bold] {message}")

        progress_text.update("\n".join(lines))

    def update_stats(self) -> None:
        """Update statistics panel with current metrics."""
        stats_text = self.query_one("#stats-text", Static)

        # Calculate uptime
        uptime = datetime.now() - self.start_time
        uptime_str = str(uptime).split(".")[0]  # Remove microseconds

        # Calculate calls per minute
        uptime_minutes = uptime.total_seconds() / 60
        calls_per_minute = self.call_count / uptime_minutes if uptime_minutes > 0 else 0

        # Build stats display
        stats_lines = [
            f"[bold]Uptime:[/bold] {uptime_str}",
            f"[bold]Total Calls:[/bold] {self.call_count}",
            f"[bold]Success:[/bold] [green]{self.success_count}[/green]",
            f"[bold]Errors:[/bold] [red]{self.error_count}[/red]",
            f"[bold]Rate Limits:[/bold] [yellow]{self.rate_limit_hits}[/yellow]",
            f"[bold]Calls/min:[/bold] {calls_per_minute:.1f}",
            "",
            "[bold]Tool Breakdown:[/bold]"
        ]

        # Add tool-specific stats
        if self.tool_calls:
            for tool_name, count in sorted(
                self.tool_calls.items(),
                key=lambda x: x[1],
                reverse=True
            ):
                stats_lines.append(f"  {tool_name}: {count}")
        else:
            stats_lines.append("  [dim]No tools called yet[/dim]")

        stats_text.update("\n".join(stats_lines))

    def action_clear_logs(self) -> None:
        """Clear the MCP call log panel."""
        log = self.query_one("#mcp-log", Log)
        log.clear()
        log.write_line("[bold yellow]Logs cleared[/bold yellow]")

    def action_refresh_stats(self) -> None:
        """Manually refresh statistics panel."""
        self.update_stats()
        log = self.query_one("#mcp-log", Log)
        timestamp = datetime.now().strftime("%H:%M:%S")
        log.write_line(f"[{timestamp}] [bold cyan]Stats refreshed[/bold cyan]")

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit()


async def run_monitor(event_queue: asyncio.Queue) -> None:
    """Run the MCP monitor TUI.

    Args:
        event_queue: Async queue for receiving MCP events
    """
    app = MCPMonitor(event_queue)
    await app.run_async()


# Example usage for testing
if __name__ == "__main__":
    async def main():
        """Test the MCP monitor with sample events."""
        # Create event queue
        event_queue = asyncio.Queue()

        # Create and run the monitor in the background
        monitor_task = asyncio.create_task(run_monitor(event_queue))

        # Simulate some events
        await asyncio.sleep(1)

        # Tool call
        await event_queue.put({
            "type": "tool_call",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "args": {"account": "personal", "max_emails": 10, "dry_run": True}
        })

        await asyncio.sleep(1)

        # Progress updates
        for i in range(1, 11):
            await event_queue.put({
                "type": "progress",
                "timestamp": datetime.now(),
                "stream_id": "triage_personal",
                "message": f"Processing email {i}/10",
                "current": i,
                "total": 10
            })
            await asyncio.sleep(0.5)

        # Success result
        await event_queue.put({
            "type": "tool_result",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "duration": 5.2,
            "summary": "10 emails processed"
        })

        await asyncio.sleep(1)

        # Error example
        await event_queue.put({
            "type": "tool_call",
            "timestamp": datetime.now(),
            "tool": "search_emails",
            "args": {"account": "work", "query": "is:unread"}
        })

        await asyncio.sleep(0.5)

        await event_queue.put({
            "type": "tool_error",
            "timestamp": datetime.now(),
            "tool": "search_emails",
            "error": "Account 'work' not found in config"
        })

        # Rate limit example
        await asyncio.sleep(1)

        await event_queue.put({
            "type": "rate_limit",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "limit": "5 requests/min"
        })

        # Wait for monitor to finish
        await monitor_task

    # Run the test
    asyncio.run(main())
