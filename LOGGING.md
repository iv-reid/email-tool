# Logging Guide

The Gmail Triage script provides comprehensive, human-readable logging so you always know exactly what's happening.

## Two Types of Logs

### 1. Console Output (Real-time, emoji-rich)

Watch the script work in real-time with visual indicators:

```
🚀 Starting Gmail Triage
📋 Config file: c:\code\email\config.local.yaml
🤖 Ollama model: gmail-triage
🌐 Ollama URL: http://localhost:11434/api/generate
⚙️  Dry run mode: ON (no changes will be made)
📊 Log level: INFO
📝 Log file: gmail_triage.log

🤖 Initializing Ollama client...
✅ Ollama client ready

📧 Found 1 account(s) to process
   • personal

────────────────────────────────────────────────────────────────────────────────
[personal] 📧 Starting triage for account: personal
────────────────────────────────────────────────────────────────────────────────
[personal] 🔐 Starting authentication...
[personal] ✅ Authenticated successfully
[personal] 🏷️  Checking Gmail labels...
[personal] ✅ All labels already exist
[personal] 🔍 Searching emails with query: newer_than:7d -in:chats -category:promotions -label:ai/processed
[personal] 📬 Found 5 email(s) to process
[personal] 🔄 Processing 5 email(s)...

[personal] [1/5] 📨 Processing: 'Q4 Review Meeting - Action Required' from manager@company.com
[personal] [1/5] ✉️  Category: ANSWER | Importance: 2

[personal] [2/5] 📨 Processing: 'Your Weekly Newsletter' from newsletter@example.com
[personal] [2/5] 🗑️ Category: HIDE | Importance: 0

[personal] [3/5] 📨 Processing: 'Interesting Article on AI' from colleague@company.com
[personal] [3/5] 📖 Category: READ | Importance: 1

[personal] [4/5] 📨 Processing: 'Security Alert: New Login' from security@company.com
[personal] [4/5] ✉️  Category: ANSWER | Importance: 3

[personal] [5/5] 📨 Processing: 'Receipt for Your Purchase' from store@shop.com
[personal] [5/5] 🗑️ Category: HIDE | Importance: 0

[personal] 📊 Triage Summary:
[personal]   🗑️  Hidden: 2
[personal]   📖 To Read: 1
[personal]   ✉️  To Answer: 2
[personal]   ⚠️  Errors: 0
[personal] ✅ Completed: 3 actionable email(s)

════════════════════════════════════════════════════════════════════════════════
📊 FINAL SUMMARY
════════════════════════════════════════════════════════════════════════════════

                              Actionable Emails
┌─────────┬─────┬────────┬──────────────────────┬────────────────┬───────────────┬──────────────┐
│ Account │ Imp │ Cat    │ From                 │ Subject        │ Summary       │ Action Items │
├─────────┼─────┼────────┼──────────────────────┼────────────────┼───────────────┼──────────────┤
│ personal│  3  │ answer │ security@company.com │ Security Alert │ New login det.│ Review login │
│ personal│  2  │ answer │ manager@company.com  │ Q4 Review Meet.│ Prepare slides│ Prepare Q4   │
│ personal│  1  │ read   │ colleague@company.co │ Interesting Ar.│ AI article    │              │
└─────────┴─────┴────────┴──────────────────────┴────────────────┴───────────────┴──────────────┘

Total actionable emails: 3

⏱️  Total time: 12.3 seconds
✅ Gmail Triage completed successfully
════════════════════════════════════════════════════════════════════════════════
```

### 2. Log File (Timestamped, permanent record)

File: `gmail_triage.log`

