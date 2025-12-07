#!/usr/bin/env python3
"""MCP Server for Gmail Triage - Model Context Protocol Integration

This module provides the main MCP server entry point for Gmail Triage,
enabling AI agents like Claude Desktop to interact with Gmail programmatically.

Features:
- 7 MCP tools for Gmail operations (list_accounts, triage_emails,
  triage_emails_stream, search_emails, get_account_stats, verify_setup, create_label)
- 3 MCP resources for configuration and status
- Rate limiting to prevent API quota exhaustion
- Event queue for TUI monitoring
- Both stdio-only and stdio+TUI modes
"""

import time
import asyncio
import logging
import sys
import json
from datetime import datetime
from typing import Annotated, Optional
from pathlib import Path

# FastMCP imports
try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("Error: mcp and fastmcp packages required. Install with: pip install mcp fastmcp", file=sys.stderr)
    sys.exit(1)

# Gmail Triage imports
from gmail_triage.runtime.di import ServiceContainer
from gmail_triage.mcp.rate_limiter import RateLimiter, RateLimitExceeded

# Initialize FastMCP server
mcp = FastMCP("gmail-triage")

# Global instances
container: Optional[ServiceContainer] = None
rate_limiter: Optional[RateLimiter] = None
mcp_event_queue: Optional[asyncio.Queue] = None
server_start_time: float = time.time()

# Logger
logger = logging.getLogger(__name__)


def initialize_globals(config_path: str = "config.yaml"):
    """Initialize global instances for MCP server.

    Args:
        config_path: Path to configuration file
    """
    global container, rate_limiter, mcp_event_queue

    try:
        # Initialize service container
        container = ServiceContainer(config_path)

        # Initialize rate limiter
        rate_limiter = RateLimiter()

        # Initialize event queue for TUI
        mcp_event_queue = asyncio.Queue()

        logger.info("MCP server globals initialized")

    except Exception as e:
        print(f"Error initializing MCP server: {e}", file=sys.stderr)
        sys.exit(1)


def push_event(event_type: str, **kwargs):
    """Push event to TUI monitoring queue.

    Args:
        event_type: Type of event (tool_call, tool_result, tool_error, rate_limit, progress)
        **kwargs: Additional event data
    """
    if mcp_event_queue is not None:
        try:
            event = {
                "type": event_type,
                "timestamp": datetime.now(),
                **kwargs
            }
            # Use asyncio.create_task if in async context
            try:
                asyncio.create_task(mcp_event_queue.put(event))
            except RuntimeError:
                # Not in async context, use get_event_loop
                try:
                    loop = asyncio.get_event_loop()
                    loop.create_task(mcp_event_queue.put(event))
                except Exception:
                    pass  # Silently fail if event queue is unavailable
        except Exception as e:
            logger.debug(f"Failed to push event: {e}")


# ============================================================================
# MCP TOOLS REGISTRATION
# ============================================================================

