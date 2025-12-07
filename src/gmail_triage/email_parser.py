"""Email parsing utilities"""

import base64
from typing import Tuple


def extract_plaintext(payload: dict) -> str:
    """Extract plain text from email payload"""

    def _walk(parts):
        for part in parts:
            mime = part.get('mimeType', '')
            if mime == 'text/plain' and part.get('body', {}).get('data'):
                data = part['body']['data']
                return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            if 'parts' in part:
                txt = _walk(part['parts'])
                if txt:
                    return txt
        return ''

    mime = payload.get('mimeType', '')
    if mime == 'text/plain':
        b64 = payload.get('body', {}).get('data', '')
        if b64:
            return base64.urlsafe_b64decode(b64).decode('utf-8', errors='ignore')

    if 'parts' in payload:
        return _walk(payload['parts'])

    return ''


def parse_message(msg: dict) -> Tuple[str, str, str, str]:
    """Parse message and return (subject, sender, body, thread_id)"""
    headers = {h['name'].lower(): h['value'] for h in msg['payload'].get('headers', [])}
    subject = headers.get('subject', '(no subject)')
    sender = headers.get('from', '(unknown)')
    body = extract_plaintext(msg['payload']) or msg.get('snippet', '')
    thread_id = msg.get('threadId', '')

    return subject, sender, body, thread_id
