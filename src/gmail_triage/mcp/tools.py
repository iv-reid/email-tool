"""MCP tool implementations for Gmail Triage.

This module implements all MCP tools for the Gmail Triage system.
These functions are designed to be decorated by FastMCP in mcp_server.py.

Dependencies will be injected via init_tools() in mcp_server.py.
"""

import time
import logging
from typing import Annotated, Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from ..runtime.di import ServiceContainer
from ..config import Config
from ..gmail_client import GmailAccount
from ..email_parser import parse_message
from .rate_limiter import RateLimiter, RateLimitExceeded
from .streaming import ProgressStreamer


# Global instances (will be initialized in mcp_server.py via init_tools())
_container: Optional[ServiceContainer] = None
_logger: Optional[logging.Logger] = None
_rate_limiter: Optional[RateLimiter] = None
_streamer: Optional[ProgressStreamer] = None


def init_tools(
    container: ServiceContainer,
    logger: logging.Logger,
    rate_limiter: RateLimiter,
    streamer: ProgressStreamer
) -> None:
    """Initialize tool dependencies (called from mcp_server.py)."""
    global _container, _logger, _rate_limiter, _streamer
    _container = container
    _logger = logger
    _rate_limiter = rate_limiter
    _streamer = streamer


def _check_initialized():
    """Ensure dependencies are initialized."""
    if _container is None or _logger is None:
        raise RuntimeError(
            "Tools not initialized. Call init_tools() from mcp_server.py first."
        )


# ============================================================================
# Core Tools
# ============================================================================

async def list_accounts() -> dict:
    """List all configured Gmail accounts.

    Returns information about all configured Gmail accounts including
    their names, enabled status, configured labels, and custom tags.

    Returns:
        {
            "accounts": [
                {
                    "name": "personal",
                    "enabled": true,
                    "labels": ["ai/to_answer", "ai/to_read", "ai/to_hide"],
                    "custom_tags": ["2025", "reviewed"]
                }
            ],
            "total": 1
        }
    """
    _check_initialized()
    _logger.info("MCP: list_accounts called")

    try:
        accounts = _container.config.get_accounts()

        result = {
            "accounts": [
                {
                    "name": acc["name"],
                    "enabled": acc.get("enabled", True),
                    "labels": list(acc.get("labels", {}).values()),
                    "custom_tags": acc.get("custom_tags", [])
                }
                for acc in accounts
            ],
            "total": len(accounts)
        }

        _logger.info(f"MCP: list_accounts returned {result['total']} account(s)")
        return result

    except Exception as e:
        _logger.error(f"MCP: list_accounts failed: {e}")
        return {
            "error": str(e),
            "accounts": [],
            "total": 0
        }


async def triage_emails(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Maximum emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
) -> dict:
    """Triage emails for a Gmail account using LLM categorization.

    This is the main triage operation that processes emails and categorizes
    them using the LLM. It returns a summary of results without streaming.

    Args:
        account: Account name from config.yaml
        max_emails: Maximum number of emails to process (default: 10)
        dry_run: If True, preview changes without applying labels (default: True)

    Returns:
        {
            "account": "personal",
            "processed": 10,
            "categories": {
                "to_answer": 3,
                "to_read": 5,
                "to_hide": 2
            },
            "dry_run": true,
            "duration_seconds": 45.2,
            "actionable_emails": [
                {
                    "category": "to_answer",
                    "subject": "Re: Project update",
                    "from": "colleague@example.com",
                    "summary": "Needs response about timeline"
                }
            ]
        }
    """
    _check_initialized()
    _logger.info(f"MCP: triage_emails called for account={account}, max_emails={max_emails}, dry_run={dry_run}")

    start_time = time.time()

    try:
        # Validate account exists
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            _logger.error(f"MCP: Account '{account}' not found in config")
            return {
                "error": f"Account '{account}' not found in config.yaml",
                "account": account,
                "processed": 0,
                "categories": {},
                "dry_run": dry_run,
                "duration_seconds": round(time.time() - start_time, 2)
            }

        # Apply overrides to config
        _container.apply_overrides(dry_run=dry_run, max_emails=max_emails)

        # Create Gmail account
        acc_config = account_configs[0]
        gmail_account = _container.create_gmail_account(acc_config)

        # Run triage
        _logger.info(f"MCP: Running triage for account '{account}'")
        triage_fn = _container.get_triage_function()
        results = triage_fn(
            gmail_account,
            _container.ollama,
            _container.config,
            _logger
        )

        # Aggregate statistics
        categories = {}
        actionable_emails = []

        for result in results:
            cat = result.get('category', 'error')
            categories[cat] = categories.get(cat, 0) + 1

            # Collect actionable emails (read/answer categories)
            if cat in ('read', 'answer'):
                actionable_emails.append({
                    "category": cat,
                    "subject": result.get('subject', ''),
                    "from": result.get('from', ''),
                    "summary": result.get('summary', ''),
                    "importance": result.get('importance', 0)
                })

        duration = time.time() - start_time

        response = {
            "account": account,
            "processed": len(results),
            "categories": categories,
            "dry_run": dry_run,
            "duration_seconds": round(duration, 2),
            "actionable_emails": actionable_emails
        }

        _logger.info(f"MCP: triage_emails completed for '{account}' - processed {len(results)} emails in {duration:.2f}s")
        return response

    except Exception as e:
        _logger.error(f"MCP: triage_emails failed for '{account}': {e}")
        return {
            "error": str(e),
            "account": account,
            "processed": 0,
            "categories": {},
            "dry_run": dry_run,
            "duration_seconds": round(time.time() - start_time, 2)
        }