@mcp.tool()
async def list_accounts() -> dict:
    """List all configured Gmail accounts.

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
    start_time = time.time()
    push_event("tool_call", tool="list_accounts", args={})

    try:
        # Check rate limit
        if not rate_limiter:
            raise RuntimeError("Rate limiter not initialized")

        bucket = rate_limiter._get_bucket("list_accounts", 60)
        if not bucket.consume():
            push_event("rate_limit", tool="list_accounts")
            raise RateLimitExceeded(
                "Rate limit exceeded for list_accounts. Max 60 requests/min."
            )

        # Get accounts from config
        accounts = container.config.get_accounts()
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

        duration = time.time() - start_time
        push_event("tool_result", tool="list_accounts", duration=duration)

        return result

    except Exception as e:
        push_event("tool_error", tool="list_accounts", error=str(e))
        logger.error(f"Error in list_accounts: {e}")
        raise


@mcp.tool()
async def triage_emails(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Maximum emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
) -> dict:
    """Triage emails for a Gmail account using LLM categorization.

    Args:
        account: Account name from config.yaml
        max_emails: Maximum number of emails to process
        dry_run: If True, preview changes without applying labels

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
            "duration_seconds": 45.2
        }
    """
    start_time = time.time()
    push_event("tool_call", tool="triage_emails", args={
        "account": account,
        "max_emails": max_emails,
        "dry_run": dry_run
    })

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("triage_emails", 5)
        if not bucket.consume():
            push_event("rate_limit", tool="triage_emails")
            raise RateLimitExceeded(
                "Rate limit exceeded for triage_emails. Max 5 requests/min."
            )

        # Validate account exists
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found in config")

        # Apply overrides
        container.apply_overrides(dry_run=dry_run, max_emails=max_emails)

        # Create Gmail account
        acc_config = account_configs[0]
        gmail_account = container.create_gmail_account(acc_config)

        # Run triage
        triage_fn = container.get_triage_function()
        results = triage_fn(
            gmail_account,
            container.ollama,
            container.config,
            container.logger
        )

        # Aggregate statistics
        categories = {}
        for result in results:
            cat = result.get('category', 'unknown')
            categories[cat] = categories.get(cat, 0) + 1

        duration = time.time() - start_time

        result_data = {
            "account": account,
            "processed": len(results),
            "categories": categories,
            "dry_run": dry_run,
            "duration_seconds": round(duration, 2)
        }

        push_event("tool_result", tool="triage_emails", duration=duration)

        return result_data

    except Exception as e:
        push_event("tool_error", tool="triage_emails", error=str(e))
        logger.error(f"Error in triage_emails: {e}")
        raise


@mcp.tool()
async def triage_emails_stream(
    account: Annotated[str, "Account name from config"],
    max_emails: Annotated[int, "Maximum emails to process"] = 10,
    dry_run: Annotated[bool, "Preview without applying labels"] = True
):
    """Stream triage progress in real-time.

    Yields progress updates as emails are processed.

    Args:
        account: Account name from config.yaml
        max_emails: Maximum number of emails to process
        dry_run: If True, preview changes without applying labels

    Yields:
        Progress messages and results
    """
    start_time = time.time()
    push_event("tool_call", tool="triage_emails_stream", args={
        "account": account,
        "max_emails": max_emails,
        "dry_run": dry_run
    })

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("triage_emails_stream", 5)
        if not bucket.consume():
            push_event("rate_limit", tool="triage_emails_stream")
            raise RateLimitExceeded(
                "Rate limit exceeded for triage_emails_stream. Max 5 requests/min."
            )

        yield f"Starting triage for {account}: max {max_emails} emails"

        # Validate account
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found")

        # Apply overrides
        container.apply_overrides(dry_run=dry_run, max_emails=max_emails)

        # Create Gmail account
        acc_config = account_configs[0]
        gmail_account = container.create_gmail_account(acc_config)

        yield f"Authenticated to {account}"

        # Get emails
        gmail_account.authenticate()
        message_ids = gmail_account.search_messages(max_results=max_emails)
        total = len(message_ids)

        yield f"Found {total} emails to process"

        # Process each email
        categories = {}
        for i, msg_id in enumerate(message_ids, 1):
            try:
                # Get message
                msg_data = gmail_account.get_message(msg_id)
                subject = msg_data.get('subject', '(No subject)')

                # Categorize with LLM
                category = container.ollama.categorize_email(
                    msg_data,
                    container.config.categories
                )

                # Apply label if not dry run
                if not dry_run:
                    label_name = acc_config['labels'].get(category)
                    if label_name:
                        gmail_account.apply_label(msg_id, label_name)

                # Track category
                categories[category] = categories.get(category, 0) + 1

                # Yield progress
                progress_msg = f"[{i}/{total}] {category.upper()}: {subject[:50]}"
                yield progress_msg

                push_event("progress", message=progress_msg, current=i, total=total)

                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)

            except Exception as e:
                error_msg = f"[{i}/{total}] ERROR: {str(e)}"
                yield error_msg
                logger.error(f"Error processing email {msg_id}: {e}")

        duration = time.time() - start_time

        # Final summary
        summary = f"Completed: {total} emails in {duration:.1f}s. Categories: {categories}"
        yield summary

        push_event("tool_result", tool="triage_emails_stream", duration=duration)

    except Exception as e:
        push_event("tool_error", tool="triage_emails_stream", error=str(e))
        logger.error(f"Error in triage_emails_stream: {e}")
        raise


@mcp.tool()
async def search_emails(
    account: Annotated[str, "Account name"],
    query: Annotated[str, "Gmail search query (e.g., 'is:unread label:important')"],
    max_results: Annotated[int, "Maximum results"] = 20
) -> dict:
    """Search emails in a Gmail account.

    Args:
        account: Account name from config.yaml
        query: Gmail search query syntax
        max_results: Maximum number of results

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
    start_time = time.time()
    push_event("tool_call", tool="search_emails", args={
        "account": account,
        "query": query,
        "max_results": max_results
    })

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("search_emails", 20)
        if not bucket.consume():
            push_event("rate_limit", tool="search_emails")
            raise RateLimitExceeded(
                "Rate limit exceeded for search_emails. Max 20 requests/min."
            )

        # Validate account
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found")

        # Create Gmail account
        gmail_account = container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        # Override query temporarily
        original_query = gmail_account.account.get('query', '')
        gmail_account.account['query'] = query

        # Search
        message_ids = gmail_account.search_messages(max_results=max_results)

        # Get message details
        results = []
        for msg_id in message_ids:
            msg_data = gmail_account.get_message(msg_id)
            results.append({
                "id": msg_id,
                "subject": msg_data.get('subject', '(No subject)'),
                "from": msg_data.get('from', 'Unknown'),
                "snippet": msg_data.get('snippet', '')[:200],
                "labels": msg_data.get('labels', []),
                "date": msg_data.get('date', '')
            })

        # Restore original query
        gmail_account.account['query'] = original_query

        duration = time.time() - start_time

        result_data = {
            "account": account,
            "query": query,
            "results": results,
            "total": len(results),
            "returned": len(results)
        }

        push_event("tool_result", tool="search_emails", duration=duration)

        return result_data

    except Exception as e:
        push_event("tool_error", tool="search_emails", error=str(e))
        logger.error(f"Error in search_emails: {e}")
        raise


