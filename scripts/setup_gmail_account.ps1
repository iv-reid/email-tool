# Gmail Triage - Gmail API Setup Script with Account Switching
# This script helps set up Gmail API access for multiple Gmail accounts
# Features:
# - Google Cloud CLI account switching
# - Automated project creation
# - Gmail API enabling
# - OAuth consent screen configuration
# - OAuth credential creation and download

param(
    [string]$AccountName = "",
    [string]$GmailAddress = "",
    [switch]$ListAccounts,
    [switch]$Help
)

# Color functions for better output
function Write-Success { Write-Host $args -ForegroundColor Green }
function Write-Info { Write-Host $args -ForegroundColor Cyan }
function Write-Warning { Write-Host $args -ForegroundColor Yellow }
function Write-Error { Write-Host $args -ForegroundColor Red }
function Write-Step { Write-Host "`n==>" $args -ForegroundColor Magenta }

function Show-Help {
    Write-Host @"

Gmail Triage - Gmail API Setup Script
======================================

This script automates the setup of Gmail API access for your accounts.

USAGE:
    .\setup_gmail_account.ps1 -AccountName <name> -GmailAddress <email>
    .\setup_gmail_account.ps1 -ListAccounts
    .\setup_gmail_account.ps1 -Help

OPTIONS:
    -AccountName <name>     Name for this account (e.g., "personal", "work")
    -GmailAddress <email>   Gmail address to configure
    -ListAccounts           List all configured gcloud accounts
    -Help                   Show this help message

EXAMPLES:
    # Setup personal Gmail account
    .\setup_gmail_account.ps1 -AccountName personal -GmailAddress myemail@gmail.com

    # Setup work Gmail account
    .\setup_gmail_account.ps1 -AccountName work -GmailAddress work@company.com

    # List all Google Cloud accounts
    .\setup_gmail_account.ps1 -ListAccounts

WHAT THIS SCRIPT DOES:
    1. Checks if gcloud CLI is installed
    2. Lists available gcloud accounts or prompts to add one
    3. Switches to the correct Google account
    4. Creates a new Google Cloud project
    5. Enables Gmail API
    6. Configures OAuth consent screen
    7. Creates OAuth 2.0 credentials
    8. Downloads credentials JSON file
    9. Saves with proper naming (credentials_<accountname>.json)

PREREQUISITES:
    - Google Cloud CLI (gcloud) installed
    - A Google/Gmail account
    - Modern web browser for OAuth flow

"@ -ForegroundColor White
}

function Test-GcloudInstalled {
    Write-Step "Checking for Google Cloud CLI..."

    try {
        $version = gcloud --version 2>&1 | Select-String "Google Cloud SDK" | Out-String
        if ($version) {
            Write-Success "✓ Google Cloud CLI is installed"
            Write-Info "  $($version.Trim())"
            return $true
        }
    }
    catch {
        Write-Error "✗ Google Cloud CLI is not installed"
        Write-Host ""
        Write-Warning "Please install Google Cloud CLI first:"
        Write-Host "  * Download from: https://cloud.google.com/sdk/docs/install" -ForegroundColor Yellow
        Write-Host "  * Run the installer" -ForegroundColor Yellow
        Write-Host "  * Restart this PowerShell session" -ForegroundColor Yellow
        Write-Host "  * Run this script again" -ForegroundColor Yellow
        Write-Host ""
        return $false
    }
}

function Get-GcloudAccounts {
    Write-Step "Getting configured gcloud accounts..."

    $accounts = gcloud auth list --format="value(account)" 2>&1

    if ($LASTEXITCODE -ne 0) {
        Write-Warning "No accounts configured in gcloud"
        return @()
    }

    $accountList = $accounts | Where-Object { $_ -and $_.Trim() } | ForEach-Object { $_.Trim() }
    return $accountList
}

function Show-GcloudAccounts {
    Write-Info "`nConfigured Google Cloud Accounts:"
    gcloud auth list --format="table(account,status)"
}

function Add-GcloudAccount {
    param([string]$Email)

    Write-Step "Adding new Google account to gcloud..."
    Write-Info "A browser window will open for authentication..."
    Write-Info "Please sign in with: $Email"

    Start-Sleep -Seconds 2

    gcloud auth login $Email

    if ($LASTEXITCODE -eq 0) {
        Write-Success "✓ Successfully authenticated $Email"
        return $true
    }
    else {
        Write-Error "✗ Failed to authenticate"
        return $false
    }
}

function Switch-GcloudAccount {
    param([string]$Email)

    Write-Step "Switching to Google account: $Email"

    gcloud config set account $Email

    if ($LASTEXITCODE -eq 0) {
        Write-Success "✓ Switched to $Email"
        return $true
    }
    else {
        Write-Error "✗ Failed to switch account"
        return $false
    }
}