async def triage_emails_stream(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Maximum emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
):
    """Stream triage progress in real-time.

    This is the streaming version of triage_emails that yields progress
    updates as emails are processed. Use this for real-time feedback
    during long operations.

    Args:
        account: Account name from config.yaml
        max_emails: Maximum number of emails to process
        dry_run: If True, preview changes without applying labels

    Yields:
        Progress messages as strings
    """
    _check_initialized()
    _logger.info(f"MCP: triage_emails_stream called for account={account}, max_emails={max_emails}, dry_run={dry_run}")

    try:
        # Validate account exists
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            yield f"ERROR: Account '{account}' not found in config.yaml"
            return

        # Apply overrides
        _container.apply_overrides(dry_run=dry_run, max_emails=max_emails)

        # Create Gmail account
        acc_config = account_configs[0]
        gmail_account = _container.create_gmail_account(acc_config)

        # Authenticate
        yield f"Authenticating account '{account}'..."
        gmail_account.authenticate()
        gmail_account.ensure_labels()

        # Get emails to process
        yield f"Searching for emails (max: {max_emails})..."
        email_ids = gmail_account.search_messages(max_results=max_emails)

        if not email_ids:
            yield f"No emails found for account '{account}'"
            return

        # Process emails with streaming
        async def process_single_email(email_id: str) -> Dict[str, Any]:
            """Process a single email and return result."""
            msg = gmail_account.get_message(email_id)
            subject, sender, body, thread_id = parse_message(msg)

            # Categorize with LLM
            email_text = f"From: {sender}\nSubject: {subject}\n\n{body[:8000]}"
            result = _container.ollama.categorize(email_text, subject)

            category = result.get('category', 'error')

            # Apply labels
            label_map = {
                'hide': gmail_account.label_ids.get('to_hide'),
                'read': gmail_account.label_ids.get('to_read'),
                'answer': gmail_account.label_ids.get('to_answer'),
                'error': gmail_account.label_ids.get('error'),
            }

            add_labels = [
                label_map.get(category, gmail_account.label_ids.get('error')),
                gmail_account.label_ids.get('processed')
            ]

            # Filter out None values
            add_labels = [lbl for lbl in add_labels if lbl is not None]

            # Apply labels
            gmail_account.apply_labels(email_id, add_ids=add_labels)

            return {
                'subject': subject,
                'category': category,
                'from': sender,
                'summary': result.get('summary', ''),
                'importance': result.get('importance', 0)
            }

        # Stream progress
        async for progress_msg in _streamer.stream_triage(
            account_name=account,
            emails=email_ids,
            triage_fn=process_single_email
        ):
            yield progress_msg

        _logger.info(f"MCP: triage_emails_stream completed for '{account}'")

    except Exception as e:
        _logger.error(f"MCP: triage_emails_stream failed for '{account}': {e}")
        yield f"ERROR: {str(e)}"


