"""
Gmail Triage with Ollama LLM
Multi-account support with configuration management
"""

__version__ = "1.0.0"
__author__ = "Gmail Triage Team"

from .config import Config
from .gmail_client import GmailAccount
from .ollama_client import OllamaClient
from .triage import triage_account

__all__ = [
    "Config",
    "GmailAccount",
    "OllamaClient",
    "triage_account",
]
