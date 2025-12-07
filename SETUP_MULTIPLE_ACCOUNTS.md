# Setting Up Multiple Gmail Accounts - Complete Guide

This guide shows you how to set up Gmail API access for multiple Gmail accounts with automatic OAuth configuration and gcloud account switching.

## Quick Start

### Windows (PowerShell)

```powershell
# Setup your first account (personal)
.\scripts\setup_gmail_account.ps1 -AccountName personal -GmailAddress myemail@gmail.com

# Setup your second account (work)
.\scripts\setup_gmail_account.ps1 -AccountName work -GmailAddress work@company.com

# List configured gcloud accounts
.\scripts\setup_gmail_account.ps1 -ListAccounts
```

### Linux/Mac (Bash)

```bash
# Make script executable (first time only)
chmod +x scripts/setup_gmail_account.sh

# Setup your first account (personal)
./scripts/setup_gmail_account.sh -n personal -e myemail@gmail.com

# Setup your second account (work)
./scripts/setup_gmail_account.sh -n work -e work@company.com

# List configured gcloud accounts
./scripts/setup_gmail_account.sh -l
```

## What the Script Does

The automated setup script handles:

1. ✅ **Checks Google Cloud CLI installation**
2. ✅ **Lists or adds Google accounts** to gcloud
3. ✅ **Switches to the correct account** automatically
4. ✅ **Creates a Google Cloud project** for each account
5. ✅ **Enables Gmail API** on the project
6. ✅ **Opens OAuth consent screen** configuration
7. ✅ **Opens OAuth credentials** creation page
8. ✅ **Saves credentials** with proper naming (`credentials_<name>.json`)
9. ✅ **Shows next steps** for config.yaml

## Prerequisites

### Install Google Cloud CLI

#### Windows
1. Download installer: https://cloud.google.com/sdk/docs/install
2. Run `GoogleCloudSDKInstaller.exe`
3. Follow installer prompts
4. Restart PowerShell

#### Linux
```bash
# Debian/Ubuntu
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Or use snap
sudo snap install google-cloud-cli --classic
```

#### Mac
```bash
# Using Homebrew
brew install google-cloud-sdk

# Or download installer
https://cloud.google.com/sdk/docs/install
```

### Verify Installation

```bash
gcloud --version
```

You should see: `Google Cloud SDK X.XX.X`

## Step-by-Step Setup

### Example: Setting Up 3 Accounts

#### 1. Personal Gmail Account

```powershell
# Windows
.\scripts\setup_gmail_account.ps1 -AccountName personal -GmailAddress me@gmail.com

# Linux/Mac
./scripts/setup_gmail_account.sh -n personal -e me@gmail.com
```

**What happens:**
- If `me@gmail.com` not in gcloud → Browser opens for authentication
- Creates project: `gmail-triage-personal-20250126123456`
- Enables Gmail API
- Opens OAuth consent screen (you fill in details)
- Opens credentials page (you create & download)
- Saves as: `credentials_personal.json`

#### 2. Work Gmail Account

```powershell
# Windows
.\scripts\setup_gmail_account.ps1 -AccountName work -GmailAddress work@company.com

# Linux/Mac
./scripts/setup_gmail_account.sh -n work -e work@company.com
```

**What happens:**
- Switches gcloud to `work@company.com`
- Creates new project: `gmail-triage-work-20250126123457`
- Enables Gmail API (separate from personal)
- Configure OAuth for this account
- Saves as: `credentials_work.json`

#### 3. Side Project Account

```powershell
# Windows
.\scripts\setup_gmail_account.ps1 -AccountName sideproject -GmailAddress project@gmail.com

# Linux/Mac
./scripts/setup_gmail_account.sh -n sideproject -e project@gmail.com
```

**Result:** `credentials_sideproject.json`

### Update Configuration

After running the setup script for each account, update your `config.local.yaml`:

```yaml
accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials_personal.json"
    token_file: "token_personal.json"
    custom_tags:
      - "personal"
      - "2025"
    labels:
      to_hide: "personal/archive"
      to_read: "personal/read"
      to_answer: "personal/respond"

  - name: "work"
    enabled: true
    credentials_file: "credentials_work.json"
    token_file: "token_work.json"
    custom_tags:
      - "work"
      - "Q1-2025"
      - "client-emails"
    labels:
      to_hide: "work/archive"
      to_read: "work/important"
      to_answer: "work/action-needed"

  - name: "sideproject"
    enabled: true
    credentials_file: "credentials_sideproject.json"
    token_file: "token_sideproject.json"
    custom_tags:
      - "side-project"
      - "consulting"
    labels:
      to_hide: "project/archive"
      to_read: "project/review"
      to_answer: "project/respond"
```

## First Run - OAuth Authorization

When you run Gmail Triage for the first time:

```bash
python gmail_triage_cli.py
```

**For EACH account**, a browser will open:
1. First account (personal) → Authorize → Creates `token_personal.json`
2. Second account (work) → Authorize → Creates `token_work.json`
3. Third account (sideproject) → Authorize → Creates `token_sideproject.json`

