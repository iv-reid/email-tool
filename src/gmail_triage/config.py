"""Configuration management for Gmail Triage"""

import os
from pathlib import Path
from typing import Dict, List

import yaml

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    # Load .env file from project root
    env_path = Path(__file__).parents[2] / '.env'
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    # python-dotenv not installed, environment variables must be set manually
    pass


class Config:
    """Configuration manager for multi-account Gmail triage"""

    def __init__(self, config_path: str = "config.yaml"):
        # Convert to absolute path to handle relative paths correctly
        self.config_path = Path(config_path)

        # If relative path, try to find config in multiple locations
        if not self.config_path.is_absolute():
            self.config_path = self._find_config_file(config_path)

        # Try local config first, then fall back to default
        # Look for config.local.yaml in the same directory as config.yaml
        local_config = self.config_path.parent / "config.local.yaml"
        if local_config.exists():
            self.config_path = local_config

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Config file not found: {self.config_path}\n"
                f"Current working directory: {Path.cwd()}\n"
                f"Searched locations:\n"
                f"  - Current directory: {Path.cwd()}\n"
                f"  - Project directory: {Path(__file__).parents[2]}\n"
                f"  - User home: {Path.home()}\n"
                "Copy config.yaml to config.local.yaml and customize it."
            )

        # Load the config file
        self._load_config()

    def _find_config_file(self, config_filename: str) -> Path:
        """Search for config file in multiple locations"""
        # List of locations to search (in order of priority)
        search_locations = [
            # 1. Current working directory
            Path.cwd() / config_filename,
            Path.cwd() / f"{config_filename.replace('.yaml', '.local.yaml')}",

            # 2. Project root directory (where the package is installed)
            Path(__file__).parents[2] / config_filename,
            Path(__file__).parents[2] / f"{config_filename.replace('.yaml', '.local.yaml')}",

            # 3. User's home directory
            Path.home() / f".ivai-gmail/{config_filename}",
            Path.home() / f".ivai-gmail/{config_filename.replace('.yaml', '.local.yaml')}",

            # 4. Config directory in project
            Path(__file__).parents[2] / "config" / config_filename,
            Path(__file__).parents[2] / "config" / f"{config_filename.replace('.yaml', '.local.yaml')}",
        ]

        # Return first existing file
        for location in search_locations:
            if location.exists():
                return location

        # If not found, return the original path (will fail with helpful error)
        return Path.cwd() / config_filename

    def _load_config(self):
        """Load and parse the config file"""
        with open(self.config_path, 'r') as f:
            self.data = yaml.safe_load(f)

        # CLI argument overrides
        self._dry_run_override = None
        self._full_scan_override = None
        self._max_emails_override = None

    @property
    def ollama_model(self) -> str:
        return os.getenv('OLLAMA_MODEL', self.data['ollama']['model'])

    @property
    def ollama_url(self) -> str:
        return os.getenv('OLLAMA_URL', self.data['ollama']['url'])

    @property
    def ollama_temperature(self) -> float:
        return float(os.getenv('OLLAMA_TEMPERATURE', self.data['ollama']['temperature']))

    @property
    def ollama_timeout(self) -> int:
        return int(os.getenv('OLLAMA_TIMEOUT', self.data['ollama']['timeout']))

    @property
    def gmail_scopes(self) -> List[str]:
        return self.data['gmail']['scopes']

    @property
    def default_query(self) -> str:
        return self.data['gmail']['default_query']

    @property
    def default_labels(self) -> Dict[str, str]:
        return self.data['gmail']['default_labels']

    @property
    def archive_categories(self) -> Dict[str, bool]:
        """Get archive settings for each category (which should be removed from INBOX)"""
        return self.data['gmail'].get('archive_categories', {
            'hide': True,
            'read': False,
            'answer': False,
            'error': False
        })

    @property
    def dry_run(self) -> bool:
        if self._dry_run_override is not None:
            return self._dry_run_override
        return os.getenv('DRY_RUN', str(self.data['runtime']['dry_run'])).lower() in ('true', '1', 'yes')

    @property
    def full_scan(self) -> bool:
        """Whether to process ALL emails (no date filter) or just recent ones"""
        if self._full_scan_override is not None:
            return self._full_scan_override
        return os.getenv('FULL_SCAN', 'false').lower() in ('true', '1', 'yes')

    @property
    def max_emails_per_account(self) -> int:
        if self._max_emails_override is not None:
            return self._max_emails_override
        return int(os.getenv('MAX_EMAILS', self.data['runtime']['max_emails_per_account']))

    @property
    def rate_limit_delay(self) -> float:
        return float(os.getenv('RATE_LIMIT_DELAY', self.data['runtime']['rate_limit_delay']))

    @property
    def log_level(self) -> str:
        return os.getenv('LOG_LEVEL', self.data['runtime']['log_level'])

    @property
    def log_file(self) -> str:
        return os.getenv('LOG_FILE', self.data['runtime']['log_file'])

    def get_accounts(self, filter_names: List[str] = None) -> List[Dict]:
        """
        Get list of enabled accounts with merged settings

        Args:
            filter_names: Optional list of account names to filter by.
                         If provided, only return accounts with names in this list.
        """
        accounts = []
        for acc in self.data.get('accounts', []):
            if not acc.get('enabled', True):
                continue

            # Filter by account names if specified
            if filter_names and acc['name'] not in filter_names:
                continue

            # Merge default labels with account-specific overrides
            labels = self.default_labels.copy()
            if 'labels' in acc:
                labels.update(acc['labels'])

            account_config = {
                'name': acc['name'],
                'credentials_file': acc['credentials_file'],
                'token_file': acc['token_file'],
                'query': acc.get('query', self.default_query),
                'labels': labels,
                'custom_tags': acc.get('custom_tags', [])  # Custom tags per account
            }
            accounts.append(account_config)

        return accounts
