"""Main Typer CLI application for Gmail Triage"""

import typer
from typing import Optional, List
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..runtime.di import build_container, ServiceContainer
from .commands import triage as triage_commands
from .commands import setup as setup_commands
from .commands import mcp as mcp_commands

# Create Typer app
app = typer.Typer(
    name="ivai-gmail",
    help="AI-powered Gmail email categorization and management using local LLM",
    add_completion=False,
    rich_markup_mode="rich"
)

# Register commands
app.command(name="run")(triage_commands.run_command)
app.command(name="setup")(setup_commands.setup_command)
app.command(name="list-accounts")(setup_commands.list_accounts_command)
app.command(name="list-gcloud")(setup_commands.list_gcloud_command)
app.command(name="verify")(setup_commands.verify_command)

# MCP server commands
app.command(name="mcp-server")(mcp_commands.mcp_server_command)
app.command(name="mcp-monitor")(mcp_commands.mcp_monitor_command)

# Global console
console = Console()

# Global service container (initialized in callback)
container: Optional[ServiceContainer] = None


@app.callback()
def common(
    ctx: typer.Context,
    config: str = typer.Option(
        "config.yaml",
        "--config", "-c",
        help="Path to configuration file"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose", "-v",
        help="Enable verbose logging (DEBUG level)"
    ),
):
    """Gmail Triage - AI-powered email categorization

    Uses Ollama LLM to automatically categorize and label your Gmail emails.
    """
    global container

    # Build service container with dependency injection
    container = build_container(config)

    # Override log level if verbose
    if verbose:
        container.config._log_level_override = "DEBUG"
        container._logger = None  # Reset logger to apply new level

    # Store in context for commands to access
    ctx.obj = container


def show_welcome():
    """Display welcome banner"""
    console.print(Panel.fit(
        "[bold cyan]IVAI Gmail[/bold cyan]\n"
        "AI-powered email categorization using local LLM",
        border_style="cyan"
    ))


def main():
    """Entry point for the CLI"""
    app()


if __name__ == "__main__":
    main()