function New-GcloudProject {
    param(
        [string]$ProjectId,
        [string]$ProjectName
    )

    Write-Step "Creating Google Cloud project..."
    Write-Info "  Project ID: $ProjectId"
    Write-Info "  Project Name: $ProjectName"

    gcloud projects create $ProjectId --name="$ProjectName"

    if ($LASTEXITCODE -eq 0) {
        Write-Success "✓ Project created successfully"

        # Set as active project
        gcloud config set project $ProjectId
        Write-Success "✓ Set as active project"

        return $true
    }
    else {
        Write-Warning "Project may already exist. Setting as active project..."
        gcloud config set project $ProjectId
        return $true
    }
}

function Enable-GmailAPI {
    param([string]$ProjectId)

    Write-Step "Enabling Gmail API..."

    gcloud services enable gmail.googleapis.com --project=$ProjectId

    if ($LASTEXITCODE -eq 0) {
        Write-Success "✓ Gmail API enabled"
        return $true
    }
    else {
        Write-Error "✗ Failed to enable Gmail API"
        return $false
    }
}

function New-OAuthConsent {
    param([string]$ProjectId)

    Write-Step "Configuring OAuth consent screen..."
    Write-Info "Opening Google Cloud Console in browser..."

    $consentUrl = "https://console.cloud.google.com/apis/credentials/consent?project=$ProjectId"
    Start-Process $consentUrl

    Write-Host ""
    Write-Warning "MANUAL STEP REQUIRED:"
    Write-Host "=====================" -ForegroundColor Yellow
    Write-Host "A browser window has opened to configure the OAuth consent screen." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Please follow these steps:" -ForegroundColor Yellow
    Write-Host "  * Select 'External' user type (unless you have Google Workspace)" -ForegroundColor Cyan
    Write-Host "  * Click 'Create'" -ForegroundColor Cyan
    Write-Host "  * Fill in the required fields:" -ForegroundColor Cyan
    Write-Host "      App name: Gmail Triage" -ForegroundColor White
    Write-Host "      User support email: (select your email)" -ForegroundColor White
    Write-Host "      Developer contact: (enter your email)" -ForegroundColor White
    Write-Host "  * Click 'Save and Continue'" -ForegroundColor Cyan
    Write-Host "  * On 'Scopes' page: Click 'Save and Continue'" -ForegroundColor Cyan
    Write-Host "  * On 'Test users' page: Click 'Save and Continue'" -ForegroundColor Cyan
    Write-Host "  * Review and click 'Back to Dashboard'" -ForegroundColor Cyan
    Write-Host ""

    Read-Host "Press Enter when you've completed the OAuth consent screen setup"
    Write-Success "✓ OAuth consent screen configured"
}

function New-OAuthCredentials {
    param(
        [string]$ProjectId,
        [string]$AccountName
    )

    Write-Step "Creating OAuth 2.0 credentials..."
    Write-Info "Opening credentials page in browser..."

    $credsUrl = "https://console.cloud.google.com/apis/credentials?project=$ProjectId"
    Start-Process $credsUrl

    Write-Host ""
    Write-Warning "MANUAL STEP REQUIRED:"
    Write-Host "=====================" -ForegroundColor Yellow
    Write-Host "A browser window has opened to create OAuth credentials." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Please follow these steps:" -ForegroundColor Yellow
    Write-Host "  * Click 'Create Credentials' at the top" -ForegroundColor Cyan
    Write-Host "  * Select 'OAuth client ID'" -ForegroundColor Cyan
    Write-Host "  * Application type: Select 'Desktop app'" -ForegroundColor Cyan
    Write-Host "  * Name: Enter 'Gmail Triage - $AccountName'" -ForegroundColor Cyan
    Write-Host "  * Click 'Create'" -ForegroundColor Cyan
    Write-Host "  * A dialog will appear - click 'OK'" -ForegroundColor Cyan
    Write-Host "  * Find your newly created credential in the list" -ForegroundColor Cyan
    Write-Host "  * Click the download icon on the right side" -ForegroundColor Cyan
    Write-Host "  * The JSON file will download" -ForegroundColor Cyan
    Write-Host ""

    Read-Host "Press Enter after you've downloaded the credentials JSON file"

    Write-Info "`nPlease locate the downloaded JSON file and enter its path:"
    Write-Info "(It's usually in your Downloads folder with a name like 'client_secret_*.json')"

    $sourcePath = Read-Host "Enter the full path to the downloaded JSON file"

    if (-not (Test-Path $sourcePath)) {
        Write-Error "✗ File not found: $sourcePath"
        return $false
    }

    $destPath = "credentials_$AccountName.json"
    Copy-Item -Path $sourcePath -Destination $destPath -Force

    Write-Success "✓ Credentials saved as: $destPath"
    return $destPath
}

