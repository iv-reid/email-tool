# Gmail Triage - Complete Setup Guide

Step-by-step guide to set up Gmail Triage with local Ollama integration.

## Prerequisites

- Python 3.8 or higher
- Ollama installed and running
- A Google account with Gmail

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `google-api-python-client` - Gmail API
- `google-auth-oauthlib` - OAuth authentication
- `requests` - HTTP for Ollama
- `rich` - Beautiful terminal output
- `pyyaml` - Configuration files
- `tenacity` - Retry logic

## Step 2: Set Up Google Cloud Project & OAuth Credentials

### 2.1 Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **"Select a project"** → **"New Project"**
3. Enter project name: `   (or any name)
4. Click **"Create"**

### 2.2 Enable Gmail API

1. In your project, go to **"APIs & Services"** → **"Library"**
2. Search for **"Gmail API"**
3. Click on it and click **"Enable"**

### 2.3 Configure OAuth Consent Screen

1. Go to **"APIs & Services"** → **"OAuth consent screen"**
2. Select **"External"** (unless you have a Google Workspace)
3. Click **"Create"**
4. Fill in required fields:
   - **App name:** `Gmail Triage`
   - **User support email:** Your email
   - **Developer contact:** Your email
5. Click **"Save and Continue"**
6. On **"Scopes"** page, click **"Add or Remove Scopes"**
7. Search for `gmail.modify` and check it
   - Or manually add: `https://www.googleapis.com/auth/gmail.modify`
8. Click **"Save and Continue"**
9. On **"Test users"** page, add your Gmail address
10. Click **"Save and Continue"**

### 2.4 Create OAuth 2.0 Credentials

1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"+ Create Credentials"** → **"OAuth client ID"**
3. Select **"Desktop app"** as application type
4. Name it: `Gmail Triage Desktop`
5. Click **"Create"**
6. Click **"Download JSON"** (the download icon)
7. **Important:** Rename the downloaded file to `credentials_personal.json`
8. Move it to your project directory: `c:\code\email\`

### 2.5 What the Credentials File Looks Like

Example [credentials_personal.json](credentials_personal.json.example):

```json
{
  "installed": {
    "client_id": "123456789012-abcdefg...apps.googleusercontent.com",
    "project_id": "gmail-triage-project",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_secret": "GOCSPX-AbCdEfGh...",
    "redirect_uris": ["http://localhost"]
  }
}
```

**Note:** The actual file from Google will have real values. Keep this file secret!

## Step 3: Set Up Ollama

### 3.1 Install Ollama (if not already installed)

**Windows:**
Download from [ollama.ai](https://ollama.ai)

**Mac:**
```bash
brew install ollama
```

**Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### 3.2 Start Ollama Service

```bash
ollama serve
```

Leave this running in the background.

### 3.3 Create Custom Gmail Triage Model

The project includes a [Modelfile](Modelfile) optimized for email categorization.

```bash
# In your project directory
ollama create gmail-triage -f Modelfile
```

This creates a model based on your installed model (default: gemma3:12b) with custom instructions for email triage.

**Alternative models to use:**
```bash
# If you don't have gemma3:12b, modify Modelfile to use:
# FROM llama3:latest
# FROM qwen2.5:14b
# FROM mistral:latest

# Then rebuild:
ollama create gmail-triage -f Modelfile
```

### 3.4 Test Ollama

```bash
ollama run gmail-triage "Categorize this email: Meeting at 2pm tomorrow. Please prepare slides."
```

Should return JSON with category, reason, summary, etc.

## Step 4: Configure the Application

### 4.1 Copy Configuration Template

```bash
cp config.yaml config.local.yaml
```

### 4.2 Edit config.local.yaml

Open [config.local.yaml](config.local.yaml) and customize:

```yaml
# Ollama settings - should work as-is if following this guide
ollama:
  model: "gmail-triage"
  url: "http://localhost:11434/api/generate"
  temperature: 0.2
  timeout: 90

# Gmail settings
gmail:
  scopes:
    - "https://www.googleapis.com/auth/gmail.modify"

  # Customize this query to match emails you want to process
  default_query: "newer_than:7d -in:chats -category:promotions -label:ai/processed"

  # Label names (will be created automatically)
  default_labels:
    to_hide: "ai/to_hide"
    to_read: "ai/to_read"
    to_answer: "ai/to_answer"
    error: "ai/error"
    processed: "ai/processed"

