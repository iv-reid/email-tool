"""Streaming utilities for MCP tools."""

import asyncio
from typing import AsyncGenerator, Dict, Any, Callable, List
from datetime import datetime
from dataclasses import dataclass


@dataclass
class ProgressEvent:
    """Event for streaming progress updates."""
    timestamp: datetime
    account: str
    progress: int
    total: int
    message: str
    data: Dict[str, Any] = None


class ProgressStreamer:
    """Stream progress updates for long operations."""
    
    def __init__(self):
        """Initialize progress streamer with event queue."""
        self.event_queue: asyncio.Queue = asyncio.Queue()
    
    async def stream_triage(
        self,
        account_name: str,
        emails: List[str],
        triage_fn: Callable
    ) -> AsyncGenerator[str, None]:
        """Stream triage progress updates.
        
        Args:
            account_name: Name of the Gmail account
            emails: List of email IDs to process
            triage_fn: Function to triage a single email
            
        Yields:
            Progress messages as strings
        """
        total = len(emails)
        
        yield f"Starting triage for {account_name}: {total} emails"
        
        for i, email_id in enumerate(emails, 1):
            try:
                # Process email
                result = await triage_fn(email_id)
                
                # Stream progress
                subject = result.get('subject', 'No subject')
                category = result.get('category', 'unknown')
                progress_msg = f"[{i}/{total}] {category.upper()}: {subject[:50]}"
                yield progress_msg
                
                # Push to event queue for TUI
                await self.event_queue.put(
                    ProgressEvent(
                        timestamp=datetime.now(),
                        account=account_name,
                        progress=i,
                        total=total,
                        message=progress_msg,
                        data=result
                    )
                )
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
                
            except Exception as e:
                error_msg = f"[{i}/{total}] ERROR: {str(e)}"
                yield error_msg
                
                await self.event_queue.put(
                    ProgressEvent(
                        timestamp=datetime.now(),
                        account=account_name,
                        progress=i,
                        total=total,
                        message=error_msg,
                        data={"error": str(e)}
                    )
                )
        
        yield f"Completed triage for {account_name}: {total} emails processed"


def format_progress(current: int, total: int, width: int = 40) -> str:
    """Format progress bar.
    
    Args:
        current: Current progress
        total: Total items
        width: Width of progress bar in characters
        
    Returns:
        Formatted progress bar string
    """
    if total == 0:
        return "░░" * width + " 0/0 (0%)"
    
    percent = current / total
    filled = int(width * percent)
    bar = "█" * filled + "░" * (width - filled)
    return f"{bar} {current}/{total} ({percent*100:.1f}%)"
