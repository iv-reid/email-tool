"""Protocol interfaces for Gmail Triage (Hexagonal Architecture - Ports)"""

from typing import Protocol, List, Dict, Any
import logging


class EmailAccount(Protocol):
    """Protocol for email account operations"""

    def authenticate(self) -> None:
        """Authenticate with the email service"""
        ...

    def ensure_labels(self) -> None:
        """Ensure all required labels exist"""
        ...

    def search_messages(self, max_results: int) -> List[str]:
        """Search for messages matching the account's query"""
        ...

    def get_message(self, msg_id: str) -> Dict[str, Any]:
        """Get a message by ID"""
        ...

    def apply_labels(self, msg_id: str, add_ids: List[str] = None, remove_ids: List[str] = None) -> None:
        """Apply labels to a message"""
        ...


class LLMClient(Protocol):
    """Protocol for LLM categorization"""

    def categorize(self, email_text: str, subject: str) -> Dict[str, Any]:
        """Categorize an email using LLM

        Returns:
            Dict containing:
                - category: str (hide, read, answer, error)
                - importance: int (0-10)
                - reason: str
                - summary: str
                - action_items: List[str]
        """
        ...


class ConfigProvider(Protocol):
    """Protocol for configuration management"""

    @property
    def dry_run(self) -> bool:
        """Whether to run in dry-run mode"""
        ...

    @property
    def max_emails_per_account(self) -> int:
        """Maximum emails to process per account"""
        ...

    @property
    def rate_limit_delay(self) -> float:
        """Delay between API calls in seconds"""
        ...

    @property
    def full_scan(self) -> bool:
        """Whether to process all emails (remove date filters)"""
        ...

    @property
    def archive_categories(self) -> Dict[str, bool]:
        """Which categories should be archived (removed from INBOX)"""
        ...

    def get_accounts(self, filter_names: List[str] = None) -> List[Dict[str, Any]]:
        """Get account configurations, optionally filtered by name"""
        ...


class TriageService(Protocol):
    """Protocol for email triage service"""

    def triage_account(
        self,
        account: EmailAccount,
        ollama: LLMClient,
        config: ConfigProvider,
        logger: logging.Logger
    ) -> List[Dict[str, Any]]:
        """Triage emails for a single account

        Returns:
            List of actionable items with metadata
        """
        ...
