# Quick Start Guide

Get Gmail Triage up and running in 5 minutes!

## Prerequisites

- ✅ Python 3.8+ installed
- ✅ Ollama running locally
- ✅ Gmail account

## Step-by-Step Setup

### 1. Install Dependencies (30 seconds)

```bash
cd c:\code\email
pip install -r requirements.txt
```

### 2. Configure (2 minutes)

**Your config files are already set up!** You already have:
- ✅ `config.local.yaml` - Working configuration
- ✅ `credentials.json` - OAuth credentials
- ✅ `token.json` - OAuth token

Just verify your settings in `config.local.yaml`:

```yaml
ollama:
  model: "gmail-triage"  # ✅ Model exists

runtime:
  dry_run: true  # ✅ Safe mode
  max_emails_per_account: 10

accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials.json"  # ✅ File exists
    token_file: "token.json"  # ✅ File exists
```

### 3. Run! (30 seconds)

```bash
# Process recent emails (recommended for daily use)
python gmail_triage_cli.py

# First run? Process ALL emails to categorize your entire inbox
python gmail_triage_cli.py --full-scan

# Preview changes without applying labels
python gmail_triage_cli.py --dry-run

# Process more emails at once
python gmail_triage_cli.py --max-emails 500
```

That's it! 🎉

## What You'll See

The script will:

1. **Authenticate** - Uses your existing token
2. **Search** - Finds emails matching your query
3. **Categorize** - Uses Ollama AI to analyze each email
4. **Suggest Labels** - Shows what labels would be applied
5. **Display Results** - Pretty table of actionable emails

### Sample Output

```
[21:56:40] INFO Starting Gmail Triage
           INFO Config file: config.local.yaml
           INFO Ollama model: gmail-triage
           INFO Dry run mode: ON (no changes will be made)

───────────────────────────────────────────
[personal] Starting triage for account: personal
───────────────────────────────────────────

[personal] Searching emails...
[personal] Found 9 email(s) to process

[personal] [1/9] Processing: 'Critical security alert' from Google
[personal] [1/9] [ANSWER] Category: ANSWER | Importance: 2

... (continues for all emails)

══════════════════════════════════════════
FINAL SUMMARY
══════════════════════════════════════════

┌────────────── Actionable Emails ───────────────┐
│ Account  │ Imp │ Cat    │ From    │ Subject   │
├──────────┼─────┼────────┼─────────┼───────────┤
│ personal │  2  │ answer │ Google  │ Security  │
│ personal │  1  │ read   │ Newsletter...       │
└──────────┴─────┴────────┴─────────┴───────────┘

Total actionable emails: 6
DRY RUN MODE - No changes were made to Gmail

Total time: 45.2 seconds
Gmail Triage completed successfully
```

## What It Did (DRY RUN Mode)

✅ Connected to Gmail
✅ Found 9 emails
✅ Analyzed each with AI
✅ Categorized into:
  - **Answer**: Needs response
  - **Read**: FYI/informational
  - **Hide**: Promotional/noise

❌ Did NOT label emails (dry_run: true)

## Next Steps

### Test Run Complete? Turn Off Dry Run

Edit `config.local.yaml`:

```yaml
runtime:
  dry_run: false  # ← Change this
```

Now run again:

```bash
python gmail_triage_cli.py
```

This time it will ACTUALLY apply labels! 🏷️

### Want More Emails?

```yaml
runtime:
  max_emails_per_account: 50  # Process more emails
```

### Different Time Range?

```yaml
accounts:
  - name: "personal"
    query: "newer_than:30d -in:chats -label:ai/processed"
```

### Add More Accounts?

```yaml
accounts:
  - name: "personal"
    credentials_file: "credentials.json"
    token_file: "token.json"

  - name: "work"  # Add another account
    enabled: true
    credentials_file: "credentials_work.json"
    token_file: "token_work.json"
```

## Common Commands

```bash
# Run triage
python gmail_triage_cli.py

# Install as package
pip install -e .
gmail-triage

# Check logs
tail -f logs/gmail_triage.log

# View config
cat config.local.yaml
```

## Troubleshooting

### Ollama Not Running?

```bash
ollama list
ollama serve
```

### Need to Re-authenticate?

```bash
del token.json
python gmail_triage_cli.py
```

### Want to See More Details?

```yaml
runtime:
  log_level: "DEBUG"  # More verbose output
```

## Tips

1. **Start with dry_run: true** to test
2. **Process few emails first** (max_emails: 10)
3. **Check logs** for detailed information
4. **Review categorization** before going live
5. **Use custom labels** per account if needed

## Environment Variables (Optional)

Create `.env` to override settings:

```env
DRY_RUN=false
MAX_EMAILS=50
LOG_LEVEL=DEBUG
```

Overrides `config.local.yaml` settings!

## Schedule Automated Runs

### Windows (Task Scheduler)
```powershell
# Run daily at 9 AM
$action = New-ScheduledTaskAction -Execute "python" -Argument "c:\code\email\gmail_triage_cli.py"
$trigger = New-ScheduledTaskTrigger -Daily -At 9am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "Gmail Triage"
```

### Linux/Mac (Cron)
```bash
# Add to crontab: Run daily at 9 AM
0 9 * * * cd /path/to/gmail-triage && python gmail_triage_cli.py
```

## Full Documentation

- [README.md](README.md) - Complete overview
- [SETUP_GUIDE.md](SETUP_GUIDE.md) - Detailed setup
- [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) - Code architecture
- [docs/MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md) - Upgrading guide

## Questions?

Check the logs:
```bash
cat logs/gmail_triage.log
```

---

**You're all set!** 🚀

Run `python gmail_triage_cli.py` and start triaging emails with AI!
