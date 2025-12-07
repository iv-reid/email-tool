"""Setup commands for Gmail Triage CLI"""

import typer
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

from ...setup_service import GCloudSetupService

console = Console()


def setup_command(
    ctx: typer.Context,
    account_name: str = typer.Argument(..., help="Account name (e.g., 'personal', 'work')"),
    email: str = typer.Argument(..., help="Gmail address (e.g., user@gmail.com)"),
    credentials_file: str = typer.Option(
        None, 
        "--credentials", "-c",
        help="Path to existing credentials JSON file (skip Google Cloud setup)"
    ),
):
    """Set up Gmail API for a new account

    This command guides you through:
    - gcloud authentication
    - Creating a Google Cloud project
    - Enabling Gmail API
    - Creating OAuth credentials

    If you already have credentials, use --credentials to skip the Google Cloud setup.

    Examples:

        ivai-gmail setup personal myemail@gmail.com
        ivai-gmail setup work work@company.com
        ivai-gmail setup personal myemail@gmail.com --credentials /path/to/credentials.json
    """
    setup_service = GCloudSetupService()
    
    # If credentials file provided, skip Google Cloud setup
    if credentials_file:
        success = setup_service.setup_with_existing_credentials(account_name, credentials_file)
    else:
        # Use native Python setup service (cross-platform)
        success = setup_service.run_full_setup(account_name, email)

    if not success:
        console.print("\n[red]Setup failed or was cancelled[/red]")
        raise typer.Exit(1)


def list_accounts_command(ctx: typer.Context):
    """List all configured Gmail accounts

    Shows account status, credentials, and configuration.
    """
    from ...runtime.di import ServiceContainer

    container: ServiceContainer = ctx.obj
    accounts = container.config.get_accounts()

    if not accounts:
        console.print("[yellow]No accounts configured[/yellow]")
        console.print("\nTo add an account, run:")
        console.print("  gmail-triage setup <account-name> <email>")
        raise typer.Exit(0)

    console.print(Panel.fit(
        f"[bold cyan]Configured Accounts[/bold cyan]\n\n"
        f"Total: [yellow]{len(accounts)}[/yellow]",
        border_style="cyan"
    ))

    for acc in accounts:
        status = "[green]enabled[/green]" if acc.get('enabled', True) else "[red]disabled[/red]"
        creds_file = acc.get('credentials_file', 'N/A')
        token_file = acc.get('token_file', 'N/A')
        custom_tags = acc.get('custom_tags', [])

        console.print(f"\n[bold]{acc['name']}[/bold] ({status})")
        console.print(f"  Credentials: {creds_file}")
        console.print(f"  Token: {token_file}")
        if custom_tags:
            console.print(f"  Custom Tags: {', '.join(custom_tags)}")


def list_gcloud_command(ctx: typer.Context):
    """List all Google Cloud accounts configured in gcloud

    Shows accounts that can be used for Gmail API setup.
    """
    setup_service = GCloudSetupService()

    if not setup_service.check_gcloud_installed():
        raise typer.Exit(1)

    console.print()
    setup_service.show_gcloud_accounts()


def verify_command(ctx: typer.Context):
    """Verify Gmail API setup and credentials

    Checks:
    - Configuration file
    - Credentials files
    - OAuth tokens
    - Gmail API connectivity

    If credentials are missing, provides recovery options.
    """
    from ...runtime.di import ServiceContainer
    import questionary

    container: ServiceContainer = ctx.obj
    console.print(Panel.fit(
        "[bold cyan]Verifying Gmail API Setup[/bold cyan]",
        border_style="cyan"
    ))

    accounts = container.config.get_accounts()
    issues = []
    missing_creds = []

    for acc in accounts:
        name = acc['name']
        console.print(f"\n[bold]Checking account: {name}[/bold]")

        # Check credentials file
        creds_file = Path(acc.get('credentials_file', ''))
        if creds_file.exists():
            console.print(f"  [green]✓[/green] Credentials file found: {creds_file}")
        else:
            console.print(f"  [red]✗[/red] Credentials file not found: {creds_file}")
            issues.append(f"{name}: Missing credentials file")
            missing_creds.append((name, acc))

        # Check token file
        token_file = Path(acc.get('token_file', ''))
        if token_file.exists():
            console.print(f"  [green]✓[/green] Token file found: {token_file}")
        else:
            console.print(f"  [yellow]![/yellow] Token file not found: {token_file}")
            console.print(f"      Run authentication to generate token")

        # Try to authenticate (only if credentials exist)
        if creds_file.exists():
            try:
                gmail_account = container.create_gmail_account(acc)
                gmail_account.authenticate()
                console.print(f"  [green]✓[/green] Authentication successful")
            except Exception as e:
                console.print(f"  [red]✗[/red] Authentication failed: {e}")
                issues.append(f"{name}: Authentication failed")

    # Handle missing credentials
    if missing_creds:
        console.print(f"\n[yellow]Found {len(missing_creds)} account(s) with missing credentials[/yellow]")
        
        if questionary.confirm("Would you like to fix missing credentials now?").ask():
            for name, acc_config in missing_creds:
                console.print(f"\n[cyan]Fixing credentials for account: {name}[/cyan]")
                
                # Ask for credentials file path
                creds_path = questionary.path(
                    f"Enter path to credentials JSON file for '{name}':",
                    validate=lambda x: Path(x).exists() if x else False
                ).ask()
                
                if creds_path:
                    # Use setup service to save credentials
                    from ...setup_service import GCloudSetupService
                    setup_service = GCloudSetupService()
                    saved_path = setup_service.save_credentials(creds_path, name)
                    
                    if saved_path:
                        console.print(f"[green]✓[/green] Credentials saved for {name}")
                        # Remove from issues list
                        issues = [issue for issue in issues if not issue.startswith(f"{name}:")]
                    else:
                        console.print(f"[red]✗[/red] Failed to save credentials for {name}")

    # Summary
    if issues:
        console.print("\n[red]Issues found:[/red]")
        for issue in issues:
            console.print(f"  - {issue}")
        
        console.print("\n[yellow]Recovery options:[/yellow]")
        console.print("1. Use existing credentials: ivai-gmail setup <account> <email> --credentials <path>")
        console.print("2. Run full setup: ivai-gmail setup <account> <email>")
        console.print("3. Download new credentials from Google Cloud Console")
        
        raise typer.Exit(1)
    else:
        console.print("\n[green]All accounts verified successfully![/green]")