# Runtime settings
runtime:
  dry_run: true  # Start with true to test without making changes
  max_emails_per_account: 10  # Start small
  rate_limit_delay: 0.2
  log_level: "INFO"
  log_file: "gmail_triage.log"

# Your account(s)
accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials_personal.json"  # The file you downloaded
    token_file: "token_personal.json"  # Will be created automatically
```

**Understanding the Gmail query:**
- `newer_than:7d` - Only emails from last 7 days
- `-in:chats` - Exclude chat messages
- `-category:promotions` - Exclude promotions (already categorized by Gmail)
- `-label:ai/processed` - Exclude already-processed emails

**Customize for your needs:**
```yaml
# Example: Work emails only from last 2 days
default_query: "newer_than:2d -in:chats from:@company.com"

# Example: Important unread only
default_query: "is:unread is:important -in:chats"
```

## Step 5: First Run (Dry Run)

With `dry_run: true`, the script will analyze emails but **not** apply any labels.

```bash
python gmail_triage.py
```

### What happens on first run:

1. **Browser opens** for Google OAuth
2. **Sign in** with your Gmail account
3. **Grant permissions** (allow Gmail modify access)
4. **Token saved** automatically to `token_personal.json`
5. **Script runs** and shows what it would do

### Example Output:

```
🚀 Starting Gmail Triage
📋 Config file: config.local.yaml
🤖 Ollama model: gmail-triage
⚙️  Dry run mode: ON (no changes will be made)

[personal] 🔐 Starting authentication...
[personal] 🌐 Starting OAuth flow (browser will open)...
[Browser opens for Google sign-in]
[personal] ✅ Authenticated successfully

[personal] 🏷️  Checking Gmail labels...
[personal] 🔸 DRY-RUN: Would create label 'ai/to_hide'
[personal] 🔸 DRY-RUN: Would create label 'ai/to_read'
[personal] 🔸 DRY-RUN: Would create label 'ai/to_answer'
[personal] 🔸 DRY-RUN: Would create label 'ai/error'
[personal] 🔸 DRY-RUN: Would create label 'ai/processed'

[personal] 🔍 Searching emails...
[personal] 📬 Found 10 email(s) to process

[personal] [1/10] 📨 Processing: 'Meeting Tomorrow' from boss@company.com
[personal] [1/10] ✉️  Category: ANSWER | Importance: 2
```

### What the Token File Looks Like

After first authentication, [token_personal.json](token_personal.json.example) is created automatically:

```json
{
  "token": "ya29.a0AfB_by...",
  "refresh_token": "1//0gABCDEF...",
  "token_uri": "https://oauth2.googleapis.com/token",
  "client_id": "123456789012-...",
  "client_secret": "GOCSPX-...",
  "scopes": ["https://www.googleapis.com/auth/gmail.modify"],
  "expiry": "2025-01-15T15:23:45.123456Z"
}
```

**Keep this file secret!** It contains your access token.

## Step 6: Review Results

Check the output:
- Are emails categorized correctly?
- Are the labels appropriate?
- Any errors?

Check the log file:
```bash
cat gmail_triage.log
```

## Step 7: Run for Real

Once satisfied with dry-run results:

1. Edit [config.local.yaml](config.local.yaml):
   ```yaml
   runtime:
     dry_run: false  # Change to false
   ```

2. Run again:
   ```bash
   python gmail_triage.py
   ```

Now emails will be labeled in Gmail!

## Step 8: Verify in Gmail

Go to Gmail and check:
- New labels created under "ai/" prefix
- Emails are labeled correctly
- Check a few emails manually to verify categorization

## Step 9: Add More Accounts (Optional)

To manage multiple Gmail accounts:

1. **Get credentials** for each account (repeat Step 2 or use same credentials)
2. **Add to config:**

```yaml
accounts:
  - name: "personal"
    enabled: true
    credentials_file: "credentials_personal.json"
    token_file: "token_personal.json"

  - name: "work"
    enabled: true
    credentials_file: "credentials_work.json"  # Or reuse personal
    token_file: "token_work.json"  # Must be unique!
    query: "newer_than:2d -in:chats"
    labels:
      to_hide: "work/hide"
      to_read: "work/read"
      to_answer: "work/answer"
      error: "work/error"
      processed: "work/processed"
