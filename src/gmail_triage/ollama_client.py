"""Ollama LLM client for email categorization"""

import json
import logging
from typing import Dict

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import Config


SYSTEM_PROMPT = """You are an email triage assistant.
Return STRICT JSON matching this schema, with no other text:

{
  "category": "hide|read|answer|error",
  "reason": "short reason",
  "summary": "1-2 sentence summary",
  "action_items": ["bullet", "points"],
  "importance": 0
}

Rules:
- "hide" for promos/noise/automated receipts without action.
- "read" for FYIs that are informational but useful.
- "answer" for anything requesting a reply, decision, or scheduling.
- "error" if content is corrupted or cannot be categorized.
- "importance": 0 (low) to 3 (urgent/critical).
"""


class OllamaClient:
    """Client for Ollama LLM API"""

    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def categorize(self, email_text: str, email_subject: str = "") -> Dict:
        """Categorize email using Ollama"""
        prompt = f"{SYSTEM_PROMPT}\n\nEMAIL:\n{email_text}\n\nJSON:"

        payload = {
            'model': self.config.ollama_model,
            'prompt': prompt,
            'options': {
                'temperature': self.config.ollama_temperature,
                'num_predict': 1000,  # Allow up to 1000 tokens for response
                'stop': []  # Don't stop early
            },
            'stream': False,
        }

        try:
            self.logger.debug(f"Sending to Ollama: {email_subject[:50]}...")
            r = requests.post(
                self.config.ollama_url,
                json=payload,
                timeout=self.config.ollama_timeout
            )
            r.raise_for_status()
            raw = r.json().get('response', '').strip()

            # Extract JSON from response (handle markdown code blocks)
            # Remove markdown code fences if present
            if raw.startswith('```'):
                # Find the end of the opening fence (could be ```json or just ```)
                first_newline = raw.find('\n')
                if first_newline != -1:
                    raw = raw[first_newline + 1:]
                # Remove closing fence
                if raw.endswith('```'):
                    raw = raw[:-3].strip()

            start = raw.find('{')
            end = raw.rfind('}')
            if start == -1 or end == -1:
                self.logger.warning(f"No JSON found in Ollama response for: {email_subject[:50]}")
                self.logger.debug(f"Raw response: {raw[:200]}")
                return {
                    'category': 'error',
                    'reason': 'no-json',
                    'summary': '',
                    'action_items': [],
                    'importance': 0
                }

            result = json.loads(raw[start:end + 1])
            category = result.get('category', 'error')
            self.logger.debug(f"Ollama categorized as: {category}")
            return result

        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error: {e}")
            self.logger.debug(f"Raw response: {raw[:200]}")
            return {
                'category': 'error',
                'reason': 'bad-json',
                'summary': '',
                'action_items': [],
                'importance': 0
            }
        except requests.RequestException as e:
            self.logger.error(f"Ollama request failed: {e}")
            raise