```
2025-01-15 14:23:45 | INFO     | ================================================================================
2025-01-15 14:23:45 | INFO     | Gmail Triage Session Started
2025-01-15 14:23:45 | INFO     | ================================================================================
2025-01-15 14:23:45 | INFO     | 🚀 Starting Gmail Triage
2025-01-15 14:23:45 | INFO     | 📋 Config file: c:\code\email\config.local.yaml
2025-01-15 14:23:45 | INFO     | 🤖 Ollama model: gmail-triage
2025-01-15 14:23:45 | INFO     | 🌐 Ollama URL: http://localhost:11434/api/generate
2025-01-15 14:23:45 | INFO     | ⚙️  Dry run mode: ON (no changes will be made)
2025-01-15 14:23:45 | INFO     | 📊 Log level: INFO
2025-01-15 14:23:45 | INFO     | 📝 Log file: gmail_triage.log
2025-01-15 14:23:45 | INFO     |
🤖 Initializing Ollama client...
2025-01-15 14:23:45 | INFO     | ✅ Ollama client ready
2025-01-15 14:23:45 | INFO     |
📧 Found 1 account(s) to process
2025-01-15 14:23:45 | INFO     |    • personal
2025-01-15 14:23:45 | INFO     |
────────────────────────────────────────────────────────────────────────────────
2025-01-15 14:23:45 | INFO     | [personal] 📧 Starting triage for account: personal
2025-01-15 14:23:45 | INFO     | ────────────────────────────────────────────────────────────────────────────────
2025-01-15 14:23:45 | INFO     | [personal] 🔐 Starting authentication...
2025-01-15 14:23:45 | DEBUG    | [personal] Using credentials: credentials_personal.json
2025-01-15 14:23:45 | DEBUG    | [personal] Loading existing token: token_personal.json
2025-01-15 14:23:46 | INFO     | [personal] ✅ Authenticated successfully
2025-01-15 14:23:46 | INFO     | [personal] 🏷️  Checking Gmail labels...
2025-01-15 14:23:47 | DEBUG    | [personal] Found 156 existing labels
2025-01-15 14:23:47 | DEBUG    | [personal] Label 'ai/to_hide' exists with ID: Label_8234234234
2025-01-15 14:23:47 | DEBUG    | [personal] Label 'ai/to_read' exists with ID: Label_8234234235
2025-01-15 14:23:47 | DEBUG    | [personal] Label 'ai/to_answer' exists with ID: Label_8234234236
2025-01-15 14:23:47 | DEBUG    | [personal] Label 'ai/error' exists with ID: Label_8234234237
2025-01-15 14:23:47 | DEBUG    | [personal] Label 'ai/processed' exists with ID: Label_8234234238
2025-01-15 14:23:47 | INFO     | [personal] ✅ All labels already exist
2025-01-15 14:23:47 | INFO     | [personal] 🔍 Searching emails with query: newer_than:7d -in:chats -category:promotions -label:ai/processed
2025-01-15 14:23:47 | DEBUG    | [personal] Max results: 10
2025-01-15 14:23:48 | INFO     | [personal] 📬 Found 5 email(s) to process
2025-01-15 14:23:48 | INFO     | [personal] 🔄 Processing 5 email(s)...
2025-01-15 14:23:48 | DEBUG    | [personal] [1/5] Fetching message 18d9f8e2a9...
2025-01-15 14:23:48 | INFO     | [personal] [1/5] 📨 Processing: 'Q4 Review Meeting - Action Required' from manager@company.com
2025-01-15 14:23:48 | DEBUG    | 🤖 Sending to Ollama: Q4 Review Meeting - Action Required...
2025-01-15 14:23:49 | DEBUG    | ✅ Ollama categorized as: answer
2025-01-15 14:23:49 | INFO     | [personal] [1/5] ✉️  Category: ANSWER | Importance: 2
2025-01-15 14:23:49 | DEBUG    | [personal] [1/5] Reason: Requires preparation and action
2025-01-15 14:23:49 | DEBUG    | [personal] 🔸 DRY-RUN: Would apply labels ['ai/to_answer', 'ai/processed'] to message 18d9f8e2a9...
2025-01-15 14:23:49 | DEBUG    | [personal] [1/5] Added to actionable list
2025-01-15 14:23:49 | DEBUG    | [personal] [2/5] Fetching message 18d9f8e3b2...
2025-01-15 14:23:50 | INFO     | [personal] [2/5] 📨 Processing: 'Your Weekly Newsletter' from newsletter@example.com
2025-01-15 14:23:50 | DEBUG    | 🤖 Sending to Ollama: Your Weekly Newsletter...
2025-01-15 14:23:51 | DEBUG    | ✅ Ollama categorized as: hide
2025-01-15 14:23:51 | INFO     | [personal] [2/5] 🗑️ Category: HIDE | Importance: 0
2025-01-15 14:23:51 | DEBUG    | [personal] [2/5] Reason: promotional newsletter
2025-01-15 14:23:51 | DEBUG    | [personal] 🔸 DRY-RUN: Would apply labels ['ai/to_hide', 'ai/processed'] to message 18d9f8e3b2...
```