```

3. **Authenticate each account:**
   - First run will open browser for each new account
   - Sign in with the corresponding Gmail account

## Step 10: Automate (Optional)

### Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., every 2 hours)
4. Action: Start a program
   - Program: `python`
   - Arguments: `gmail_triage.py`
   - Start in: `c:\code\email`

### Linux/Mac Cron

```bash
crontab -e
```

Add:
```cron
# Run every 2 hours
0 */2 * * * cd /path/to/email && /usr/bin/python3 gmail_triage.py >> cron.log 2>&1
```

## Troubleshooting

### "Credentials file not found"
- Make sure you downloaded the JSON from Google Cloud Console
- Rename it exactly to `credentials_personal.json`
- Place it in the project directory

**Recovery options:**
```bash
# Option 1: Use existing credentials file
ivai-gmail setup personal myemail@gmail.com --credentials /path/to/credentials.json

# Option 2: Interactive recovery
ivai-gmail verify

# Option 3: Full setup (if you need new credentials)
ivai-gmail setup personal myemail@gmail.com
```

### "Ollama connection failed"
- Make sure `ollama serve` is running
- Test with: `ollama list`
- Check URL in config: `http://localhost:11434/api/generate`

### "No emails found"
- Your query might be too restrictive
- Test the query in Gmail search bar first
- Try: `newer_than:1d -in:chats` to be more permissive

### OAuth browser doesn't open
- Try running from a terminal that has GUI access
- Check firewall settings for localhost connections

### "Access blocked: has not completed Google verification process" (Error 403)
This error occurs when your OAuth app is in "Testing" mode and the user isn't added as a test user.

**Quick Fix - Add Test User:**
1. Go to [Google Cloud Console - OAuth consent screen](https://console.cloud.google.com/apis/credentials/consent)
2. Select your project
3. Scroll down to **"Test users"** section
4. Click **"+ ADD USERS"**
5. Add the Gmail address (e.g., `Fitzpaul.Reid@gmail.com`)
6. Click **"ADD"** or **"SAVE"**
7. Wait 1-2 minutes for changes to propagate
8. Try authenticating again

**Alternative - Use Internal App (Google Workspace only):**
If you have Google Workspace, you can set "User Type" to "Internal" to skip verification:
1. Go to OAuth consent screen
2. Click **"Edit App"**
3. Change "User Type" to **"Internal"** (requires Google Workspace)
4. Click **"SAVE AND CONTINUE"**

**Important Notes:**
- In Testing mode, only added test users can authenticate
- You can add up to 100 test users
- For production use, you need to publish the app (requires verification)
- Each email address added is a test user for the OAuth app, not per-account in the config

**Recovery after adding test user:**
```bash
# Delete old token and re-authenticate
rm token_per-fr.json
ivai-gmail run --account per-fr
```

### "Access denied" or scope errors
- Make sure you added `gmail.modify` scope in OAuth consent screen
- Delete `token_personal.json` and re-authenticate

### Wrong categorization
- Try a different Ollama model
- Adjust temperature in config (lower = more consistent)
- Edit the `SYSTEM_PROMPT` in gmail_triage.py for custom logic

## Security Best Practices

1. **Never commit credentials:**
   - `credentials_*.json` - OAuth credentials
   - `token_*.json` - Access tokens
   - `config.local.yaml` - May contain sensitive info

2. **The .gitignore already excludes these files**

3. **Permissions:**
   - The app only requests `gmail.modify` scope
   - Cannot delete emails
   - Cannot access other Google services

4. **Local processing:**
   - All email analysis happens locally via Ollama
   - No email content sent to external services

## Files Reference

| File | Purpose | Needs Edit | Secret |
|------|---------|------------|--------|
| `gmail_triage.py` | Main script | No | No |
| `config.yaml` | Template config | No | No |
| `config.local.yaml` | Your config | **Yes** | Maybe |
| `credentials_*.json` | OAuth credentials | No | **Yes** |
| `token_*.json` | Access tokens | No | **Yes** |
| `Modelfile` | Ollama model def | Optional | No |
| `requirements.txt` | Python deps | No | No |
| `gmail_triage.log` | Log output | No | No |
| `.gitignore` | Git exclusions | No | No |

## Next Steps

- Adjust the Gmail query to match your needs
- Customize label names
- Try different Ollama models
- Set up automation
- Add more accounts

Enjoy automated email triage! 🎉