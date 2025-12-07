"""Dependency Injection Factory for Gmail Triage"""

import logging
from typing import Dict, Any
from pathlib import Path

from ..config import Config
from ..ollama_client import OllamaClient
from ..gmail_client import GmailAccount
from .. import triage
from rich.console import Console


class ServiceContainer:
    """Dependency injection container following Factory pattern"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self._config = None
        self._console = None
        self._logger = None
        self._ollama = None

    @property
    def config(self) -> Config:
        """Lazy-load configuration"""
        if self._config is None:
            self._config = Config(self.config_path)
        return self._config

    @property
    def console(self) -> Console:
        """Lazy-load Rich console"""
        if self._console is None:
            self._console = Console()
        return self._console

    @property
    def logger(self) -> logging.Logger:
        """Lazy-load logger"""
        if self._logger is None:
            self._logger = self._setup_logger()
        return self._logger

    @property
    def ollama(self) -> OllamaClient:
        """Lazy-load Ollama client"""
        if self._ollama is None:
            self._ollama = OllamaClient(self.config, self.logger)
        return self._ollama

    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('gmail_triage')
        logger.setLevel(getattr(logging, self.config.log_level))
        logger.handlers.clear()

        # File handler
        log_file = Path(self.config.log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.DEBUG)

        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(getattr(logging, self.config.log_level))

        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        logger.addHandler(fh)
        logger.addHandler(ch)

        return logger

    def create_gmail_account(self, account_config: Dict[str, Any]) -> GmailAccount:
        """Factory method to create GmailAccount instances"""
        return GmailAccount(self.config, account_config, self.logger)

    def get_triage_function(self):
        """Get the triage function from the triage module"""
        return triage.triage_account

    def apply_overrides(
        self,
        dry_run: bool = None,
        full_scan: bool = None,
        max_emails: int = None
    ) -> None:
        """Apply CLI overrides to configuration"""
        if dry_run is not None:
            self.config._dry_run_override = dry_run
        if full_scan is not None:
            self.config._full_scan_override = full_scan
        if max_emails is not None:
            self.config._max_emails_override = max_emails


def build_container(config_path: str = "config.yaml") -> ServiceContainer:
    """Build and return a service container

    This is the main entry point for dependency injection.
    Usage in CLI:
        container = build_container(config_path)
        config = container.config
        logger = container.logger
        ollama = container.ollama
    """
    return ServiceContainer(config_path)