async def search_emails(
    account: Annotated[str, "Account name"],
    query: Annotated[str, "Gmail search query (e.g., 'is:unread label:important')"],
    max_results: Annotated[int, "Maximum results"] = 20
) -> dict:
    """Search emails in a Gmail account.

    Uses Gmail's advanced search syntax to find emails matching the query.
    Returns email metadata including subject, sender, snippet, and labels.

    Args:
        account: Account name from config.yaml
        query: Gmail search query syntax (e.g., "is:unread", "from:boss@example.com", "newer_than:7d")
        max_results: Maximum number of results (default: 20)

    Returns:
        {
            "account": "personal",
            "query": "is:unread",
            "results": [
                {
                    "id": "abc123",
                    "subject": "Meeting tomorrow",
                    "from": "boss@company.com",
                    "snippet": "Don't forget about our 9am meeting...",
                    "labels": ["INBOX", "UNREAD", "IMPORTANT"],
                    "date": "2025-10-26T10:30:00Z"
                }
            ],
            "total": 15,
            "returned": 15
        }
    """
    _check_initialized()
    _logger.info(f"MCP: search_emails called for account={account}, query='{query}', max_results={max_results}")

    try:
        # Validate account
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            _logger.error(f"MCP: Account '{account}' not found")
            return {
                "error": f"Account '{account}' not found in config.yaml",
                "account": account,
                "query": query,
                "results": [],
                "total": 0,
                "returned": 0
            }

        # Create Gmail account
        gmail_account = _container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        # Override query temporarily
        original_query = gmail_account.account['query']
        gmail_account.account['query'] = query

        # Search
        _logger.info(f"MCP: Searching Gmail for '{query}'")
        message_ids = gmail_account.search_messages(max_results=max_results)

        # Get message details
        results = []
        for msg_id in message_ids:
            msg_data = gmail_account.get_message(msg_id)

            # Parse headers
            headers = {h['name'].lower(): h['value'] for h in msg_data['payload'].get('headers', [])}

            results.append({
                "id": msg_id,
                "subject": headers.get('subject', '(No subject)'),
                "from": headers.get('from', 'Unknown'),
                "snippet": msg_data.get('snippet', ''),
                "labels": msg_data.get('labelIds', []),
                "date": headers.get('date', '')
            })

        # Restore original query
        gmail_account.account['query'] = original_query

        response = {
            "account": account,
            "query": query,
            "results": results,
            "total": len(results),
            "returned": len(results)
        }

        _logger.info(f"MCP: search_emails found {len(results)} result(s) for '{account}'")
        return response

    except Exception as e:
        _logger.error(f"MCP: search_emails failed for '{account}': {e}")
        return {
            "error": str(e),
            "account": account,
            "query": query,
            "results": [],
            "total": 0,
            "returned": 0
        }


# ============================================================================
# Advanced Tools
# ============================================================================