After first run, tokens are reused (no browser needed).

## OAuth Consent Screen Details

When the script opens the OAuth consent screen, fill in:

### Required Fields:
- **App name**: `Gmail Triage` (or your preferred name)
- **User support email**: Select your email from dropdown
- **Developer contact information**: Enter your email

### Scopes (Step 2):
- Click "Save and Continue" (no additional scopes needed)

### Test Users (Step 3):
- Click "Save and Continue" (app will work for your account)

### Publishing Status:
- Your app stays in "Testing" mode
- Only you (and test users you add) can use it
- No verification needed for personal use

## Google Cloud Account Switching

The script automatically handles account switching:

```bash
# Check current account
gcloud config get-value account

# List all accounts
gcloud auth list

# Manually switch (if needed)
gcloud config set account your-email@gmail.com
```

Each Gmail account has its **own Google Cloud project**, so they don't interfere with each other.

## File Structure After Setup

```
c:\code\email\
├── credentials_personal.json       ← Personal account OAuth
├── credentials_work.json            ← Work account OAuth
├── credentials_sideproject.json     ← Side project OAuth
├── token_personal.json              ← Generated on first run
├── token_work.json                  ← Generated on first run
├── token_sideproject.json           ← Generated on first run
└── config.local.yaml                ← Points to all credentials
```

## Troubleshooting

### Script can't find gcloud

**Problem:** `gcloud: command not found`

**Solution:**
```bash
# Windows: Restart PowerShell after installing
# Linux/Mac: Run source command or restart terminal
exec -l $SHELL

# Verify
gcloud --version
```

### Account not switching

**Problem:** Wrong account is active

**Solution:**
```bash
# Manually switch
gcloud config set account correct-email@gmail.com

# Verify
gcloud config get-value account
```

### Credentials file not downloading

**Problem:** Browser download blocked or wrong location

**Solution:**
1. Check your Downloads folder
2. Look for files like `client_secret_*.json`
3. When script prompts, enter full path:
   - Windows: `C:\Users\YourName\Downloads\client_secret_123.json`
   - Linux/Mac: `~/Downloads/client_secret_123.json`

### OAuth consent screen errors

**Problem:** "App not verified" or "This app hasn't been verified"

**Solution:**
- This is normal for personal apps in "Testing" mode
- Click "Advanced" → "Go to Gmail Triage (unsafe)"
- Your app only works for your accounts (secure)

### Project already exists

**Problem:** Project ID conflict

**Solution:**
- Each run creates a unique project (with timestamp)
- If it exists, script will set it as active and continue
- No action needed

## Advanced: Different Google Workspace Domains

If you have accounts from different Google Workspace organizations:

```bash
# Company A workspace
./scripts/setup_gmail_account.sh -n companyA -e me@companya.com

# Company B workspace
./scripts/setup_gmail_account.sh -n companyB -e me@companyb.com
```

Each workspace gets its own:
- Google Cloud project
- OAuth credentials
- Independent API quotas

## Security Best Practices

1. **Never commit credentials to git**:
   - `.gitignore` already excludes `credentials_*.json`
   - `.gitignore` already excludes `token_*.json`

2. **Rotate credentials regularly**:
   - Delete old credentials in Google Cloud Console
   - Re-run setup script

3. **Review OAuth scopes**:
   - Script only requests: `https://www.googleapis.com/auth/gmail.modify`
   - No access to other Google services

4. **Monitor API usage**:
   - Check quotas in Google Cloud Console
   - Each project has independent quotas

## Command Reference

### Windows PowerShell

```powershell
# Setup account
.\scripts\setup_gmail_account.ps1 -AccountName <name> -GmailAddress <email>

# List accounts
.\scripts\setup_gmail_account.ps1 -ListAccounts

# Help
.\scripts\setup_gmail_account.ps1 -Help
```

### Linux/Mac Bash

```bash
# Setup account
./scripts/setup_gmail_account.sh -n <name> -e <email>

# List accounts
./scripts/setup_gmail_account.sh -l

# Help
./scripts/setup_gmail_account.sh -h
```

## Next Steps

After setup:

1. **Test with dry-run**:
   ```bash
   python gmail_triage_cli.py --dry-run --max-emails 5
   ```

2. **Use interactive mode**:
   ```bash
   python gmail_triage_cli.py
   # Select accounts, choose mode, confirm settings
   ```

3. **Process specific accounts**:
   ```bash
   python gmail_triage_cli.py --no-interactive --accounts personal work
   ```

4. **Schedule automation** (optional):
   - Windows: Task Scheduler
   - Linux/Mac: cron job

## Support

If you encounter issues:

1. Check this guide's troubleshooting section
2. Verify gcloud installation: `gcloud --version`
3. Verify account: `gcloud config get-value account`
4. Check logs: `logs/gmail_triage.log`

---

Happy Email Triaging! 🎉