## Understanding the Emoji Indicators

| Emoji | Meaning |
|-------|---------|
| 🚀 | Starting up |
| 📋 | Configuration |
| 🤖 | Ollama/AI operations |
| 🌐 | Network/URL |
| ⚙️  | Settings |
| 📊 | Statistics |
| 📝 | File/Log |
| 📧 | Account/Gmail |
| 🔐 | Authentication |
| ✅ | Success |
| 🏷️  | Labels |
| 🔍 | Searching |
| 📬 | Found emails |
| 🔄 | Processing |
| 📨 | Individual email |
| 🗑️ | Hide category |
| 📖 | Read category |
| ✉️  | Answer category |
| ⚠️  | Warning/Error |
| ❌ | Fatal error |
| 🔸 | Dry-run operation |
| ⏱️  | Timing |

## Switching Between Log Levels

### INFO Level (Default)
Clean, easy to read, shows important events only.

```yaml
runtime:
  log_level: "INFO"
```

**Output:** Major steps, categorization results, summaries.

### DEBUG Level (Verbose)
Shows everything - useful for troubleshooting.

```yaml
runtime:
  log_level: "DEBUG"
```

**Additional output:**
- Exact credentials/token files used
- Raw Ollama responses
- Label IDs
- Message IDs
- API call details
- Categorization reasoning

### WARNING Level (Quiet)
Only warnings and errors.

```yaml
runtime:
  log_level: "WARNING"
```

**Output:** Problems only, minimal noise.

## What Gets Logged Where

| Information | Console | Log File |
|------------|---------|----------|
| Startup config | ✅ | ✅ |
| Authentication | ✅ | ✅ + details |
| Label management | ✅ | ✅ + IDs |
| Email search | ✅ | ✅ + query |
| Email processing | ✅ | ✅ + full |
| Ollama requests | DEBUG only | ✅ always |
| Categorization | ✅ | ✅ + reason |
| Label application | ✅ | ✅ + IDs |
| Summary stats | ✅ | ✅ |
| Errors | ✅ | ✅ + traceback |
| Timing | ✅ | ✅ |

## Log File Rotation

The log file appends to `gmail_triage.log` with each run. To prevent it from growing indefinitely:

**Manual cleanup:**
```bash
# Keep last 1000 lines
tail -1000 gmail_triage.log > gmail_triage.log.tmp && mv gmail_triage.log.tmp gmail_triage.log
```

**Automatic rotation with logrotate (Linux):**
```
/path/to/email/gmail_triage.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
}
```

## Troubleshooting with Logs

### Problem: Script hangs

**Check:** Are you in DEBUG mode? Look for the last line logged:
```
2025-01-15 14:23:48 | DEBUG    | 🤖 Sending to Ollama: Some email...
```
If it stops here, Ollama is not responding.

### Problem: Emails not categorized correctly

**Check:** Enable DEBUG and review Ollama's responses:
```
2025-01-15 14:23:49 | DEBUG    | ✅ Ollama categorized as: hide
2025-01-15 14:23:49 | DEBUG    | [personal] [1/5] Reason: promotional newsletter
```

### Problem: Authentication fails

**Check:** Look for:
```
2025-01-15 14:23:45 | ERROR    | [personal] ❌ Credentials file not found: credentials_personal.json
```

### Problem: Labels not applying

**Check for dry-run mode:**
```
2025-01-15 14:23:45 | INFO     | ⚙️  Dry run mode: ON (no changes will be made)
```

## You Never Need to Look Elsewhere

**Everything is logged:**
- ✅ What files are being used
- ✅ What API calls are made
- ✅ What Ollama returns
- ✅ What labels are applied
- ✅ What went wrong (if anything)
- ✅ How long it took

Just check the console or `gmail_triage.log` - all the information you need is there!