async def get_account_stats(
    account: Annotated[str, "Account name"]
) -> dict:
    """Get statistics for a Gmail account.

    Returns email counts, unread counts, and label statistics.
    Useful for monitoring account status and email volume.

    Args:
        account: Account name from config.yaml

    Returns:
        {
            "account": "personal",
            "total_messages": 1000,
            "total_threads": 750,
            "labels": {
                "INBOX": {
                    "name": "INBOX",
                    "messages_total": 100,
                    "messages_unread": 47,
                    "threads_total": 80,
                    "threads_unread": 35
                },
                "Label_123": {
                    "name": "ai/to_answer",
                    "messages_total": 12,
                    "messages_unread": 5,
                    "threads_total": 10,
                    "threads_unread": 4
                }
            },
            "unread_count": 47
        }
    """
    _check_initialized()
    _logger.info(f"MCP: get_account_stats called for account={account}")

    try:
        # Validate account
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            _logger.error(f"MCP: Account '{account}' not found")
            return {
                "error": f"Account '{account}' not found in config.yaml",
                "account": account
            }

        # Create Gmail account and authenticate
        gmail_account = _container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        # Get profile info
        _logger.info(f"MCP: Fetching profile info for '{account}'")
        profile = gmail_account.service.users().getProfile(userId='me').execute()

        # Get all labels with statistics
        _logger.info(f"MCP: Fetching label statistics for '{account}'")
        labels_response = gmail_account.service.users().labels().list(userId='me').execute()
        labels_data = {}

        for label in labels_response.get('labels', []):
            label_id = label['id']
            label_name = label['name']

            # Get detailed stats for this label
            label_details = gmail_account.service.users().labels().get(
                userId='me',
                id=label_id
            ).execute()

            labels_data[label_id] = {
                "name": label_name,
                "messages_total": label_details.get('messagesTotal', 0),
                "messages_unread": label_details.get('messagesUnread', 0),
                "threads_total": label_details.get('threadsTotal', 0),
                "threads_unread": label_details.get('threadsUnread', 0)
            }

        # Calculate total unread (from INBOX or UNREAD label)
        unread_count = labels_data.get('INBOX', {}).get('messages_unread', 0)
        if 'UNREAD' in labels_data:
            unread_count = labels_data['UNREAD'].get('messages_total', unread_count)

        response = {
            "account": account,
            "total_messages": profile.get('messagesTotal', 0),
            "total_threads": profile.get('threadsTotal', 0),
            "labels": labels_data,
            "unread_count": unread_count
        }

        _logger.info(f"MCP: get_account_stats completed for '{account}' - {response['total_messages']} messages")
        return response

    except Exception as e:
        _logger.error(f"MCP: get_account_stats failed for '{account}': {e}")
        return {
            "error": str(e),
            "account": account
        }


async def verify_setup(
    account: Annotated[str, "Account name"]
) -> dict:
    """Verify Gmail API setup for an account.

    Checks credentials file, token validity, API connectivity, and
    required labels. Useful for troubleshooting setup issues.

    Args:
        account: Account name from config.yaml

    Returns:
        {
            "account": "personal",
            "credentials_exist": true,
            "credentials_valid": true,
            "token_exists": true,
            "token_valid": true,
            "api_accessible": true,
            "labels_exist": true,
            "required_labels": ["ai/to_answer", "ai/to_read", "ai/to_hide"],
            "missing_labels": [],
            "setup_complete": true,
            "message": "All checks passed!"
        }
    """
    _check_initialized()
    _logger.info(f"MCP: verify_setup called for account={account}")

    checks = {
        "account": account,
        "credentials_exist": False,
        "credentials_valid": False,
        "token_exists": False,
        "token_valid": False,
        "api_accessible": False,
        "labels_exist": False,
        "required_labels": [],
        "missing_labels": [],
        "setup_complete": False,
        "message": ""
    }

    try:
        # Validate account exists in config
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            checks["message"] = f"Account '{account}' not found in config.yaml"
            _logger.error(checks["message"])
            return checks

        acc_config = account_configs[0]

        # Check credentials file
        creds_path = Path(acc_config['credentials_file'])
        checks["credentials_exist"] = creds_path.exists()

        if not checks["credentials_exist"]:
            checks["message"] = f"Credentials file not found: {creds_path}"
            _logger.warning(checks["message"])
            return checks

        # Validate credentials file format (basic check)
        try:
            import json
            with open(creds_path, 'r') as f:
                creds_data = json.load(f)
                # Basic validation - should have installed or web key
                if 'installed' in creds_data or 'web' in creds_data:
                    checks["credentials_valid"] = True
        except Exception as e:
            checks["message"] = f"Invalid credentials file format: {e}"
            _logger.warning(checks["message"])
            return checks

        # Check token file
        token_path = Path(acc_config['token_file'])
        checks["token_exists"] = token_path.exists()

        # Try to authenticate (this will test token validity and API access)
        try:
            gmail_account = _container.create_gmail_account(acc_config)
            gmail_account.authenticate()

            checks["token_valid"] = True
            checks["api_accessible"] = True

            # Check labels
            _logger.info(f"MCP: Checking labels for '{account}'")
            existing_labels = gmail_account.service.users().labels().list(userId='me').execute().get('labels', [])
            label_names = {lbl['name'] for lbl in existing_labels}

            # Get required labels from config
            required_labels = list(acc_config.get('labels', {}).values())
            checks["required_labels"] = required_labels

            # Check which labels are missing
            missing_labels = [lbl for lbl in required_labels if lbl not in label_names]
            checks["missing_labels"] = missing_labels
            checks["labels_exist"] = len(missing_labels) == 0

            # Overall status
            checks["setup_complete"] = all([
                checks["credentials_valid"],
                checks["token_valid"],
                checks["api_accessible"],
                checks["labels_exist"]
            ])

            if checks["setup_complete"]:
                checks["message"] = "All checks passed! Setup is complete."
            elif missing_labels:
                checks["message"] = f"Setup incomplete. Missing labels: {', '.join(missing_labels)}"
            else:
                checks["message"] = "Setup incomplete. Check the details above."

        except Exception as e:
            checks["message"] = f"Authentication or API error: {str(e)}"
            _logger.error(checks["message"])

        _logger.info(f"MCP: verify_setup completed for '{account}' - setup_complete={checks['setup_complete']}")
        return checks

    except Exception as e:
        checks["message"] = f"Verification failed: {str(e)}"
        _logger.error(f"MCP: verify_setup failed for '{account}': {e}")
        return checks