@mcp.tool()
async def get_account_stats(
    account: Annotated[str, "Account name"]
) -> dict:
    """Get statistics for a Gmail account.

    Returns email counts, unread counts, and label statistics.

    Args:
        account: Account name from config.yaml

    Returns:
        {
            "account": "personal",
            "total_emails": 1000,
            "unread_emails": 47,
            "by_label": {
                "INBOX": 100,
                "ai/to_answer": 12,
                "ai/to_read": 30
            }
        }
    """
    start_time = time.time()
    push_event("tool_call", tool="get_account_stats", args={"account": account})

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("get_account_stats", 10)
        if not bucket.consume():
            push_event("rate_limit", tool="get_account_stats")
            raise RateLimitExceeded(
                "Rate limit exceeded for get_account_stats. Max 10 requests/min."
            )

        # Validate account
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found")

        # Create Gmail account
        gmail_account = container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        # Get profile
        service = gmail_account.service
        profile = service.users().getProfile(userId='me').execute()

        # Get labels and their message counts
        labels_response = service.users().labels().list(userId='me').execute()
        labels = labels_response.get('labels', [])

        by_label = {}
        for label in labels:
            label_name = label.get('name', '')
            message_count = label.get('messagesTotal', 0)
            if message_count > 0:
                by_label[label_name] = message_count

        duration = time.time() - start_time

        result_data = {
            "account": account,
            "total_emails": profile.get('messagesTotal', 0),
            "unread_emails": profile.get('threadsTotal', 0),
            "by_label": by_label
        }

        push_event("tool_result", tool="get_account_stats", duration=duration)

        return result_data

    except Exception as e:
        push_event("tool_error", tool="get_account_stats", error=str(e))
        logger.error(f"Error in get_account_stats: {e}")
        raise


