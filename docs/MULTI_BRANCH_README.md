# Gmail Triage - Multi Branch Features

This document describes the new features implemented in the `multi` branch.

## New Features

### 1. Interactive CLI Mode

The tool now features an **interactive command-line interface** that guides you through the configuration process.

#### Features:
- **Account Selection**: Choose which accounts to process (checkbox selection)
- **Processing Mode**: Select between Auto, Full Scan, or Custom
- **Dry Run Confirmation**: Confirm whether to preview or apply changes
- **Configuration Summary**: Review your selections before processing
- **Final Confirmation**: Confirm before starting the triage process

#### Usage:

```bash
# Interactive mode (default)
python gmail_triage_cli.py

# Skip interactive mode
python gmail_triage_cli.py --no-interactive
```

### 2. Account Filtering

Process specific accounts instead of all configured accounts.

#### Interactive Mode:
Select from a checkbox list of available accounts.

#### Command Line:
```bash
# Process only specific accounts
python gmail_triage_cli.py --no-interactive --accounts personal work

# Process single account
python gmail_triage_cli.py --no-interactive --accounts personal
```

### 3. Processing Modes

Choose how many emails to process:

#### Auto Mode (Default)
- Processes recent emails only
- Uses `max_emails_per_account` from config
- Recommended for daily use

####  Full Scan Mode
- Processes ALL emails (removes date filters)
- Good for first run or catching up
- Ignores `newer_than` filters in queries

```bash
python gmail_triage_cli.py --full-scan
```

#### Custom Mode
- Specify exact number of emails per account
- Interactive mode prompts for the number
- Command line uses `--max-emails`

```bash
python gmail_triage_cli.py --max-emails 500
```

### 4. Custom Tags Per Account

Add custom Gmail labels to all emails processed for a specific account.

#### Configuration:

```yaml
accounts:
  - name: "personal"
    credentials_file: "credentials_personal.json"
    token_file: "token_personal.json"
    custom_tags:
      - "reviewed"
      - "personal/inbox"
      - "2025"

  - name: "work"
    credentials_file: "credentials_work.json"
    token_file: "token_work.json"
    custom_tags:
      - "work/processed"
      - "Q1-2025"
```

#### How It Works:
1. Custom tags are automatically created if they don't exist
2. All emails processed for that account get the custom tags
3. Custom tags are applied **in addition** to category labels (`ai/to_hide`, `ai/to_read`, etc.)

#### Example:
If an email is categorized as "HIDE" for the "personal" account with custom tags `["reviewed", "personal/inbox"]`:

**Labels Applied:**
- `ai/to_hide` (category label)
- `ai/processed` (processed marker)
- `reviewed` (custom tag)
- `personal/inbox` (custom tag)
- Removed from `INBOX` (if `archive_categories.hide: true`)

### 5. Enhanced Configuration

#### New Config Section:

```yaml
gmail:
  # ... existing config ...

  # Inbox management - archive emails by category
  archive_categories:
    hide: true      # Archive low-priority emails
    read: false     # Keep informational emails in inbox
    answer: false   # Keep actionable emails in inbox
    error: false    # Keep errors in inbox

accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials_personal.json"
    token_file: "token_personal.json"

    # Custom tags - applied to ALL emails from this account
    custom_tags:
      - "reviewed"
      - "personal"

    # Account-specific labels
    labels:
      to_hide: "personal/archive"
      to_read: "personal/read"
      to_answer: "personal/respond"
```

## Complete Usage Examples

### Interactive Mode (Recommended)

```bash
# Start interactive mode
python gmail_triage_cli.py

# Follow prompts:
# 1. Select accounts (checkbox)
# 2. Choose processing mode (Auto/Full/Custom)
# 3. Confirm dry-run mode
# 4. Review summary
# 5. Confirm and start
```

### Non-Interactive Mode

```bash
# Process all accounts, dry-run
python gmail_triage_cli.py --no-interactive --dry-run

# Process specific accounts, full scan
python gmail_triage_cli.py --no-interactive --accounts personal work --full-scan

# Custom number of emails
python gmail_triage_cli.py --no-interactive --max-emails 500

# Combine options
python gmail_triage_cli.py --no-interactive --accounts personal --full-scan --max-emails 1000
```

## Migration from Main Branch

### 1. Update Requirements

```bash
pip install questionary==2.0.1
```

### 2. Update Config (Optional)

Add custom tags to your accounts:

```yaml
accounts:
  - name: "personal"
    # ... existing config ...
    custom_tags:
      - "your-custom-tag"
      - "another-tag"
```

### 3. Run Interactive Mode

```bash
python gmail_triage_cli.py
```

The interactive mode will guide you through the new options!

## Technical Implementation

### New Files:
- `src/gmail_triage/interactive_cli.py` - Interactive CLI implementation using `questionary`

### Modified Files:
- `src/gmail_triage/cli.py` - Added interactive mode support
- `src/gmail_triage/config.py` - Added `custom_tags` support and account filtering
- `src/gmail_triage/gmail_client.py` - Enhanced `ensure_labels()` to create custom tags
- `src/gmail_triage/triage.py` - Apply custom tags to emails
- `config.yaml` - Added custom_tags example
- `requirements.txt` - Added `questionary` dependency

### New Dependencies:
- `questionary==2.0.1` - Interactive CLI prompts

## Benefits

1. **Better User Experience**: Interactive mode is much more user-friendly
2. **Flexible Account Selection**: Process specific accounts without editing config
3. **Custom Tagging**: Add organization-specific labels beyond the standard categories
4. **Processing Modes**: Choose between quick daily scans or comprehensive full scans
5. **Backward Compatible**: All existing command-line options still work

## Examples with Custom Tags

### Personal Email Organization:

```yaml
accounts:
  - name: "personal"
    custom_tags:
      - "2025"              # Year tag
      - "personal/reviewed" # Review marker
      - "needs-action"      # Manual follow-up flag
```

### Work Email with Projects:

```yaml
accounts:
  - name: "work"
    custom_tags:
      - "project-alpha"     # Project-specific tag
      - "Q1-2025"           # Quarter tag
      - "executive-summary" # VIP marker
```

### Multiple Workspaces:

```yaml
accounts:
  - name: "company-a"
    custom_tags:
      - "companyA"
      - "client-work"

  - name: "company-b"
    custom_tags:
      - "companyB"
      - "consulting"
```

## Future Enhancements

Potential features for future branches:
- Per-email custom tagging (interactive approval per email)
- Rule-based custom tagging (e.g., tag emails from specific senders)
- Conditional archiving (archive based on sender, subject patterns)
- Custom Ollama prompts per account
- Email prioritization scores

## Testing

```bash
# Test interactive mode with dry-run
python gmail_triage_cli.py

# Test account filtering
python gmail_triage_cli.py --no-interactive --accounts personal --dry-run

# Test custom tags (add to config first)
python gmail_triage_cli.py --no-interactive --dry-run --max-emails 3
```

Check logs for:
- "Creating custom tag 'your-tag-name'..."
- "Adding custom tag: your-tag-name"

## Branch Information

- **Branch Name**: `multi`
- **Base**: `main`
- **Status**: ✅ Ready for testing
- **Breaking Changes**: None (fully backward compatible)

---

Happy Email Triaging! 🎉
