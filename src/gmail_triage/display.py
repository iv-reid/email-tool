"""Display utilities for triage results"""

from typing import List, Dict
from rich import box
from rich.console import Console
from rich.table import Table

from .config import Config


def display_results(results: List[Dict], console: Console, config: Config):
    """Display triage results in a nice table"""

    if not results:
        console.print("\n[green]No actionable emails found[/green]")
        return

    # Sort by importance desc, then answer before read
    results.sort(key=lambda r: (-r['importance'], 0 if r['category'] == 'answer' else 1))

    table = Table(title="Actionable Emails", box=box.ROUNDED)
    table.add_column("Account", style="cyan")
    table.add_column("Imp", justify="center", style="yellow")
    table.add_column("Cat", style="magenta")
    table.add_column("From", style="blue")
    table.add_column("Subject")
    table.add_column("Summary", style="green")
    table.add_column("Action Items", style="red")

    for r in results:
        imp_str = str(r['importance'])
        if r['importance'] >= 3:
            imp_str = f"[bold red]{imp_str}[/bold red]"
        elif r['importance'] >= 2:
            imp_str = f"[bold yellow]{imp_str}[/bold yellow]"

        table.add_row(
            r['account'],
            imp_str,
            r['category'],
            r['from'][:30],
            r['subject'],
            r['summary'][:80],
            r['actions'][:60]
        )

    console.print()
    console.print(table)
    console.print(f"\n[bold]Total actionable emails: {len(results)}[/bold]")

    if config.dry_run:
        console.print("[yellow]DRY RUN MODE - No changes were made to Gmail[/yellow]")