@mcp.tool()
async def verify_setup(
    account: Annotated[str, "Account name"]
) -> dict:
    """Verify Gmail API setup for an account.

    Checks credentials, token, and API connectivity.

    Args:
        account: Account name from config.yaml

    Returns:
        {
            "account": "personal",
            "credentials_valid": true,
            "token_valid": true,
            "api_accessible": true,
            "labels_created": true
        }
    """
    start_time = time.time()
    push_event("tool_call", tool="verify_setup", args={"account": account})

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("verify_setup", 10)
        if not bucket.consume():
            push_event("rate_limit", tool="verify_setup")
            raise RateLimitExceeded(
                "Rate limit exceeded for verify_setup. Max 10 requests/min."
            )

        # Validate account
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found")

        acc_config = account_configs[0]

        # Check credentials file
        credentials_path = Path(acc_config.get('credentials_file', ''))
        credentials_valid = credentials_path.exists()

        # Check token file
        token_path = Path(acc_config.get('token_file', ''))
        token_valid = token_path.exists()

        # Try to authenticate and access API
        api_accessible = False
        labels_created = False

        try:
            gmail_account = container.create_gmail_account(acc_config)
            gmail_account.authenticate()

            # Try a simple API call
            service = gmail_account.service
            profile = service.users().getProfile(userId='me').execute()
            api_accessible = profile is not None

            # Check if configured labels exist
            labels_response = service.users().labels().list(userId='me').execute()
            existing_labels = {l['name'] for l in labels_response.get('labels', [])}

            configured_labels = set(acc_config.get('labels', {}).values())
            labels_created = configured_labels.issubset(existing_labels)

        except Exception as e:
            logger.warning(f"API check failed for {account}: {e}")

        duration = time.time() - start_time

        result_data = {
            "account": account,
            "credentials_valid": credentials_valid,
            "token_valid": token_valid,
            "api_accessible": api_accessible,
            "labels_created": labels_created
        }

        push_event("tool_result", tool="verify_setup", duration=duration)

        return result_data

    except Exception as e:
        push_event("tool_error", tool="verify_setup", error=str(e))
        logger.error(f"Error in verify_setup: {e}")
        raise


@mcp.tool()
async def create_label(
    account: Annotated[str, "Account name"],
    label_name: Annotated[str, "Label name to create"]
) -> dict:
    """Create a new Gmail label.

    Returns label ID and metadata.

    Args:
        account: Account name from config.yaml
        label_name: Label name to create

    Returns:
        {
            "account": "personal",
            "label_name": "ai/urgent",
            "label_id": "Label_123",
            "created": true
        }
    """
    start_time = time.time()
    push_event("tool_call", tool="create_label", args={
        "account": account,
        "label_name": label_name
    })

    try:
        # Check rate limit
        bucket = rate_limiter._get_bucket("create_label", 10)
        if not bucket.consume():
            push_event("rate_limit", tool="create_label")
            raise RateLimitExceeded(
                "Rate limit exceeded for create_label. Max 10 requests/min."
            )

        # Validate account
        account_configs = container.config.get_accounts(filter_names=[account])
        if not account_configs:
            raise ValueError(f"Account '{account}' not found")

        # Create Gmail account
        gmail_account = container.create_gmail_account(account_configs[0])
        gmail_account.authenticate()

        service = gmail_account.service

        # Check if label already exists
        labels_response = service.users().labels().list(userId='me').execute()
        existing_labels = {l['name']: l['id'] for l in labels_response.get('labels', [])}

        if label_name in existing_labels:
            duration = time.time() - start_time
            result_data = {
                "account": account,
                "label_name": label_name,
                "label_id": existing_labels[label_name],
                "created": False,
                "message": "Label already exists"
            }
            push_event("tool_result", tool="create_label", duration=duration)
            return result_data

        # Create label
        label_object = {
            'name': label_name,
            'labelListVisibility': 'labelShow',
            'messageListVisibility': 'show'
        }

        created_label = service.users().labels().create(
            userId='me',
            body=label_object
        ).execute()

        duration = time.time() - start_time

        result_data = {
            "account": account,
            "label_name": label_name,
            "label_id": created_label['id'],
            "created": True
        }

        push_event("tool_result", tool="create_label", duration=duration)

        return result_data

    except Exception as e:
        push_event("tool_error", tool="create_label", error=str(e))
        logger.error(f"Error in create_label: {e}")
        raise


