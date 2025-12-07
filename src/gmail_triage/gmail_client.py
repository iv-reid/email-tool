"""Gmail API client for email access and management"""

import logging
from pathlib import Path
from typing import Dict, List

from tenacity import retry, stop_after_attempt, wait_exponential
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .config import Config


class GmailAccount:
    """Manages Gmail API access for a single account"""

    def __init__(self, config: Config, account_config: Dict, logger: logging.Logger):
        self.config = config
        self.account = account_config
        self.logger = logger
        self.name = account_config['name']
        self.service = None
        self.label_ids = {}

    def authenticate(self):
        """Authenticate and build Gmail service"""
        self.logger.info(f"[{self.name}] Starting authentication...")
        creds = None
        token_path = Path(self.account['token_file'])
        creds_path = Path(self.account['credentials_file'])

        if not creds_path.exists():
            self.logger.error(f"[{self.name}] Credentials file not found: {creds_path}")
            raise FileNotFoundError(
                f"Credentials file not found for account '{self.name}': {creds_path}\n"
                f"Download OAuth credentials from Google Cloud Console.\n"
                f"Recovery options:\n"
                f"1. Run: ivai-gmail setup {self.name} <email> --credentials <path>\n"
                f"2. Run: ivai-gmail verify (interactive recovery)\n"
                f"3. Download new credentials from Google Cloud Console"
            )

        self.logger.debug(f"[{self.name}] Using credentials: {creds_path}")

        if token_path.exists():
            self.logger.debug(f"[{self.name}] Loading existing token: {token_path}")
            creds = Credentials.from_authorized_user_file(
                str(token_path), self.config.gmail_scopes
            )

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                self.logger.info(f"[{self.name}] Refreshing expired token...")
                creds.refresh(Request())
                self.logger.debug(f"[{self.name}] Token refreshed successfully")
            else:
                self.logger.info(f"[{self.name}] Starting OAuth flow (browser will open)...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(creds_path), self.config.gmail_scopes
                )
                creds = flow.run_local_server(port=0)
                self.logger.debug(f"[{self.name}] OAuth flow completed")

            with open(token_path, 'w') as token:
                token.write(creds.to_json())
            self.logger.debug(f"[{self.name}] Token saved: {token_path}")

        self.service = build('gmail', 'v1', credentials=creds)
        self.logger.info(f"[{self.name}] Authenticated successfully")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def ensure_labels(self) -> Dict[str, str]:
        """Ensure all required labels exist, return mapping of key->labelId"""
        if not self.service:
            raise RuntimeError("Not authenticated")

        self.logger.info(f"[{self.name}] Checking Gmail labels...")
        existing = self.service.users().labels().list(userId='me').execute().get('labels', [])
        name_to_id = {lbl['name']: lbl['id'] for lbl in existing}
        self.logger.debug(f"[{self.name}] Found {len(existing)} existing labels")

        created_count = 0

        # Handle default labels (to_hide, to_read, etc.)
        for key, name in self.account['labels'].items():
            if name not in name_to_id:
                if self.config.dry_run:
                    self.label_ids[key] = f"DRY_{name}"
                    self.logger.info(f"[{self.name}] DRY-RUN: Would create label '{name}'")
                else:
                    self.logger.info(f"[{self.name}] Creating label '{name}'...")
                    new_lbl = self.service.users().labels().create(
                        userId='me',
                        body={
                            'name': name,
                            'labelListVisibility': 'labelShow',
                            'messageListVisibility': 'show'
                        }
                    ).execute()
                    name_to_id[name] = new_lbl['id']
                    self.label_ids[key] = new_lbl['id']
                    self.logger.debug(f"[{self.name}] Label '{name}' created with ID: {new_lbl['id']}")
                    created_count += 1
            else:
                self.label_ids[key] = name_to_id[name]
                self.logger.debug(f"[{self.name}] Label '{name}' exists with ID: {name_to_id[name]}")

        # Handle custom tags
        custom_tags = self.account.get('custom_tags', [])
        for tag_name in custom_tags:
            if tag_name not in name_to_id:
                if self.config.dry_run:
                    self.label_ids[f"custom_{tag_name}"] = f"DRY_{tag_name}"
                    self.logger.info(f"[{self.name}] DRY-RUN: Would create custom tag '{tag_name}'")
                else:
                    self.logger.info(f"[{self.name}] Creating custom tag '{tag_name}'...")
                    new_lbl = self.service.users().labels().create(
                        userId='me',
                        body={
                            'name': tag_name,
                            'labelListVisibility': 'labelShow',
                            'messageListVisibility': 'show'
                        }
                    ).execute()
                    name_to_id[tag_name] = new_lbl['id']
                    self.label_ids[f"custom_{tag_name}"] = new_lbl['id']
                    self.logger.debug(f"[{self.name}] Custom tag '{tag_name}' created with ID: {new_lbl['id']}")
                    created_count += 1
            else:
                self.label_ids[f"custom_{tag_name}"] = name_to_id[tag_name]
                self.logger.debug(f"[{self.name}] Custom tag '{tag_name}' exists with ID: {name_to_id[tag_name]}")

        if created_count > 0:
            self.logger.info(f"[{self.name}] Created {created_count} new label(s)")
        else:
            self.logger.info(f"[{self.name}] All labels already exist")

        return self.label_ids

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def search_messages(self, max_results: int = 50) -> List[str]:
        """Search for messages matching the account query"""
        if not self.service:
            raise RuntimeError("Not authenticated")

        query = self.account['query']

        # In full-scan mode, remove date filters to process ALL emails
        if self.config.full_scan:
            import re
            # Remove newer_than, older_than, after, before date filters
            query = re.sub(r'\b(newer_than|older_than|after|before):\S+\s*', '', query)
            query = query.strip()
            self.logger.info(f"[{self.name}] FULL SCAN MODE: Processing ALL emails")

        self.logger.info(f"[{self.name}] Searching emails with query: {query}")
        self.logger.debug(f"[{self.name}] Max results: {max_results}")

        resp = self.service.users().messages().list(
            userId='me', q=query, maxResults=max_results
        ).execute()

        msg_ids = [m['id'] for m in resp.get('messages', [])]
        self.logger.info(f"[{self.name}] Found {len(msg_ids)} email(s) to process")

        return msg_ids

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_message(self, msg_id: str) -> dict:
        """Fetch full message details"""
        return self.service.users().messages().get(
            userId='me', id=msg_id, format='full'
        ).execute()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def apply_labels(self, msg_id: str, add_ids: List[str] = None, remove_ids: List[str] = None):
        """Apply labels to a message"""
        add_ids = add_ids or []
        remove_ids = remove_ids or []

        if self.config.dry_run:
            label_names = [lid.replace('DRY_', '') for lid in add_ids]
            actions = [f"add labels {label_names}"]
            if remove_ids:
                actions.append(f"remove from {remove_ids}")
            self.logger.debug(f"[{self.name}] DRY-RUN: Would {', '.join(actions)} to message {msg_id[:10]}...")
            return

        self.logger.debug(f"[{self.name}] Applying labels to message {msg_id[:10]}...")
        self.service.users().messages().modify(
            userId='me',
            id=msg_id,
            body={'addLabelIds': add_ids, 'removeLabelIds': remove_ids}
        ).execute()
        self.logger.debug(f"[{self.name}] Labels applied successfully")
