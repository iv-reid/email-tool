"""Triage commands for Gmail Triage CLI"""

import typer
from typing import Optional, List
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ...runtime.di import ServiceContainer
from ...interactive_cli import InteractiveCLI

console = Console()


def run_command(
    ctx: typer.Context,
    accounts: Optional[List[str]] = typer.Option(
        None,
        "--account", "-a",
        help="Specify account(s) to process (can be used multiple times)"
    ),
    full_scan: bool = typer.Option(
        False,
        "--full-scan",
        help="Process ALL emails (removes date filters from query)"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview changes without modifying emails"
    ),
    max_emails: Optional[int] = typer.Option(
        None,
        "--max-emails",
        help="Maximum emails to process per account"
    ),
    interactive: bool = typer.Option(
        True,
        "--interactive/--no-interactive",
        help="Run in interactive mode with account selection menu"
    ),
):
    """Run email triage on Gmail accounts

    Categorizes emails using local LLM and applies labels.

    Examples:

        # Interactive mode (default)
        gmail-triage run

        # Process specific accounts
        gmail-triage run --account personal --account work

        # Full scan with dry-run
        gmail-triage run --full-scan --dry-run

        # Non-interactive mode
        gmail-triage run --no-interactive --account personal --max-emails 10
    """
    container: ServiceContainer = ctx.obj

    # Apply CLI overrides
    container.apply_overrides(
        dry_run=dry_run if dry_run else None,
        full_scan=full_scan if full_scan else None,
        max_emails=max_emails
    )

    # Interactive mode
    if interactive and not accounts:
        interactive_cli = InteractiveCLI(container.config, console)
        user_choices = interactive_cli.run()

        if user_choices is None:
            console.print("[yellow]Triage cancelled by user[/yellow]")
            raise typer.Exit(0)

        # Apply user selections
        accounts = user_choices['accounts']
        container.apply_overrides(
            dry_run=user_choices.get('dry_run'),
            full_scan=user_choices.get('full_scan'),
            max_emails=user_choices.get('max_emails')
        )

    # Show configuration
    _show_config_summary(container, accounts)

    # Get accounts to process
    account_configs = container.config.get_accounts(filter_names=accounts)

    if not account_configs:
        console.print("[red]Error: No enabled accounts found to process[/red]")
        raise typer.Exit(1)

    # Process each account
    all_results = []
    triage_fn = container.get_triage_function()

    for acc_config in account_configs:
        gmail_account = container.create_gmail_account(acc_config)
        results = triage_fn(gmail_account, container.ollama, container.config, container.logger)
        all_results.extend(results)

    # Show summary
    _show_triage_summary(all_results)

    console.print(f"\n[green]Triage completed! Processed {len(all_results)} actionable emails[/green]")


def _show_config_summary(container: ServiceContainer, accounts: Optional[List[str]]):
    """Display configuration summary before processing"""
    config = container.config

    console.print(Panel(
        f"[bold]Configuration Summary[/bold]\n\n"
        f"Mode: [cyan]{'DRY-RUN' if config.dry_run else 'LIVE'}[/cyan]\n"
        f"Full Scan: [cyan]{'Yes' if config.full_scan else 'No'}[/cyan]\n"
        f"Max Emails: [cyan]{config.max_emails_per_account}[/cyan]\n"
        f"Accounts: [cyan]{', '.join(accounts) if accounts else 'ALL enabled'}[/cyan]",
        border_style="blue"
    ))


def _show_triage_summary(results: List[dict]):
    """Display triage results in a table"""
    if not results:
        return

    table = Table(title="Actionable Emails", show_header=True, header_style="bold magenta")
    table.add_column("Account", style="cyan", width=12)
    table.add_column("Category", style="yellow", width=10)
    table.add_column("Priority", justify="right", style="green", width=8)
    table.add_column("From", style="white", width=25)
    table.add_column("Subject", style="white", width=40)

    # Sort by importance (descending)
    sorted_results = sorted(results, key=lambda x: x['importance'], reverse=True)

    for item in sorted_results[:20]:  # Show top 20
        table.add_row(
            item['account'],
            item['category'].upper(),
            str(item['importance']),
            item['from'][:25],
            item['subject'][:40]
        )

    console.print("\n")
    console.print(table)