function Show-NextSteps {
    param(
        [string]$AccountName,
        [string]$CredentialsFile
    )

    Write-Step "Setup Complete!"

    Write-Success "✓ Gmail API access configured for account: $AccountName"
    Write-Success "✓ Credentials saved: $CredentialsFile"
    Write-Host ""
    Write-Host "NEXT STEPS:" -ForegroundColor Green
    Write-Host "===========" -ForegroundColor Green
    Write-Host ""
    Write-Host "Step 1 - Update your config.local.yaml:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   accounts:" -ForegroundColor White
    Write-Host "     - name: '$AccountName'" -ForegroundColor White
    Write-Host "       enabled: true" -ForegroundColor White
    Write-Host "       credentials_file: '$CredentialsFile'" -ForegroundColor White
    Write-Host "       token_file: 'token_$AccountName.json'" -ForegroundColor White
    Write-Host "       custom_tags:" -ForegroundColor White
    Write-Host "         - 'reviewed'" -ForegroundColor White
    Write-Host "         - '2025'" -ForegroundColor White
    Write-Host ""
    Write-Host "Step 2 - Run Gmail Triage:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   python gmail_triage_cli.py" -ForegroundColor White
    Write-Host ""
    Write-Host "   (On first run, a browser will open for OAuth authorization)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Step 3 - To set up another account:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   .\setup_gmail_account.ps1 -AccountName work -GmailAddress work@company.com" -ForegroundColor White
    Write-Host ""
}

# Main script execution
function Main {
    Write-Host @"

╔═══════════════════════════════════════════════╗
║  Gmail Triage - Gmail API Setup Script       ║
║  Automated OAuth Configuration                ║
╚═══════════════════════════════════════════════╝

"@ -ForegroundColor Cyan

    if ($Help) {
        Show-Help
        return
    }

    if ($ListAccounts) {
        Show-GcloudAccounts
        return
    }

    # Check for required parameters
    if (-not $AccountName -or -not $GmailAddress) {
        Write-Error "Error: Both -AccountName and -GmailAddress are required"
        Write-Info "Run with -Help for usage information"
        return
    }

    # Validate email format
    if ($GmailAddress -notmatch '^[\w\.-]+@[\w\.-]+\.\w+$') {
        Write-Error "Error: Invalid email format: $GmailAddress"
        return
    }

    # Step 1: Check gcloud installation
    if (-not (Test-GcloudInstalled)) {
        return
    }

    # Step 2: Get configured accounts
    $existingAccounts = Get-GcloudAccounts

    if ($existingAccounts.Count -eq 0) {
        Write-Info "No Google accounts configured in gcloud"
        if (-not (Add-GcloudAccount -Email $GmailAddress)) {
            return
        }
    }
    else {
        Write-Info "`nConfigured accounts:"
        for ($i = 0; $i -lt $existingAccounts.Count; $i++) {
            Write-Info "  [$($i + 1)] $($existingAccounts[$i])"
        }

        if ($existingAccounts -contains $GmailAddress) {
            Write-Info "`nAccount $GmailAddress is already configured"
            if (-not (Switch-GcloudAccount -Email $GmailAddress)) {
                return
            }
        }
        else {
            Write-Warning "`n$GmailAddress is not configured in gcloud"
            $addNew = Read-Host "Add this account to gcloud? (y/n)"
            if ($addNew -eq 'y') {
                if (-not (Add-GcloudAccount -Email $GmailAddress)) {
                    return
                }
            }
            else {
                return
            }
        }
    }

    # Step 3: Create project
    $timestamp = Get-Date -Format "yyyyMMddHHmmss"
    $projectId = "gmail-triage-$AccountName-$timestamp"
    $projectName = "Gmail Triage - $AccountName"

    if (-not (New-GcloudProject -ProjectId $projectId -ProjectName $projectName)) {
        Write-Error "Failed to create project. Exiting."
        return
    }

    # Step 4: Enable Gmail API
    if (-not (Enable-GmailAPI -ProjectId $projectId)) {
        Write-Error "Failed to enable Gmail API. Exiting."
        return
    }

    # Step 5: Configure OAuth consent screen
    New-OAuthConsent -ProjectId $projectId

    # Step 6: Create and download OAuth credentials
    $credentialsFile = New-OAuthCredentials -ProjectId $projectId -AccountName $AccountName

    if (-not $credentialsFile) {
        Write-Error "Failed to save credentials. Exiting."
        return
    }

    # Step 7: Show next steps
    Show-NextSteps -AccountName $AccountName -CredentialsFile $credentialsFile
}

# Run main function
Main
