"""Gmail API Setup Service - Native Python implementation"""

import subprocess
import webbrowser
import platform
from pathlib import Path
from typing import Optional, List, Tuple
import json
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


class GCloudSetupService:
    """Service for setting up Gmail API via Google Cloud CLI"""

    def __init__(self):
        self.console = console
        self.gcloud_cmd: Optional[str] = None

    def check_gcloud_installed(self) -> bool:
        """Check if gcloud CLI is installed"""
        self.console.print("\n[cyan]Checking for Google Cloud CLI...[/cyan]")

        # Try to find gcloud command
        self.gcloud_cmd = self._find_gcloud_command()

        if self.gcloud_cmd:
            try:
                result = subprocess.run(
                    [self.gcloud_cmd, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    version_line = result.stdout.split('\n')[0]
                    self.console.print(f"[green][OK] Google Cloud CLI is installed[/green]")
                    self.console.print(f"  {version_line}")
                    self.console.print(f"  Location: {self.gcloud_cmd}")
                    return True
            except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
                pass

        self.console.print("[red][X] Google Cloud CLI is not installed or not in PATH[/red]")
        self._show_gcloud_install_instructions()
        return False

    def _find_gcloud_command(self) -> Optional[str]:
        """Find gcloud command across different platforms"""
        # Try standard command first (if in PATH)
        gcloud_commands = ["gcloud"]

        # On Windows, also try .cmd extension
        if platform.system() == "Windows":
            gcloud_commands.extend(["gcloud.cmd", "gcloud.exe"])

            # Check common Windows installation paths
            common_paths = [
                Path.home() / "AppData" / "Local" / "Google" / "Cloud SDK" / "google-cloud-sdk" / "bin" / "gcloud.cmd",
                Path("C:/Program Files (x86)/Google/Cloud SDK/google-cloud-sdk/bin/gcloud.cmd"),
                Path("C:/Program Files/Google/Cloud SDK/google-cloud-sdk/bin/gcloud.cmd"),
            ]

            for path in common_paths:
                if path.exists():
                    return str(path)

        # Try commands in PATH
        for cmd in gcloud_commands:
            try:
                result = subprocess.run(
                    [cmd, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return cmd
            except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
                continue

        return None

    def _show_gcloud_install_instructions(self):
        """Display installation instructions for gcloud CLI"""
        instructions = """
[yellow]Please install Google Cloud CLI first:[/yellow]

1. Visit: https://cloud.google.com/sdk/docs/install
2. Follow installation instructions for your OS
3. Restart your terminal
4. Run this command again
"""
        self.console.print(Panel(instructions, border_style="yellow", title="Installation Required"))

    def list_gcloud_accounts(self) -> List[str]:
        """List all configured gcloud accounts"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            return []

        try:
            result = subprocess.run(
                [self.gcloud_cmd, "auth", "list", "--format=value(account)"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                accounts = [line.strip() for line in result.stdout.split('\n') if line.strip()]
                return accounts
            return []
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
            return []

    def show_gcloud_accounts(self):
        """Display all configured gcloud accounts in a table"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            self.console.print("[yellow]Google Cloud CLI not found[/yellow]")
            return

        try:
            result = subprocess.run(
                [self.gcloud_cmd, "auth", "list", "--format=json"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                accounts = json.loads(result.stdout)

                if not accounts:
                    self.console.print("[yellow]No accounts configured[/yellow]")
                    return

                table = Table(title="Google Cloud Accounts", show_header=True, header_style="bold magenta")
                table.add_column("Email", style="cyan")
                table.add_column("Status", style="green")

                for acc in accounts:
                    status = "ACTIVE" if acc.get('status') == 'ACTIVE' else "inactive"
                    style = "green" if status == "ACTIVE" else "dim"
                    table.add_row(acc.get('account', 'N/A'), status, style=style)

                self.console.print(table)
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError, json.JSONDecodeError):
            self.console.print("[yellow]Could not list accounts[/yellow]")

    def add_gcloud_account(self, email: str) -> bool:
        """Add a new Google account to gcloud"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            self.console.print("[red][X] Google Cloud CLI not found[/red]")
            return False

        self.console.print(f"\n[cyan]Adding new Google account: {email}[/cyan]")
        self.console.print("[yellow]A browser window will open for authentication...[/yellow]")

        try:
            result = subprocess.run(
                [self.gcloud_cmd, "auth", "login", email],
                timeout=300  # 5 minutes for user to complete OAuth
            )
            if result.returncode == 0:
                self.console.print(f"[green][OK] Successfully authenticated {email}[/green]")
                return True
            else:
                self.console.print("[red][X] Failed to authenticate[/red]")
                return False
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError) as e:
            self.console.print(f"[red][X] Authentication failed: {e}[/red]")
            return False

    def switch_gcloud_account(self, email: str) -> bool:
        """Switch to a specific Google account"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            self.console.print("[red][X] Google Cloud CLI not found[/red]")
            return False

        self.console.print(f"\n[cyan]Switching to Google account: {email}[/cyan]")

        try:
            result = subprocess.run(
                [self.gcloud_cmd, "config", "set", "account", email],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                self.console.print(f"[green][OK] Switched to {email}[/green]")
                return True
            else:
                self.console.print(f"[red][X] Failed to switch account: {result.stderr}[/red]")
                return False
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError) as e:
            self.console.print(f"[red][X] Failed to switch account: {e}[/red]")
            return False

    def create_gcloud_project(self, project_id: str, project_name: str) -> bool:
        """Create a new Google Cloud project"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            self.console.print("[red][X] Google Cloud CLI not found[/red]")
            return False

        self.console.print(f"\n[cyan]Creating Google Cloud project...[/cyan]")
        self.console.print(f"  Project ID: [yellow]{project_id}[/yellow]")
        self.console.print(f"  Project Name: [yellow]{project_name}[/yellow]")

        try:
            # Try to create project
            result = subprocess.run(
                [self.gcloud_cmd, "projects", "create", project_id, f"--name={project_name}"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                self.console.print("[green][OK] Project created successfully[/green]")
            else:
                if "already exists" in result.stderr.lower():
                    self.console.print("[yellow]Project already exists. Setting as active project...[/yellow]")
                else:
                    self.console.print(f"[red][X] Failed to create project: {result.stderr}[/red]")
                    return False

            # Set as active project
            result = subprocess.run(
                [self.gcloud_cmd, "config", "set", "project", project_id],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                self.console.print("[green][OK] Set as active project[/green]")
                return True
            else:
                self.console.print(f"[red][X] Failed to set active project: {result.stderr}[/red]")
                return False
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError) as e:
            self.console.print(f"[red][X] Failed: {e}[/red]")
            return False

    def enable_gmail_api(self, project_id: str) -> bool:
        """Enable Gmail API for the project"""
        # Ensure gcloud command is found
        if not self.gcloud_cmd:
            self.gcloud_cmd = self._find_gcloud_command()

        if not self.gcloud_cmd:
            self.console.print("[red][X] Google Cloud CLI not found[/red]")
            return False

        self.console.print(f"\n[cyan]Enabling Gmail API...[/cyan]")

        try:
            result = subprocess.run(
                [self.gcloud_cmd, "services", "enable", "gmail.googleapis.com", f"--project={project_id}"],
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode == 0:
                self.console.print("[green][OK] Gmail API enabled[/green]")
                return True
            else:
                self.console.print(f"[red][X] Failed to enable Gmail API: {result.stderr}[/red]")
                return False
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError) as e:
            self.console.print(f"[red][X] Failed: {e}[/red]")
            return False

    def open_oauth_consent_screen(self, project_id: str):
        """Open OAuth consent screen configuration in browser"""
        self.console.print(f"\n[cyan]Opening OAuth consent screen configuration...[/cyan]")

        consent_url = f"https://console.cloud.google.com/apis/credentials/consent?project={project_id}"

        try:
            webbrowser.open(consent_url)
            self.console.print("[green][OK] Opened browser[/green]")
        except Exception as e:
            self.console.print(f"[yellow]Could not auto-open browser: {e}[/yellow]")
            self.console.print(f"Please open this URL manually:\n{consent_url}")

        instructions = """
[yellow]MANUAL STEP REQUIRED:[/yellow]

Configure the OAuth consent screen in the browser:

1. User Type: Select "External" (unless you have Google Workspace)
2. Click "CREATE"
3. Fill in required fields:
   • App name: Gmail Triage (or your choice)
   • User support email: Your email
   • Developer contact: Your email
4. Click "SAVE AND CONTINUE"
5. Scopes: Click "ADD OR REMOVE SCOPES"
   • Search for "Gmail API"
   • Select ".../auth/gmail.modify"
   • Click "UPDATE"
6. Click "SAVE AND CONTINUE"
7. Test users: Add your Gmail address
8. Click "SAVE AND CONTINUE"
9. Review and click "BACK TO DASHBOARD"
"""
        self.console.print(Panel(instructions, border_style="yellow", title="OAuth Consent Screen Setup"))

        questionary.confirm("Have you completed the OAuth consent screen setup?").ask()

    def open_credentials_page(self, project_id: str):
        """Open credentials page for OAuth client creation"""
        self.console.print(f"\n[cyan]Opening credentials page...[/cyan]")

        creds_url = f"https://console.cloud.google.com/apis/credentials?project={project_id}"

        try:
            webbrowser.open(creds_url)
            self.console.print("[green][OK] Opened browser[/green]")
        except Exception as e:
            self.console.print(f"[yellow]Could not auto-open browser: {e}[/yellow]")
            self.console.print(f"Please open this URL manually:\n{creds_url}")

        instructions = """
[yellow]MANUAL STEP REQUIRED:[/yellow]

Create OAuth 2.0 Client ID credentials:

1. Click "CREATE CREDENTIALS" at the top
2. Select "OAuth client ID"
3. Application type: Select "Desktop app"
4. Name: Gmail Triage - <account-name> (e.g., "Gmail Triage - personal")
5. Click "CREATE"
6. A dialog will appear with your credentials
7. Click "DOWNLOAD JSON"
8. Save the file
"""
        self.console.print(Panel(instructions, border_style="yellow", title="Create OAuth Credentials"))

        # Ask for downloaded file location
        creds_path = questionary.path(
            "Enter the path to the downloaded credentials JSON file:"
        ).ask()

        # Validate it's a file
        if creds_path and not Path(creds_path).is_file():
            self.console.print(f"[red][X] Path is not a file: {creds_path}[/red]")
            return None

        return creds_path

    def save_credentials(self, source_path: str, account_name: str) -> Optional[str]:
        """Save credentials file with proper naming"""
        if not source_path or not Path(source_path).exists():
            self.console.print(f"[red][X] File not found: {source_path}[/red]")
            return None

        # Determine target filename
        target_filename = f"credentials_{account_name}.json"
        target_path = Path.cwd() / target_filename

        try:
            # Copy file
            import shutil
            shutil.copy(source_path, target_path)
            self.console.print(f"[green][OK] Credentials saved as: {target_filename}[/green]")
            return str(target_path)
        except Exception as e:
            self.console.print(f"[red][X] Failed to save credentials: {e}[/red]")
            return None

    def run_full_setup(self, account_name: str, email: str) -> bool:
        """Run the complete setup workflow"""
        self.console.print(Panel.fit(
            f"[bold cyan]Gmail API Setup[/bold cyan]\n\n"
            f"Account: [yellow]{account_name}[/yellow]\n"
            f"Email: [yellow]{email}[/yellow]",
            border_style="cyan"
        ))

        # Step 1: Check gcloud
        if not self.check_gcloud_installed():
            return False

        # Step 2: Check/add account
        accounts = self.list_gcloud_accounts()
        if email not in accounts:
            self.console.print(f"\n[yellow]Account {email} not found in gcloud[/yellow]")
            if questionary.confirm(f"Add {email} to gcloud now?").ask():
                if not self.add_gcloud_account(email):
                    return False
            else:
                self.console.print("[red]Setup cancelled[/red]")
                return False
        else:
            self.console.print(f"[green][OK] Account {email} found in gcloud[/green]")

        # Step 3: Switch account
        if not self.switch_gcloud_account(email):
            return False

        # Step 4: Create project
        project_id = f"gmail-triage-{account_name}"
        project_name = f"Gmail Triage - {account_name.title()}"

        if not self.create_gcloud_project(project_id, project_name):
            return False

        # Step 5: Enable Gmail API
        if not self.enable_gmail_api(project_id):
            return False

        # Step 6: Configure OAuth consent
        self.open_oauth_consent_screen(project_id)

        # Step 7: Create credentials
        creds_path = self.open_credentials_page(project_id)

        if not creds_path:
            self.console.print("[yellow]Setup incomplete - no credentials file provided[/yellow]")
            return False

        # Step 8: Save credentials
        saved_path = self.save_credentials(creds_path, account_name)

        if saved_path:
            self._show_next_steps(account_name, saved_path)
            return True

        return False

    def setup_with_existing_credentials(self, account_name: str, credentials_path: str) -> bool:
        """Set up account using existing credentials file"""
        self.console.print(Panel.fit(
            f"[bold cyan]Gmail API Setup (Existing Credentials)[/bold cyan]\n\n"
            f"Account: [yellow]{account_name}[/yellow]\n"
            f"Credentials: [yellow]{credentials_path}[/yellow]",
            border_style="cyan"
        ))

        # Validate credentials file
        creds_path = Path(credentials_path)
        if not creds_path.exists():
            self.console.print(f"[red][X] Credentials file not found: {credentials_path}[/red]")
            return False

        if not creds_path.is_file():
            self.console.print(f"[red][X] Path is not a file: {credentials_path}[/red]")
            return False

        # Validate JSON format
        try:
            with open(creds_path, 'r') as f:
                creds_data = json.load(f)
            
            # Check if it's a valid OAuth credentials file
            if 'installed' not in creds_data and 'web' not in creds_data:
                self.console.print("[red][X] Invalid credentials file format[/red]")
                self.console.print("Expected OAuth 2.0 client credentials with 'installed' or 'web' key")
                return False
                
            self.console.print("[green][OK] Credentials file is valid[/green]")
        except json.JSONDecodeError:
            self.console.print("[red][X] Invalid JSON in credentials file[/red]")
            return False
        except Exception as e:
            self.console.print(f"[red][X] Error reading credentials file: {e}[/red]")
            return False

        # Save credentials with proper naming
        saved_path = self.save_credentials(str(creds_path), account_name)
        
        if saved_path:
            self._show_next_steps(account_name, saved_path)
            return True

        return False

    def _show_next_steps(self, account_name: str, creds_path: str):
        """Show next steps after setup"""
        next_steps = f"""
[green]Setup completed successfully![/green]

[yellow]Next steps:[/yellow]

1. Add the account to your config.yaml:

   accounts:
     - name: "{account_name}"
       enabled: true
       credentials_file: "{Path(creds_path).name}"
       token_file: "token_{account_name}.json"

2. Run triage:

   ivai-gmail run --account {account_name}

3. The first time you run triage, a browser window will open
   to authorize the application. After authorization, a token
   will be saved for future use.
"""
        self.console.print(Panel(next_steps, border_style="green", title="✓ Setup Complete"))