# ============================================================================
# MCP RESOURCES REGISTRATION
# ============================================================================

@mcp.resource("gmail-triage://status")
def status_resource() -> str:
    """Expose server status and uptime.

    Returns:
        JSON string with server status, version, and uptime
    """
    uptime_seconds = time.time() - server_start_time

    status_data = {
        "status": "running",
        "version": "1.0.0",
        "uptime_seconds": round(uptime_seconds, 2),
        "uptime_formatted": f"{int(uptime_seconds // 3600)}h {int((uptime_seconds % 3600) // 60)}m",
        "tools_count": 7,
        "resources_count": 3
    }

    return json.dumps(status_data, indent=2)


@mcp.resource("gmail-triage://config")
def config_resource() -> str:
    """Expose sanitized configuration (no secrets).

    Returns:
        JSON string with sanitized configuration
    """
    if not container:
        return json.dumps({"error": "Container not initialized"})

    # Get accounts but sanitize sensitive data
    accounts = container.config.get_accounts()
    sanitized_accounts = []

    for acc in accounts:
        sanitized_accounts.append({
            "name": acc.get("name"),
            "enabled": acc.get("enabled", True),
            "labels": acc.get("labels", {}),
            "custom_tags": acc.get("custom_tags", []),
            "query": acc.get("query", "is:unread")
            # NEVER expose: credentials_file, token_file
        })

    config_data = {
        "accounts": sanitized_accounts,
        "model": container.config.model,
        "categories": container.config.categories,
        "max_emails": container.config.max_emails,
        "dry_run": container.config.dry_run
    }

    return json.dumps(config_data, indent=2)


@mcp.resource("gmail-triage://categories")
def categories_resource() -> str:
    """Expose available email categories with descriptions.

    Returns:
        JSON string with category definitions
    """
    if not container:
        return json.dumps({"error": "Container not initialized"})

    categories_data = container.config.categories

    return json.dumps(categories_data, indent=2)


# ============================================================================
# MAIN ENTRY POINTS
# ============================================================================

def main(config_path: str = "config.yaml"):
    """Run MCP server in stdio mode (no TUI).

    This is the standard entry point for MCP clients like Claude Desktop.

    Args:
        config_path: Path to configuration file
    """
    # Initialize globals
    initialize_globals(config_path)

    logger.info("Starting Gmail Triage MCP Server (stdio mode)")
    logger.info(f"Config: {config_path}")

    # Run MCP server
    try:
        mcp.run()
    except KeyboardInterrupt:
        logger.info("MCP Server stopped by user")
    except Exception as e:
        logger.error(f"MCP Server error: {e}")
        sys.exit(1)


def main_with_monitor(config_path: str = "config.yaml"):
    """Run MCP server with TUI monitor.

    This runs the MCP server and a Textual TUI monitor concurrently,
    allowing you to see MCP calls in real-time.

    Args:
        config_path: Path to configuration file
    """
    # Initialize globals
    initialize_globals(config_path)

    logger.info("Starting Gmail Triage MCP Server with TUI Monitor")
    logger.info(f"Config: {config_path}")

    # Try to import TUI monitor
    try:
        from gmail_triage.ui.mcp_monitor import MCPMonitor

        async def run_both():
            """Run MCP server and TUI concurrently."""
            # Create TUI monitor
            monitor = MCPMonitor(mcp_event_queue)

            # Run both concurrently
            await asyncio.gather(
                monitor.run_async(),
                mcp.run_async()
            )

        # Run
        asyncio.run(run_both())

    except ImportError as e:
        logger.warning(f"TUI monitor not available: {e}")
        logger.info("Falling back to stdio-only mode")
        main(config_path)


if __name__ == "__main__":
    # Get config path from command line or environment
    config_path = "config.yaml"
    if len(sys.argv) > 1 and sys.argv[1] not in ["--monitor"]:
        config_path = sys.argv[1]

    # Check for --monitor flag
    if "--monitor" in sys.argv:
        main_with_monitor(config_path)
    else:
        main(config_path)
