"""MCP resource implementations for Gmail Triage.

Resources expose read-only data to AI agents through the MCP protocol.
All functions return JSON strings (not dicts) as required by MCP.

SECURITY: Never expose credentials, tokens, or sensitive file paths!
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path


# Global variable to track server start time
_server_start_time = time.time()


def get_uptime() -> float:
    """Get server uptime in seconds."""
    return time.time() - _server_start_time


def status_resource() -> str:
    """Expose server status and metadata.

    Provides current server health, version, and uptime information.
    This is useful for monitoring and debugging MCP connections.

    Returns:
        JSON string with server status information including:
        - status: Current health ("ok" | "degraded" | "error")
        - version: Application version
        - uptime_seconds: Time since server started
        - service: Service name identifier
        - timestamp: Current ISO-format timestamp
        - python_version: Python runtime version
    """
    import sys

    status = {
        "status": "ok",
        "version": "1.0.0",
        "uptime_seconds": round(get_uptime(), 2),
        "service": "gmail-triage-mcp",
        "timestamp": datetime.now().isoformat(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "environment": {
            "platform": sys.platform,
            "pid": os.getpid()
        }
    }
    return json.dumps(status, indent=2)


def config_resource() -> str:
    """Expose sanitized configuration (NEVER exposes secrets!).

    Returns safe configuration information that helps AI agents understand
    the available accounts and settings WITHOUT exposing sensitive data.

    SECURITY NOTES:
    - Credentials files: Only returned as boolean "has_credentials"
    - Token files: Never exposed
    - File paths: Only basenames returned, never full paths
    - Account names: Safe to expose (user-defined identifiers)

    Returns:
        JSON string with safe configuration information including:
        - config_file: Name of config file (not full path)
        - accounts: List of account info (names, labels, settings)
        - ollama: LLM model settings (safe to expose)
        - runtime: Safe runtime settings (dry_run, max_emails, etc.)
        - labels: Available label mappings
    """
    from gmail_triage.config import Config

    config_info = {
        "config_file": None,
        "accounts": [],
        "ollama": {},
        "runtime": {},
        "labels": {},
        "note": "Credentials and tokens are never exposed via this resource"
    }

    try:
        # Try to load actual config
        config_path = Path("config.local.yaml")
        if not config_path.exists():
            config_path = Path("config.yaml")

        if config_path.exists():
            # Only return the basename, not full path (security)
            config_info["config_file"] = config_path.name

            # Load config safely
            config = Config(str(config_path))

            # Ollama settings (safe to expose)
            config_info["ollama"] = {
                "model": config.ollama_model,
                "url": config.ollama_url,
                "temperature": config.ollama_temperature,
                "timeout": config.ollama_timeout
            }

            # Runtime settings (safe to expose)
            config_info["runtime"] = {
                "dry_run": config.dry_run,
                "max_emails_per_account": config.max_emails_per_account,
                "rate_limit_delay": config.rate_limit_delay,
                "log_level": config.log_level
            }

            # Default labels (safe to expose)
            config_info["labels"] = config.default_labels

            # Account information (sanitized!)
            for account in config.get_accounts():
                # Only include safe metadata
                account_info = {
                    "name": account["name"],
                    "enabled": True,  # Already filtered by get_accounts()
                    "query": account.get("query", config.default_query),
                    "labels": list(account["labels"].values()),
                    "custom_tags": account.get("custom_tags", []),
                    # Security: Only indicate IF credentials exist, not the path
                    "has_credentials": Path(account["credentials_file"]).exists(),
                    "has_token": Path(account["token_file"]).exists()
                }
                config_info["accounts"].append(account_info)

    except Exception as e:
        # If config loading fails, return minimal info
        config_info["error"] = f"Config not available: {str(e)}"
        config_info["note"] = "Config file may not exist or be invalid"

    return json.dumps(config_info, indent=2)


def categories_resource() -> str:
    """Expose available email categories with detailed descriptions.

    Returns the complete category taxonomy used by Gmail Triage for
    email classification. This helps AI agents understand how emails
    are organized and what each category means.

    Categories:
    - to_answer: Requires response (high priority)
    - to_read: Informational (medium priority)
    - to_hide: Low priority/spam (auto-archived)
    - error: Processing failures
    - processed: Successfully triaged marker

    Returns:
        JSON string with category definitions including:
        - name: Category identifier
        - description: Human-readable purpose
        - label: Gmail label applied
        - archive_from_inbox: Whether emails are auto-archived
        - color: UI color hint
        - priority: Numeric priority (1=highest)
        - examples: Example email types
    """
    categories = {
        "to_answer": {
            "name": "to_answer",
            "description": "Emails requiring a response or action from you",
            "label": "ai/to_answer",
            "archive_from_inbox": False,
            "color": "red",
            "priority": 1,
            "examples": [
                "Direct questions requiring your reply",
                "Meeting requests needing confirmation",
                "Action items assigned to you",
                "Important decision requests"
            ],
            "recommended_action": "Review and respond promptly"
        },
        "to_read": {
            "name": "to_read",
            "description": "Informational emails worth reading but not requiring immediate action",
            "label": "ai/to_read",
            "archive_from_inbox": False,
            "color": "blue",
            "priority": 2,
            "examples": [
                "Team updates and announcements",
                "Newsletter content of interest",
                "Project status reports",
                "Industry news and articles"
            ],
            "recommended_action": "Read when you have time"
        },
        "to_hide": {
            "name": "to_hide",
            "description": "Low priority emails - automatically archived from inbox",
            "label": "ai/to_hide",
            "archive_from_inbox": True,
            "color": "gray",
            "priority": 3,
            "examples": [
                "Marketing and promotional emails",
                "Automated system notifications",
                "Social media updates",
                "Low-value newsletters"
            ],
            "recommended_action": "Automatically archived, review if needed"
        },
        "error": {
            "name": "error",
            "description": "Processing errors that need manual review",
            "label": "ai/error",
            "archive_from_inbox": False,
            "color": "yellow",
            "priority": 0,
            "examples": [
                "Emails that caused LLM processing errors",
                "Malformed or unparseable content",
                "API failures during triage"
            ],
            "recommended_action": "Review and recategorize manually"
        },
        "processed": {
            "name": "processed",
            "description": "Marker label applied to all successfully triaged emails",
            "label": "ai/processed",
            "archive_from_inbox": False,
            "color": "green",
            "priority": 99,
            "examples": [
                "Any email that has been categorized"
            ],
            "recommended_action": "Used for filtering - prevents re-processing"
        }
    }

    metadata = {
        "categories": categories,
        "total_categories": len(categories),
        "default_category": "error",
        "note": "Categories are mutually exclusive (except 'processed' which is added to all)"
    }

    return json.dumps(metadata, indent=2)
