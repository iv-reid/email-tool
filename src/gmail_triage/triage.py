"""Main triage logic for processing Gmail emails"""

import logging
import time
from typing import Dict, List

from .config import Config
from .gmail_client import GmailAccount
from .ollama_client import OllamaClient
from .email_parser import parse_message


def triage_account(
    account: GmailAccount,
    ollama: OllamaClient,
    config: Config,
    logger: logging.Logger
) -> List[Dict]:
    """Triage emails for a single account, return actionable results"""

    logger.info(f"\n{'─' * 80}")
    logger.info(f"[{account.name}] Starting triage for account: {account.name}")
    logger.info(f"{'─' * 80}")

    # Authenticate and setup
    account.authenticate()
    account.ensure_labels()

    # Find messages
    msg_ids = account.search_messages(max_results=config.max_emails_per_account)
    if not msg_ids:
        logger.info(f"[{account.name}] No emails to triage")
        return []

    results = []
    stats = {'hide': 0, 'read': 0, 'answer': 0, 'error': 0}

    logger.info(f"[{account.name}] Processing {len(msg_ids)} email(s)...")

    for i, msg_id in enumerate(msg_ids, 1):
        try:
            # Fetch and parse
            logger.debug(f"[{account.name}] [{i}/{len(msg_ids)}] Fetching message {msg_id[:10]}...")
            msg = account.get_message(msg_id)
            subject, sender, body, thread_id = parse_message(msg)

            logger.info(f"[{account.name}] [{i}/{len(msg_ids)}] Processing: '{subject[:60]}' from {sender[:30]}")

            # Categorize with LLM
            email_text = f"From: {sender}\nSubject: {subject}\n\n{body[:8000]}"
            result = ollama.categorize(email_text, subject)

            category = result.get('category', 'error')
            importance = result.get('importance', 0)
            stats[category] = stats.get(category, 0) + 1

            # Map category to label
            label_map = {
                'hide': account.label_ids['to_hide'],
                'read': account.label_ids['to_read'],
                'answer': account.label_ids['to_answer'],
                'error': account.label_ids['error'],
            }

            add_labels = [
                label_map.get(category, account.label_ids['error']),
                account.label_ids['processed']
            ]

            # Add custom tags for this account (if any)
            custom_tag_names = account.account.get('custom_tags', [])
            if custom_tag_names:
                for tag_name in custom_tag_names:
                    tag_key = f"custom_{tag_name}"
                    if tag_key in account.label_ids:
                        add_labels.append(account.label_ids[tag_key])
                        logger.debug(f"[{account.name}] Adding custom tag: {tag_name}")
                    else:
                        logger.warning(f"[{account.name}] Custom tag '{tag_name}' not found in label_ids")

            # Check if this category should be archived (removed from INBOX)
            remove_labels = []
            should_archive = config.archive_categories.get(category, False)
            if should_archive:
                remove_labels.append('INBOX')

            # Log categorization
            emoji_map = {'hide': '[HIDE]', 'read': '[READ]', 'answer': '[ANSWER]', 'error': '[ERROR]'}
            emoji = emoji_map.get(category, '[?]')
            archive_indicator = ' + ARCHIVE' if should_archive else ''
            logger.info(f"[{account.name}] [{i}/{len(msg_ids)}] {emoji} Category: {category.upper()} | Importance: {importance}{archive_indicator}")

            if result.get('reason'):
                logger.debug(f"[{account.name}] [{i}/{len(msg_ids)}] Reason: {result['reason']}")

            # Apply labels and archive if needed
            account.apply_labels(msg_id, add_ids=add_labels, remove_ids=remove_labels)

            # Collect actionable items
            if category in ('read', 'answer'):
                results.append({
                    'account': account.name,
                    'importance': int(importance),
                    'category': category,
                    'from': sender,
                    'subject': subject[:100],
                    'summary': result.get('summary', ''),
                    'actions': '; '.join(result.get('action_items', [])[:3]),
                    'thread': thread_id
                })
                logger.debug(f"[{account.name}] [{i}/{len(msg_ids)}] Added to actionable list")

            # Rate limiting
            if config.rate_limit_delay > 0:
                time.sleep(config.rate_limit_delay)

        except Exception as e:
            logger.error(f"[{account.name}] [{i}/{len(msg_ids)}] Error processing message {msg_id[:10]}: {e}")
            stats['error'] = stats.get('error', 0) + 1
            continue

    # Summary
    logger.info(f"\n[{account.name}] Triage Summary:")
    logger.info(f"[{account.name}]   Hidden: {stats['hide']}")
    logger.info(f"[{account.name}]   To Read: {stats['read']}")
    logger.info(f"[{account.name}]   To Answer: {stats['answer']}")
    logger.info(f"[{account.name}]   Errors: {stats['error']}")
    logger.info(f"[{account.name}] Completed: {len(results)} actionable email(s)")

    return results
