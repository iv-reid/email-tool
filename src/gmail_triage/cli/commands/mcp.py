"""MCP server commands for Gmail Triage CLI"""

import typer
import sys
from rich.console import Console
from rich.panel import Panel

console = Console()


def mcp_server_command(
    config: str = typer.Option(
        "config.yaml",
        "--config", "-c",
        help="Path to configuration file"
    ),
):
    """Start the MCP server in stdio mode for AI agent integration.

    This mode is intended for integration with Claude Desktop or other MCP clients.
    The server communicates via standard input/output (stdio protocol).

    Example configuration for Claude Desktop:

    Windows: %APPDATA%\\Claude\\claude_desktop_config.json

    macOS: ~/Library/Application Support/Claude/claude_desktop_config.json

    {
      "mcpServers": {
        "ivai-gmail": {
          "command": "ivai-gmail",
          "args": ["mcp-server"],
          "env": {
            "CONFIG_PATH": "/path/to/config.yaml"
          }
        }
      }
    }
    """
    try:
        # Import here to avoid circular imports
        from ...mcp_server import main as mcp_main

        console.print(Panel.fit(
            "[bold cyan]Starting IVAI Gmail MCP Server[/bold cyan]\n"
            "[yellow]Mode:[/yellow] stdio (for AI agent integration)\n"
            "[yellow]Config:[/yellow] " + config + "\n\n"
            "[dim]Press Ctrl+C to stop[/dim]",
            border_style="cyan"
        ))

        # Start MCP server in stdio mode
        mcp_main(config_path=config)

    except KeyboardInterrupt:
        console.print("\n[yellow]MCP server stopped by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]Error starting MCP server:[/red] {e}")
        sys.exit(1)


def mcp_monitor_command(
    config: str = typer.Option(
        "config.yaml",
        "--config", "-c",
        help="Path to configuration file"
    ),
):
    """Start the MCP server with TUI monitoring interface.

    This mode runs the MCP server with a real-time terminal UI that shows:
    - MCP tool calls with timestamps
    - Progress of streaming operations
    - Statistics (total calls, errors, rate limits)

    Keyboard shortcuts:
    - q: Quit
    - c: Clear logs
    - r: Refresh stats

    Useful for development, debugging, and monitoring MCP activity.
    """
    try:
        # Import here to avoid circular imports
        from ...mcp_server import main_with_monitor

        console.print(Panel.fit(
            "[bold cyan]Starting IVAI Gmail MCP Server with Monitor[/bold cyan]\n"
            "[yellow]Mode:[/yellow] stdio + TUI monitor\n"
            "[yellow]Config:[/yellow] " + config + "\n\n"
            "[dim]Press 'q' in the monitor to quit[/dim]",
            border_style="cyan"
        ))

        # Start MCP server with TUI monitor
        main_with_monitor(config_path=config)

    except KeyboardInterrupt:
        console.print("\n[yellow]MCP server stopped by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]Error starting MCP server:[/red] {e}")
        sys.exit(1)
