"""Interactive CLI for Gmail Triage with account selection and mode options"""

import questionary
from typing import Dict, List, Optional, Tuple
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .config import Config


class InteractiveCLI:
    """Interactive command-line interface for Gmail Triage"""

    def __init__(self, config: Config, console: Console):
        self.config = config
        self.console = console
        self.custom_style = questionary.Style([
            ('qmark', 'fg:#673ab7 bold'),
            ('question', 'bold'),
            ('answer', 'fg:#2196f3 bold'),
            ('pointer', 'fg:#673ab7 bold'),
            ('highlighted', 'fg:#673ab7 bold'),
            ('selected', 'fg:#2196f3'),
            ('separator', 'fg:#cc5454'),
            ('instruction', ''),
            ('text', ''),
        ])

    def show_welcome(self):
        """Display welcome banner"""
        welcome_text = """
[bold cyan]Gmail Triage - AI-Powered Email Management[/bold cyan]

[dim]Automatically categorize and organize your emails with AI[/dim]
        """
        self.console.print(Panel(welcome_text, border_style="cyan"))

    def select_accounts(self) -> List[str]:
        """Interactive account selection"""
        accounts = self.config.get_accounts()

        if not accounts:
            self.console.print("[red]No accounts configured![/red]")
            return []

        # Create account choices
        choices = []
        for acc in accounts:
            label = f"{acc['name']}"
            choices.append({
                'name': label,
                'value': acc['name'],
                'checked': True  # All checked by default
            })

        # Add "All Accounts" option
        choices.insert(0, {
            'name': '[All Accounts]',
            'value': '__all__',
            'checked': True
        })

        selected = questionary.checkbox(
            'Select accounts to process:',
            choices=choices,
            style=self.custom_style
        ).ask()

        if not selected:
            return []

        # If "All Accounts" is selected, return all account names
        if '__all__' in selected:
            return [acc['name'] for acc in accounts]

        return selected

    def select_processing_mode(self) -> Tuple[str, Optional[int]]:
        """
        Select processing mode
        Returns: (mode, max_emails) where mode is 'full', 'auto', or 'custom'
        """
        mode = questionary.select(
            'Select processing mode:',
            choices=[
                {
                    'name': 'Auto (Recent emails only - recommended for daily use)',
                    'value': 'auto'
                },
                {
                    'name': 'Full Scan (Process ALL emails - good for first run)',
                    'value': 'full'
                },
                {
                    'name': 'Custom (Specify number of emails)',
                    'value': 'custom'
                }
            ],
            style=self.custom_style
        ).ask()

        if mode == 'custom':
            max_emails = questionary.text(
                'How many emails to process per account?',
                default='100',
                validate=lambda text: text.isdigit() and int(text) > 0,
                style=self.custom_style
            ).ask()
            return ('custom', int(max_emails))

        return (mode, None)

    def confirm_dry_run(self) -> bool:
        """Ask if user wants to do a dry run"""
        if self.config.dry_run:
            # Already in dry-run mode from config
            return questionary.confirm(
                'Dry run is enabled in config. Keep it enabled? (No changes will be made)',
                default=True,
                style=self.custom_style
            ).ask()
        else:
            # Config has dry_run=false, ask if they want to enable it
            return questionary.confirm(
                'Enable dry run mode? (Preview changes without applying labels)',
                default=False,
                style=self.custom_style
            ).ask()

    def get_custom_tags_for_email(self, subject: str, sender: str, category: str) -> List[str]:
        """
        Prompt user to add custom tags to an email (interactive mode)
        This is called per-email during triage
        """
        # For now, we'll skip interactive per-email tagging as it would be too slow
        # Instead, we'll add support for predefined custom tags in config
        return []

    def show_summary(self, selected_accounts: List[str], mode: str, max_emails: Optional[int], dry_run: bool):
        """Display summary of selections before processing"""
        table = Table(title="Processing Configuration", show_header=True, header_style="bold cyan")
        table.add_column("Setting", style="dim")
        table.add_column("Value", style="bold")

        accounts_str = ", ".join(selected_accounts) if selected_accounts else "None"
        table.add_row("Accounts", accounts_str)

        if mode == 'full':
            mode_str = "Full Scan (all emails)"
        elif mode == 'auto':
            mode_str = f"Auto (recent emails, max {self.config.max_emails_per_account})"
        else:
            mode_str = f"Custom ({max_emails} emails per account)"
        table.add_row("Mode", mode_str)

        table.add_row("Dry Run", "Yes (no changes)" if dry_run else "No (will apply labels)")
        table.add_row("Archive on HIDE", "Yes" if self.config.archive_categories.get('hide') else "No")

        self.console.print(table)
        self.console.print()

    def confirm_start(self) -> bool:
        """Final confirmation before starting"""
        return questionary.confirm(
            'Start processing?',
            default=True,
            style=self.custom_style
        ).ask()

    def run(self) -> Dict:
        """
        Run interactive CLI flow
        Returns dict with user selections: {
            'accounts': List[str],
            'mode': str,
            'max_emails': Optional[int],
            'dry_run': bool,
            'full_scan': bool
        }
        """
        self.show_welcome()

        # Step 1: Select accounts
        selected_accounts = self.select_accounts()
        if not selected_accounts:
            self.console.print("[yellow]No accounts selected. Exiting.[/yellow]")
            return None

        # Step 2: Select processing mode
        mode, max_emails = self.select_processing_mode()

        # Step 3: Confirm dry run
        dry_run = self.confirm_dry_run()

        # Step 4: Show summary
        self.show_summary(selected_accounts, mode, max_emails, dry_run)

        # Step 5: Final confirmation
        if not self.confirm_start():
            self.console.print("[yellow]Processing cancelled.[/yellow]")
            return None

        return {
            'accounts': selected_accounts,
            'mode': mode,
            'max_emails': max_emails,
            'dry_run': dry_run,
            'full_scan': (mode == 'full')
        }
