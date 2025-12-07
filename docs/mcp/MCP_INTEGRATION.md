# Gmail Triage MCP Integration Documentation

**Version:** 1.0.0
**Last Updated:** 2025-10-26
**Status:** Production Ready

## Table of Contents

1. [Overview](#overview)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Available Tools](#available-tools)
5. [Available Resources](#available-resources)
6. [Example Workflows](#example-workflows)
7. [Streaming Progress](#streaming-progress)
8. [Rate Limiting](#rate-limiting)
9. [TUI Monitor](#tui-monitor)
10. [Troubleshooting](#troubleshooting)
11. [Security Considerations](#security-considerations)
12. [API Reference](#api-reference)

---

## Overview

### What is MCP Integration?

The Model Context Protocol (MCP) integration allows AI agents like Claude Desktop to interact with your Gmail account programmatically. This enables conversational email management where you can ask an AI assistant to:

- Check your email statistics
- Triage incoming emails automatically
- Search for specific emails
- Monitor email activity
- Create Gmail labels
- Verify your setup

### Why Use MCP Integration?

**For Users:**
- Natural language email management ("Triage my work emails")
- Automated email organization
- Quick email searches without opening Gmail
- Real-time email statistics

**For Developers:**
- Programmatic Gmail access through AI agents
- Standardized MCP protocol
- Built-in rate limiting and safety features
- Extensible tool architecture

### Architecture

```
┌─────────────────┐
│  Claude Desktop │ (or other MCP client)
│   AI Assistant  │
└────────┬────────┘
         │ MCP Protocol (stdio)
         │
┌────────▼────────┐
│ Gmail Triage    │
│   MCP Server    │
├─────────────────┤
│ • 7 Tools       │
│ • 3 Resources   │
│ • Rate Limiter  │
│ • Streaming     │
└────────┬────────┘
         │
┌────────▼────────┐
│   Gmail API     │
│ (your account)  │
└─────────────────┘
```

---

## Installation

### Prerequisites

1. **Python 3.8+** installed
2. **Gmail Triage** configured with valid credentials
3. **Claude Desktop** (or other MCP-compatible client)

### Step 1: Install Gmail Triage

```bash
# Clone or navigate to the Gmail Triage directory
cd c:\code\email

# Install in editable mode with all dependencies
pip install -e .
```

This will install:
- Gmail Triage core package
- MCP and FastMCP libraries
- Textual (for TUI monitoring)
- All Gmail API dependencies

### Step 2: Verify Installation

```bash
# Check that the MCP server is installed
ivai-gmail-mcp --help

# Verify the monitor is available
ivai-gmail-mcp-monitor --help

# Check all dependencies
pip list | grep -E "(mcp|fastmcp|textual|google)"
```

Expected output should show:
- `mcp >= 1.0.0`
- `fastmcp >= 0.2.0`
- `textual >= 0.47.0`
- `google-api-python-client`

### Step 3: Test the Server

```bash
# Test server startup (Ctrl+C to stop)
ivai-gmail-mcp

# Test with monitor (see TUI interface)
ivai-gmail-mcp-monitor
```

If successful, you're ready to configure your MCP client!

---

## Configuration

### Claude Desktop (Windows)

1. **Locate your Claude Desktop config file:**
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **Add the Gmail Triage MCP server:**

   ```json
   {
     "mcpServers": {
       "ivai-gmail": {
         "command": "C:\\Users\\YourUsername\\AppData\\Local\\Programs\\Python\\Python311\\Scripts\\ivai-gmail-mcp.exe",
         "args": [],
         "env": {
           "CONFIG_PATH": "C:\\code\\email\\config.yaml"
         }
       }
     }
   }
   ```

   **Important:** Replace:
   - `YourUsername` with your Windows username
   - Python path if you installed Python elsewhere
   - `CONFIG_PATH` with the full path to your `config.yaml`

3. **Find the correct command path:**

   ```powershell
   # In PowerShell
   where.exe ivai-gmail-mcp
   ```

4. **Restart Claude Desktop**

5. **Test the integration:**

   Open Claude Desktop and ask:
   ```
   What MCP servers are available?
   List my Gmail accounts
   ```

### Claude Desktop (macOS/Linux)

1. **Locate your config file:**
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Linux: `~/.config/Claude/claude_desktop_config.json`

2. **Add the server:**

   ```json
   {
     "mcpServers": {
       "ivai-gmail": {
         "command": "/usr/local/bin/ivai-gmail-mcp",
         "args": [],
         "env": {
           "CONFIG_PATH": "/path/to/your/config.yaml"
         }
       }
     }
   }
   ```

3. **Find the command path:**

   ```bash
   which ivai-gmail-mcp
   ```

4. **Restart Claude Desktop**

### Generic MCP Clients

For other MCP clients, use this template:

```json
{
  "mcpServers": {
    "ivai-gmail": {
      "command": "ivai-gmail-mcp",
      "args": [],
      "env": {
        "CONFIG_PATH": "config.yaml",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

**Environment Variables:**
- `CONFIG_PATH` - Path to config.yaml (default: `config.yaml`)
- `LOG_LEVEL` - Logging level: DEBUG, INFO, WARNING, ERROR (default: `INFO`)

---

## Available Tools

The MCP server provides 7 tools for Gmail operations:

### 1. list_accounts

**Purpose:** List all configured Gmail accounts with their settings.

**Parameters:** None

**Returns:**
```json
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
```

**Rate Limit:** 60 requests/minute

**Example Usage:**
```
User: List my Gmail accounts
Claude: → list_accounts()
Claude: You have 1 Gmail account configured:
- personal (enabled)
  Labels: ai/to_answer, ai/to_read, ai/to_hide
  Custom tags: 2025, reviewed
```

**Use Cases:**
- Check which accounts are configured
- Verify account settings before triaging
- List available labels and tags

---

### 2. triage_emails

**Purpose:** Triage emails for an account using LLM categorization. Returns summary statistics.

**Parameters:**
- `account` (string, required) - Account name from config.yaml
- `max_emails` (integer, optional) - Maximum emails to process (default: 10)
- `dry_run` (boolean, optional) - Preview without applying labels (default: true)

**Returns:**
```json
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
      "summary": "Needs response about timeline",
      "importance": 8
    }
  ]
}
```

**Rate Limit:** 5 requests/minute

**Example Usage:**
```
User: Triage my personal email (preview only)
Claude: → triage_emails(account="personal", max_emails=20, dry_run=true)
Claude: I've triaged 20 emails from your personal account:
- 5 emails need your response (to_answer)
- 12 are informational (to_read)
- 3 are low priority (to_hide)

Most urgent:
1. "Re: Project update" from colleague@example.com - Needs response about timeline
2. "Meeting confirmation needed" from boss@company.com - Requires your approval
```

**Use Cases:**
- Daily email organization
- Preview triage before applying labels
- Get statistics on inbox composition
- Identify urgent emails requiring attention

---

### 3. triage_emails_stream

**Purpose:** Stream triage progress in real-time. Same as `triage_emails` but yields progress updates as emails are processed.

**Parameters:**
- `account` (string, required) - Account name from config.yaml
- `max_emails` (integer, optional) - Maximum emails to process (default: 10)
- `dry_run` (boolean, optional) - Preview without applying labels (default: true)

**Yields:** Progress messages as strings

**Example Output:**
```
Starting triage for personal: 10 emails
Authenticating account 'personal'...
Searching for emails (max: 10)...
Found 10 emails to process
[1/10] TO_ANSWER: Re: Project deadline extension
[2/10] TO_READ: Weekly team newsletter
[3/10] TO_HIDE: LinkedIn connection request
[4/10] TO_ANSWER: Budget approval needed
[5/10] TO_READ: Conference announcement
...
[10/10] TO_HIDE: Promotional email from vendor
Completed triage for personal: 10 emails processed
```

**Rate Limit:** 5 requests/minute

**Example Usage:**
```
User: Triage my work email and show me progress
Claude: → triage_emails_stream(account="work", max_emails=50, dry_run=false)
Claude: Starting triage...
[Streams progress in real-time]
Claude: Done! Triaged 50 emails from your work account.
```

**Use Cases:**
- Long triage operations (50+ emails)
- Real-time feedback during processing
- Monitoring progress in TUI
- Debugging triage categorization

---

### 4. search_emails

**Purpose:** Search emails using Gmail's advanced search syntax.

**Parameters:**
- `account` (string, required) - Account name from config.yaml
- `query` (string, required) - Gmail search query (e.g., "is:unread label:important")
- `max_results` (integer, optional) - Maximum results to return (default: 20)

**Gmail Query Syntax Examples:**
- `is:unread` - All unread emails
- `from:boss@company.com` - Emails from specific sender
- `subject:"project alpha"` - Emails with specific subject
- `has:attachment` - Emails with attachments
- `newer_than:7d` - Emails from last 7 days
- `label:important is:unread` - Unread important emails

**Returns:**
```json
{
  "account": "personal",
  "query": "is:unread label:important",
  "results": [
    {
      "id": "abc123def456",
      "subject": "Urgent: Server down",
      "from": "alerts@monitoring.com",
      "snippet": "Production server offline since 10:30 AM...",
      "labels": ["INBOX", "UNREAD", "IMPORTANT"],
      "date": "2025-10-26T10:30:00Z"
    }
  ],
  "total": 5,
  "returned": 5
}
```

**Rate Limit:** 20 requests/minute

**Example Usage:**
```
User: Find unread important emails in my work account
Claude: → search_emails(account="work", query="is:unread label:important", max_results=10)
Claude: Found 5 unread important emails:
1. "Urgent: Server down" from alerts@monitoring.com (Oct 26, 10:30 AM)
2. "Budget deadline tomorrow" from finance@company.com (Oct 26, 9:15 AM)
...
```

**Use Cases:**
- Quick email searches without opening Gmail
- Finding specific emails by sender, subject, or date
- Checking for important unread messages
- Locating emails with attachments

---

### 5. get_account_stats

**Purpose:** Get email statistics and metadata for a Gmail account.

**Parameters:**
- `account` (string, required) - Account name from config.yaml

**Returns:**
```json
{
  "account": "personal",
  "total_messages": 15847,
  "total_threads": 12305,
  "labels": {
    "INBOX": {
      "name": "INBOX",
      "messages_total": 342,
      "messages_unread": 47,
      "threads_total": 280,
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
```

**Rate Limit:** 10 requests/minute

**Example Usage:**
```
User: What's the status of my personal email?
Claude: → get_account_stats(account="personal")
Claude: Your personal account has:
- 15,847 total emails across 12,305 threads
- 47 unread emails in your inbox
- 12 emails in ai/to_answer (5 unread)
- 280 total threads in inbox
```

**Use Cases:**
- Monitoring inbox size
- Checking unread email counts
- Tracking label usage
- Email volume analysis

---

### 6. verify_setup

**Purpose:** Verify Gmail API setup and credentials for an account.

**Parameters:**
- `account` (string, required) - Account name from config.yaml

**Returns:**
```json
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
```

**Rate Limit:** 10 requests/minute

**Example Usage:**
```
User: Check if my work account is set up correctly
Claude: → verify_setup(account="work")
Claude: Your work account setup looks good!
✓ Credentials file exists and is valid
✓ Token file exists and is valid
✓ Gmail API is accessible
✓ All required labels exist
Setup is complete!
```

**Use Cases:**
- Troubleshooting authentication issues
- Verifying setup after initial configuration
- Checking label creation
- Pre-flight checks before triaging

---

### 7. create_label

**Purpose:** Create a new Gmail label programmatically.

**Parameters:**
- `account` (string, required) - Account name from config.yaml
- `label_name` (string, required) - Label name to create (supports nested labels with '/')

**Returns:**
```json
{
  "account": "personal",
  "label_name": "ai/urgent",
  "label_id": "Label_789xyz",
  "created": true,
  "already_existed": false,
  "message": "Label 'ai/urgent' created successfully"
}
```

**Rate Limit:** 10 requests/minute

**Example Usage:**
```
User: Create a label called "projects/2025" in my personal account
Claude: → create_label(account="personal", label_name="projects/2025")
Claude: Successfully created label "projects/2025" in your personal account!
Label ID: Label_789xyz
```

**Nested Labels:**
```
ai/urgent       → Creates "urgent" under "ai"
projects/2025   → Creates "2025" under "projects"
work/clients/vip → Creates multi-level nesting
```

**Use Cases:**
- Setting up new email organization schemes
- Creating project-specific labels
- Adding custom categorization labels
- Organizing emails by year or topic

---

## Available Resources

Resources provide read-only access to configuration and status information. AI agents can read these to understand the system state.

### 1. ivai-gmail://status

**Purpose:** Server status and metadata

**URI:** `ivai-gmail://status`

**Returns:**
```json
{
  "status": "ok",
  "version": "1.0.0",
  "uptime_seconds": 3847.23,
  "service": "ivai-gmail-mcp",
  "timestamp": "2025-10-26T14:30:00.000Z",
  "python_version": "3.11.0",
  "environment": {
    "platform": "win32",
    "pid": 12345
  }
}
```

**Use Cases:**
- Health monitoring
- Uptime tracking
- Version verification

---

### 2. ivai-gmail://config

**Purpose:** Sanitized configuration (no secrets!)

**URI:** `ivai-gmail://config`

**Returns:**
```json
{
  "config_file": "config.yaml",
  "accounts": [
    {
      "name": "personal",
      "enabled": true,
      "query": "is:unread -label:ai/processed",
      "labels": ["ai/to_answer", "ai/to_read", "ai/to_hide"],
      "custom_tags": ["2025", "reviewed"],
      "has_credentials": true,
      "has_token": true
    }
  ],
  "ollama": {
    "model": "llama3.2",
    "url": "http://localhost:11434",
    "temperature": 0.1,
    "timeout": 60
  },
  "runtime": {
    "dry_run": false,
    "max_emails_per_account": 50,
    "rate_limit_delay": 0.5,
    "log_level": "INFO"
  },
  "labels": {
    "to_answer": "ai/to_answer",
    "to_read": "ai/to_read",
    "to_hide": "ai/to_hide"
  },
  "note": "Credentials and tokens are never exposed via this resource"
}
```

**Security:** Never exposes:
- Credential file paths
- Token file paths
- API keys or secrets

**Use Cases:**
- Understanding current configuration
- Verifying account settings
- Checking LLM model settings

---

### 3. ivai-gmail://categories

**Purpose:** Email category definitions

**URI:** `ivai-gmail://categories`

**Returns:**
```json
{
  "categories": {
    "to_answer": {
      "name": "to_answer",
      "description": "Emails requiring a response or action from you",
      "label": "ai/to_answer",
      "archive_from_inbox": false,
      "color": "red",
      "priority": 1,
      "examples": [
        "Direct questions requiring your reply",
        "Meeting requests needing confirmation",
        "Action items assigned to you"
      ],
      "recommended_action": "Review and respond promptly"
    },
    "to_read": {
      "name": "to_read",
      "description": "Informational emails worth reading",
      "label": "ai/to_read",
      "archive_from_inbox": false,
      "color": "blue",
      "priority": 2,
      "examples": [
        "Team updates and announcements",
        "Newsletter content of interest"
      ],
      "recommended_action": "Read when you have time"
    },
    "to_hide": {
      "name": "to_hide",
      "description": "Low priority emails - automatically archived",
      "label": "ai/to_hide",
      "archive_from_inbox": true,
      "color": "gray",
      "priority": 3,
      "examples": [
        "Marketing and promotional emails",
        "Social media updates"
      ],
      "recommended_action": "Automatically archived, review if needed"
    }
  },
  "total_categories": 3,
  "default_category": "error"
}
```

**Use Cases:**
- Understanding email categorization
- Explaining triage logic to users
- Customizing category behavior

---

## Example Workflows

### Workflow 1: Morning Email Check

```
User: "Check my email status"

Claude: Let me check your configured accounts first.
→ list_accounts()

Claude: You have 2 accounts: personal and work. Let me get stats for both.
→ get_account_stats(account="personal")
→ get_account_stats(account="work")

Claude: Here's your email summary:

Personal Account:
- 23 unread emails in inbox
- 5 emails need your response (ai/to_answer)
- 12 emails to read (ai/to_read)

Work Account:
- 47 unread emails in inbox
- 8 emails need your response (ai/to_answer)
- 30 emails to read (ai/to_read)

Would you like me to triage any of these?
```

### Workflow 2: Focused Triage

```
User: "Triage my work emails but only show me what needs my response"

Claude: I'll triage your work account and highlight actionable items.
→ triage_emails(account="work", max_emails=50, dry_run=false)

Claude: Done! I've triaged 50 emails from your work account.

Emails requiring your response (8):
1. HIGH PRIORITY: "Q4 Budget approval needed" from cfo@company.com
   - Deadline: Tomorrow at 5pm
   - Action: Review and approve budget spreadsheet

2. "Client meeting reschedule" from client@example.com
   - Needs: Confirm new time slot

3. "Code review request: PR #234" from developer@company.com
   - Needs: Technical review

[... 5 more emails]

I've applied labels to all emails. The 8 urgent ones are marked with ai/to_answer.
```

### Workflow 3: Search and Filter

```
User: "Find all unread emails from my boss from the last week"

Claude: → search_emails(
  account="work",
  query="from:boss@company.com is:unread newer_than:7d",
  max_results=20
)

Claude: Found 3 unread emails from your boss in the last 7 days:

1. "Team performance review schedule" (Oct 24)
   - "Please review attached schedule and confirm your availability..."

2. "Project Alpha status update needed" (Oct 23)
   - "Can you send me the current status by EOD Thursday?"

3. "Budget concerns" (Oct 22)
   - "We need to discuss the Q4 spending. Let's meet tomorrow."

Would you like me to do anything with these emails?
```

### Workflow 4: Setup Verification

```
User: "I just configured a new account called 'client-work'. Can you verify it's set up correctly?"

Claude: → verify_setup(account="client-work")

Claude: I found some issues with your client-work account setup:

✓ Credentials file exists and is valid
✓ Token file exists and is valid
✓ Gmail API is accessible
✗ Missing required labels:
  - ai/to_answer
  - ai/to_read
  - ai/to_hide

Would you like me to create these labels for you?

User: "Yes please"

Claude: → create_label(account="client-work", label_name="ai/to_answer")
→ create_label(account="client-work", label_name="ai/to_read")
→ create_label(account="client-work", label_name="ai/to_hide")

Claude: Done! All required labels have been created. Your client-work account is now fully set up and ready to use.
```

### Workflow 5: Streaming Large Triage

```
User: "Triage all my personal email and show me the progress"

Claude: I'll triage your personal account with streaming progress.
→ triage_emails_stream(account="personal", max_emails=100, dry_run=false)

Claude: Starting triage for personal: 100 emails
Authenticating account 'personal'...
Found 100 emails to process

[1/100] TO_READ: Weekly newsletter from Medium
[2/100] TO_HIDE: LinkedIn connection request
[3/100] TO_ANSWER: "Can you review this?" from colleague@example.com
[4/100] TO_READ: GitHub security alert
...
[50/100] TO_HIDE: Promotional email from retailer
...
[100/100] TO_READ: Project update from team lead

Completed triage for personal: 100 emails processed

Claude: All done! I've processed 100 emails:
- 15 need your response (to_answer)
- 60 are informational (to_read)
- 25 are low priority (to_hide)
```

---

## Streaming Progress

### How Streaming Works

The `triage_emails_stream` tool uses **async generators** to yield progress updates as emails are processed. This is useful for:

1. **Long operations** - Triage 50+ emails without waiting for completion
2. **Real-time feedback** - See each email as it's categorized
3. **Debugging** - Identify which emails cause errors
4. **User experience** - Progress bars and status updates

### Streaming vs Non-Streaming

**triage_emails (non-streaming):**
```
→ triage_emails(account="work", max_emails=50)
[... wait 2-3 minutes ...]
← Returns complete summary
```

**triage_emails_stream (streaming):**
```
→ triage_emails_stream(account="work", max_emails=50)
← "Starting triage..."
← "[1/50] TO_ANSWER: Email subject"
← "[2/50] TO_READ: Another email"
...
← "[50/50] TO_HIDE: Last email"
← "Completed: 50 emails"
```

### Progress Message Format

Each progress message follows this format:

```
[current/total] CATEGORY: Subject (truncated to 50 chars)
```

Examples:
```
[1/50] TO_ANSWER: Re: Project deadline extension
[2/50] TO_READ: Weekly team newsletter
[3/50] TO_HIDE: LinkedIn connection request
[4/50] ERROR: Failed to parse email
```

### Event Queue for TUI

Streaming progress is also pushed to an **event queue** that powers the TUI monitor. Each event includes:

```python
{
  "timestamp": "2025-10-26T14:30:00Z",
  "account": "personal",
  "progress": 25,
  "total": 50,
  "message": "[25/50] TO_ANSWER: Important email",
  "data": {
    "category": "to_answer",
    "subject": "Important email",
    "from": "sender@example.com"
  }
}
```

---

## Rate Limiting

### Why Rate Limiting?

Gmail API has **strict quota limits**:
- 250 quota units per user per second
- 1 billion quota units per day

Exceeding these limits results in **429 errors** and temporary API blocks.

### Token Bucket Algorithm

Gmail Triage uses a **token bucket** algorithm for rate limiting:

1. Each tool has a "bucket" of tokens
2. Tokens refill at a constant rate (requests per minute)
3. Each request consumes 1 token
4. If no tokens available, request is rejected

**Benefits:**
- Burst allowance (up to bucket capacity)
- Gradual refill (prevents sustained overuse)
- Per-tool limits (critical operations have lower limits)

### Rate Limits by Tool

| Tool | Requests/Minute | Bucket Capacity | Refill Rate |
|------|----------------|-----------------|-------------|
| `list_accounts` | 60 | 60 tokens | 1 token/second |
| `triage_emails` | 5 | 5 tokens | 0.083 tokens/second |
| `triage_emails_stream` | 5 | 5 tokens | 0.083 tokens/second |
| `search_emails` | 20 | 20 tokens | 0.333 tokens/second |
| `get_account_stats` | 10 | 10 tokens | 0.167 tokens/second |
| `verify_setup` | 10 | 10 tokens | 0.167 tokens/second |
| `create_label` | 10 | 10 tokens | 0.167 tokens/second |

### What Happens When Rate Limited?

When you exceed a rate limit:

```python
RateLimitExceeded: Rate limit exceeded for triage_emails.
Max 5 requests/min. Please wait and try again.
```

**In Claude Desktop:**
```
User: Triage my email
Claude: → triage_emails(...)
Claude: I've hit the rate limit for email triaging (max 5 requests per minute).
Please wait about 12 seconds before trying again.
```

### Best Practices

1. **Don't spam tools** - Wait between requests
2. **Use streaming for large operations** - Better UX
3. **Batch operations** - Increase `max_emails` instead of multiple calls
4. **Check stats before triaging** - Use `get_account_stats` first
5. **Monitor in TUI** - See rate limit hits in real-time

### Resetting Rate Limits

Rate limits reset automatically based on token refill. You cannot manually reset them (this is intentional for API protection).

**Time to reset:**
- `triage_emails`: 12 seconds per token
- `search_emails`: 3 seconds per token
- `list_accounts`: 1 second per token

---

## TUI Monitor

### What is the TUI Monitor?

The **TUI (Text User Interface) Monitor** is a real-time dashboard that shows:
- MCP tool calls as they happen
- Streaming progress updates
- Rate limit events
- Error messages
- Server statistics

### Launching the Monitor

```bash
# Start MCP server with TUI monitor
ivai-gmail-mcp-monitor

# Or with custom config
ivai-gmail-mcp-monitor path/to/config.yaml
```

### TUI Layout

```
┌─────────────────────────────────────────────────────────────┐
│ Gmail Triage MCP Monitor                          10:30 AM  │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│ MCP Call Log                                     [60%]       │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ [10:30:15] CALL triage_emails(account="personal")       │ │
│ │ [10:30:45] OK triage_emails (30.2s)                     │ │
│ │ [10:31:00] CALL search_emails(account="work")           │ │
│ │ [10:31:02] OK search_emails (2.1s)                      │ │
│ │ [10:31:15] RATE_LIMIT triage_emails                     │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                               │
│ Streaming Progress                                [20%]      │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ [25/50] TO_ANSWER: Important project deadline           │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                               │
│ Statistics                                        [20%]      │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Total Calls: 142                                        │ │
│ │ Rate Limit Hits: 3                                      │ │
│ │ Uptime: 2h 15m                                          │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                               │
├─────────────────────────────────────────────────────────────┤
│ q: Quit  c: Clear logs  r: Refresh stats                    │
└─────────────────────────────────────────────────────────────┘
```

### Features

**Call Log Panel:**
- Shows all MCP tool invocations
- Color-coded by status (CALL=cyan, OK=green, ERROR=red, RATE_LIMIT=yellow)
- Includes execution time for completed calls
- Auto-scrolls as new events arrive

**Progress Panel:**
- Shows real-time streaming updates
- Updates as each email is processed
- Shows current progress (e.g., "[25/50]")
- Displays email subject and category

**Statistics Panel:**
- Total MCP calls made
- Rate limit hit count
- Server uptime
- Refreshes every second

### Keyboard Shortcuts

- `q` - Quit the monitor
- `c` - Clear the call log
- `r` - Refresh statistics

### Use Cases

**Development:**
- Debugging tool implementations
- Monitoring rate limit behavior
- Watching streaming progress
- Identifying slow operations

**Operations:**
- Monitoring production MCP usage
- Tracking error rates
- Watching for rate limit issues
- Server health monitoring

**Demo:**
- Showcasing real-time email triage
- Demonstrating streaming progress
- Visualizing AI agent interactions

---

## Troubleshooting

### MCP Server Not Found

**Symptom:**
```
Error: MCP server "ivai-gmail" not found
```

**Solutions:**

1. **Verify installation:**
   ```bash
   pip show ivai-gmail
   which ivai-gmail-mcp  # macOS/Linux
   where ivai-gmail-mcp  # Windows
   ```

2. **Check command path in config:**
   - Use absolute path to executable
   - On Windows: `C:\...\ivai-gmail-mcp.exe`
   - On macOS/Linux: `/usr/local/bin/ivai-gmail-mcp`

3. **Reinstall:**
   ```bash
   pip uninstall ivai-gmail
   pip install -e .
   ```

### Config File Not Found

**Symptom:**
```
Error: Config file not found: config.yaml
```

**Solutions:**

1. **Use absolute path:**
   ```json
   "env": {
     "CONFIG_PATH": "/full/path/to/config.yaml"
   }
   ```

2. **Check file exists:**
   ```bash
   ls config.yaml
   cat config.yaml  # verify it's valid YAML
   ```

3. **Use config.local.yaml:**
   - Server checks `config.local.yaml` first
   - Copy `config.yaml` to `config.local.yaml` for local overrides

### Authentication Errors

**Symptom:**
```
Error: Invalid credentials or token
```

**Solutions:**

1. **Verify setup:**
   ```
   User: Verify my personal account setup
   Claude: → verify_setup(account="personal")
   ```

2. **Re-authenticate:**
   ```bash
   ivai-gmail auth --account personal
   ```

3. **Check credentials file:**
   - Ensure `credentials.json` exists
   - Download fresh credentials from Google Cloud Console

4. **Delete and recreate token:**
   ```bash
   rm token_personal.json
   ivai-gmail auth --account personal
   ```

### Rate Limit Errors

**Symptom:**
```
RateLimitExceeded: Rate limit exceeded for triage_emails
```

**Solutions:**

1. **Wait before retrying:**
   - Tokens refill automatically
   - Wait 12 seconds for triage_emails
   - Wait 3 seconds for search_emails

2. **Reduce frequency:**
   - Don't call tools in rapid succession
   - Batch operations (increase `max_emails`)

3. **Monitor with TUI:**
   ```bash
   ivai-gmail-mcp-monitor
   ```
   Watch for RATE_LIMIT events

### Import Errors

**Symptom:**
```
ImportError: No module named 'mcp'
```

**Solutions:**

1. **Install dependencies:**
   ```bash
   pip install mcp fastmcp textual
   ```

2. **Reinstall everything:**
   ```bash
   pip install -e .
   ```

3. **Check Python version:**
   ```bash
   python --version  # Must be 3.8+
   ```

### Streaming Not Working

**Symptom:**
- No progress updates shown
- `triage_emails_stream` acts like `triage_emails`

**Solutions:**

1. **Check MCP client support:**
   - Some clients don't support streaming
   - Claude Desktop supports streaming

2. **Use TUI monitor:**
   ```bash
   ivai-gmail-mcp-monitor
   ```
   - Progress shows in TUI even if client doesn't stream

3. **Try non-streaming version:**
   ```
   → triage_emails(account="personal", max_emails=10)
   ```

### Permission Denied

**Symptom:**
```
PermissionError: [Errno 13] Permission denied
```

**Solutions:**

1. **macOS/Linux - Make executable:**
   ```bash
   chmod +x $(which ivai-gmail-mcp)
   ```

2. **Windows - Run as Administrator:**
   - Right-click Claude Desktop
   - "Run as Administrator"

3. **Check file permissions:**
   ```bash
   ls -la config.yaml
   ls -la credentials.json
   ```

### Gmail API Quota Exceeded

**Symptom:**
```
Error 429: Quota exceeded for quota metric 'Queries' and limit 'Queries per day'
```

**Solutions:**

1. **Wait 24 hours** - Daily quota resets at midnight Pacific Time

2. **Request quota increase:**
   - Go to Google Cloud Console
   - Navigate to "APIs & Services" > "Quotas"
   - Request increase for Gmail API

3. **Reduce usage:**
   - Lower `max_emails` parameter
   - Triage less frequently
   - Use search instead of full triage

### TUI Not Launching

**Symptom:**
```
Error: TUI monitor not available
```

**Solutions:**

1. **Install Textual:**
   ```bash
   pip install textual>=0.47.0
   ```

2. **Check terminal support:**
   - TUI requires terminal with color support
   - Works in: Windows Terminal, iTerm2, gnome-terminal
   - Doesn't work in: basic CMD, old terminals

3. **Fallback to stdio mode:**
   ```bash
   ivai-gmail-mcp  # No monitor
   ```

---

## Security Considerations

### What's Safe to Expose

**Via MCP Resources:**
- Account names (user-defined identifiers)
- Label names
- Email statistics (counts)
- Server status and uptime
- Configuration settings (non-sensitive)

**Via MCP Tools:**
- Email metadata (subject, sender, date)
- Email snippets (first 200 chars)
- Categorization results
- Label IDs

### What's NEVER Exposed

**Credentials & Tokens:**
- `credentials.json` file contents
- `token_*.json` file contents
- OAuth 2.0 access tokens
- OAuth 2.0 refresh tokens
- API keys

**File Paths:**
- Absolute paths to credentials files
- Absolute paths to token files
- Full config file paths
- Only basenames returned (e.g., "config.yaml" not "/home/user/gmail/config.yaml")

**Email Bodies:**
- Full email content is NEVER exposed via tools
- Only snippets (200 chars max)
- Bodies are used internally for LLM categorization but not returned

### Network Security

**Local-only by default:**
- MCP server uses stdio transport (no network)
- All communication via stdin/stdout
- No TCP ports opened
- No external network access

**Gmail API:**
- All Gmail API calls use HTTPS
- OAuth 2.0 authentication
- Credentials never transmitted to MCP client

### Best Practices

1. **Use config.local.yaml** for sensitive overrides
   ```yaml
   # config.local.yaml (add to .gitignore)
   accounts:
     - name: personal
       credentials_file: /private/path/credentials.json
   ```

2. **Restrict file permissions:**
   ```bash
   chmod 600 credentials.json
   chmod 600 token_*.json
   chmod 600 config.local.yaml
   ```

3. **Don't commit secrets:**
   ```bash
   # .gitignore
   credentials.json
   token_*.json
   config.local.yaml
   ```

4. **Monitor access:**
   - Use TUI monitor to watch tool calls
   - Check logs regularly
   - Review OAuth consent screen

5. **Limit account access:**
   - Only configure accounts you need
   - Set `enabled: false` for unused accounts
   - Use separate configs for different environments

### OAuth 2.0 Scopes

Gmail Triage requests these scopes:
- `https://www.googleapis.com/auth/gmail.modify` - Read and modify emails
- `https://www.googleapis.com/auth/gmail.labels` - Manage labels

**What this allows:**
- Read email metadata and content
- Apply/remove labels
- Create new labels
- Archive emails
- Mark as read/unread

**What this does NOT allow:**
- Send emails
- Delete emails permanently
- Share emails
- Access other Google services

### Revoking Access

To revoke Gmail Triage's access:

1. **Via Google Account:**
   - Go to https://myaccount.google.com/permissions
   - Find "Gmail Triage" or your app name
   - Click "Remove Access"

2. **Delete token file:**
   ```bash
   rm token_personal.json
   ```

3. **Re-authenticate when needed:**
   ```bash
   ivai-gmail auth --account personal
   ```

---

## API Reference

### Quick Reference Table

#### Tools

| Tool | Parameters | Returns | Rate Limit | Use Case |
|------|-----------|---------|------------|----------|
| `list_accounts` | None | `{accounts: [...], total: N}` | 60/min | List configured accounts |
| `triage_emails` | `account, max_emails=10, dry_run=true` | `{processed: N, categories: {...}}` | 5/min | Triage with summary |
| `triage_emails_stream` | `account, max_emails=10, dry_run=true` | Stream of progress messages | 5/min | Triage with streaming |
| `search_emails` | `account, query, max_results=20` | `{results: [...], total: N}` | 20/min | Search emails |
| `get_account_stats` | `account` | `{total_messages: N, labels: {...}}` | 10/min | Get statistics |
| `verify_setup` | `account` | `{credentials_valid: bool, ...}` | 10/min | Verify configuration |
| `create_label` | `account, label_name` | `{label_id: "...", created: bool}` | 10/min | Create Gmail label |

#### Resources

| Resource | URI | Returns | Purpose |
|----------|-----|---------|---------|
| Status | `ivai-gmail://status` | Server status and uptime | Health monitoring |
| Config | `ivai-gmail://config` | Sanitized configuration | Configuration info |
| Categories | `ivai-gmail://categories` | Email category definitions | Category reference |

### Entry Points

```bash
# Main MCP server (stdio only)
ivai-gmail-mcp [config_path]

# MCP server with TUI monitor
ivai-gmail-mcp-monitor [config_path]

# Environment variables
CONFIG_PATH=config.yaml ivai-gmail-mcp
LOG_LEVEL=DEBUG ivai-gmail-mcp
```

### Error Codes

| Error | Description | Solution |
|-------|-------------|----------|
| `RateLimitExceeded` | Too many requests | Wait and retry |
| `ValueError` | Invalid parameter | Check parameter format |
| `AuthenticationError` | Invalid credentials | Re-authenticate |
| `APIError` | Gmail API error | Check quota, retry |
| `ConfigError` | Invalid config | Verify config.yaml |

### Return Value Patterns

**Success (non-streaming):**
```json
{
  "account": "personal",
  "data": {...},
  "status": "success"
}
```

**Success (streaming):**
```
"Progress message 1"
"Progress message 2"
...
"Final summary"
```

**Error:**
```json
{
  "error": "Error message",
  "account": "personal",
  "status": "failed"
}
```

---

## Additional Resources

### Documentation

- [Main README](README.md) - Getting started guide
- [MCP Implementation Tasks](MCP_IMPLEMENTATION_TASKS.md) - Implementation details
- [.mcp/README.md](.mcp/README.md) - Configuration examples

### External Links

- [Model Context Protocol Specification](https://modelcontextprotocol.io)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)
- [Gmail API Documentation](https://developers.google.com/gmail/api)
- [Claude Desktop](https://claude.ai/desktop)

### Support

For issues or questions:
1. Check this documentation
2. Review logs in `logs/gmail_triage.log`
3. Run with TUI monitor for debugging
4. Verify setup with `verify_setup` tool

---

**Document Version:** 1.0.0
**Last Updated:** 2025-10-26
**Status:** Production Ready

Happy triaging!
