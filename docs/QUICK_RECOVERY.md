# Quick OAuth Recovery Guide

## Error 403: Access blocked - verification process

You're seeing this error because your OAuth app is in "Testing" mode and needs the Gmail address added as a test user.

### Fix in 2 Minutes:

**1. Add Test User:**
- Open: https://console.cloud.google.com/apis/credentials/consent
- Select your project (e.g., "gmail-triage-per-fr")
- Scroll to **"Test users"** section
- Click **"+ ADD USERS"**
- Add: `Fitzpaul.Reid@gmail.com`
- Click **"SAVE"**
- Wait 1-2 minutes

**2. Re-authenticate:**
```bash
# Delete old token for per-fr account
rm token_per-fr.json

# Run triage to trigger new OAuth flow
ivai-gmail run --account per-fr
```

### Understanding the Error

**What's happening:**
- Your Google Cloud project has OAuth consent screen in "Testing" mode
- In Testing mode, only explicitly added users can authenticate
- The error means `Fitzpaul.Reid@gmail.com` is not in the test user list

**Test User vs Config Account:**
- **Test User** = Gmail address added in Google Cloud Console (for OAuth)
- **Account Name** = Label in your config.yaml (e.g., "per-fr", "personal")
- These are independent! You need to add the actual Gmail address as a test user

### Multiple Accounts?

If you have multiple Gmail accounts (personal, work, etc.), you need to:

1. **Add all Gmail addresses** to Test Users in Google Cloud
2. Each account uses the **same OAuth app** (credentials file)
3. Different token files for each (`token_personal.json`, `token_per-fr.json`)

### Alternative: Use Internal App (Google Workspace Only)

If you have Google Workspace:
1. Go to OAuth consent screen
2. Change "User Type" to **"Internal"**
3. All users in your organization can authenticate
4. No test user list needed

### Need More Help?

- See [SETUP_GUIDE.md](../SETUP_GUIDE.md) for full setup instructions
- Run `ivai-gmail verify` to check your configuration
- Check logs: `cat gmail_triage.log | grep -i oauth`
