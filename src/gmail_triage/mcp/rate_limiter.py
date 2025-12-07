"""Rate limiting for MCP tools using token bucket algorithm."""

import time
import asyncio
from typing import Dict, Optional
from functools import wraps
from dataclasses import dataclass, field


class RateLimitExceeded(Exception):
    """Raised when rate limit is exceeded."""
    pass


@dataclass
class TokenBucket:
    """Token bucket algorithm for rate limiting."""
    
    capacity: int
    refill_rate: float  # tokens per second
    tokens: float = field(init=False)
    last_refill: float = field(init=False)
    
    def __post_init__(self):
        """Initialize bucket with full tokens."""
        self.tokens = float(self.capacity)
        self.last_refill = time.time()
    
    def consume(self) -> bool:
        """Consume a token. Returns True if successful."""
        self._refill()
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
    
    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        tokens_to_add = elapsed * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now


class RateLimiter:
    """Rate limiter for MCP tools."""
    
    # Default rate limits (requests per minute)
    DEFAULT_LIMITS = {
        "triage_emails": 5,       # 5 requests/min
        "triage_emails_stream": 5,
        "search_emails": 20,      # 20 requests/min
        "list_accounts": 60,      # 60 requests/min
        "get_account_stats": 10,  # 10 requests/min
        "verify_setup": 10,       # 10 requests/min
        "create_label": 10,       # 10 requests/min
    }
    
    def __init__(self):
        """Initialize rate limiter with buckets for each tool."""
        self.buckets: Dict[str, TokenBucket] = {}
        
        # Pre-create buckets for known tools
        for tool_name, requests_per_minute in self.DEFAULT_LIMITS.items():
            self._get_bucket(tool_name, requests_per_minute)
    
    def _get_bucket(self, key: str, requests_per_minute: int) -> TokenBucket:
        """Get or create a token bucket for a tool."""
        if key not in self.buckets:
            # Convert requests/min to refill rate (tokens per second)
            refill_rate = requests_per_minute / 60.0
            self.buckets[key] = TokenBucket(
                capacity=requests_per_minute,
                refill_rate=refill_rate
            )
        return self.buckets[key]
    
    def rate_limit(
        self,
        key: str,
        requests_per_minute: Optional[int] = None
    ):
        """Decorator for rate limiting MCP tools.
        
        Args:
            key: Unique identifier for the tool (used to track rate limits)
            requests_per_minute: Maximum requests per minute (uses default if None)
            
        Returns:
            Decorator function
        """
        # Use default limit if not specified
        if requests_per_minute is None:
            requests_per_minute = self.DEFAULT_LIMITS.get(key, 10)
        
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                bucket = self._get_bucket(key, requests_per_minute)
                if not bucket.consume():
                    raise RateLimitExceeded(
                        f"Rate limit exceeded for {key}. "
                        f"Max {requests_per_minute} requests/min. "
                        f"Please wait and try again."
                    )
                return await func(*args, **kwargs)
            return wrapper
        return decorator
    
    def reset(self, key: Optional[str] = None):
        """Reset rate limit for a specific key or all keys.
        
        Args:
            key: Tool name to reset (None resets all)
        """
        if key:
            if key in self.buckets:
                self.buckets[key].__post_init__()
        else:
            for bucket in self.buckets.values():
                bucket.__post_init__()