async def create_label(
    account: Annotated[str, "Account name"],
    label_name: Annotated[str, "Label name to create (e.g., 'ai/urgent' or 'project/2025')"]
) -> dict:
    """Create a new Gmail label.

    Creates a new label in the specified account. Supports nested labels
    using the '/' separator (e.g., 'ai/urgent' creates 'urgent' under 'ai').

    Args:
        account: Account name from config.yaml
        label_name: Label name to create (supports nested labels with '/')

    Returns:
        {
            "account": "personal",
            "label_name": "ai/urgent",
            "label_id": "Label_123",
            "created": true,
            "already_existed": false,
            "message": "Label 'ai/urgent' created successfully"
        }
    """
    _check_initialized()
    _logger.info(f"MCP: create_label called for account={account}, label_name='{label_name}'")

    try:
        # Validate account
        account_configs = _container.config.get_accounts(filter_names=[account])
        if not account_configs:
            _logger.error(f"MCP: Account '{account}' not found")
            return {
                "error": f"Account '{account}' not found in config.yaml",
                "account": account,
                "label_name": label_name,
                "label_id": None,
                "created": False,
                "already_existed": False
            }

        # Create Gmail account and authenticate
        gmail_account = _container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        # Check if label already exists
        _logger.info(f"MCP: Checking if label '{label_name}' exists")
        existing_labels = gmail_account.service.users().labels().list(userId='me').execute().get('labels', [])
        label_map = {lbl['name']: lbl['id'] for lbl in existing_labels}

        if label_name in label_map:
            _logger.info(f"MCP: Label '{label_name}' already exists")
            return {
                "account": account,
                "label_name": label_name,
                "label_id": label_map[label_name],
                "created": False,
                "already_existed": True,
                "message": f"Label '{label_name}' already exists"
            }

        # Create the label
        _logger.info(f"MCP: Creating label '{label_name}'")
        new_label = gmail_account.service.users().labels().create(
            userId='me',
            body={
                'name': label_name,
                'labelListVisibility': 'labelShow',
                'messageListVisibility': 'show'
            }
        ).execute()

        response = {
            "account": account,
            "label_name": label_name,
            "label_id": new_label['id'],
            "created": True,
            "already_existed": False,
            "message": f"Label '{label_name}' created successfully"
        }

        _logger.info(f"MCP: create_label completed - created '{label_name}' with ID {new_label['id']}")
        return response

    except Exception as e:
        _logger.error(f"MCP: create_label failed for '{account}': {e}")
        return {
            "error": str(e),
            "account": account,
            "label_name": label_name,
            "label_id": None,
            "created": False,
            "already_existed": False
        }


# ============================================================================
# Tool Registry (for mcp_server.py to register with FastMCP)
# ============================================================================

# Export all tools for registration
ALL_TOOLS = [
    list_accounts,
    triage_emails,
    triage_emails_stream,
    search_emails,
    get_account_stats,
    verify_setup,
    create_label,
]
