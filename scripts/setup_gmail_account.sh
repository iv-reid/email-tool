#!/bin/bash

# Gmail Triage - Gmail API Setup Script with Account Switching
# This script helps set up Gmail API access for multiple Gmail accounts
# Features:
# - Google Cloud CLI account switching
# - Automated project creation
# - Gmail API enabling
# - OAuth consent screen configuration
# - OAuth credential creation and download

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Helper functions
function print_success() { echo -e "${GREEN}$1${NC}"; }
function print_info() { echo -e "${CYAN}$1${NC}"; }
function print_warning() { echo -e "${YELLOW}$1${NC}"; }
function print_error() { echo -e "${RED}$1${NC}"; }
function print_step() { echo -e "\n${MAGENTA}==> $1${NC}"; }

function show_help() {
    cat <<EOF

Gmail Triage - Gmail API Setup Script
======================================

This script automates the setup of Gmail API access for your accounts.

USAGE:
    ./setup_gmail_account.sh -n <name> -e <email>
    ./setup_gmail_account.sh -l
    ./setup_gmail_account.sh -h

OPTIONS:
    -n <name>    Account name (e.g., "personal", "work")
    -e <email>   Gmail address to configure
    -l           List all configured gcloud accounts
    -h           Show this help message

EXAMPLES:
    # Setup personal Gmail account
    ./setup_gmail_account.sh -n personal -e myemail@gmail.com

    # Setup work Gmail account
    ./setup_gmail_account.sh -n work -e work@company.com

    # List all Google Cloud accounts
    ./setup_gmail_account.sh -l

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

EOF
}

function check_gcloud_installed() {
    print_step "Checking for Google Cloud CLI..."

    if command -v gcloud &> /dev/null; then
        local version=$(gcloud --version | head -n 1)
        print_success "✓ Google Cloud CLI is installed"
        print_info "  $version"
        return 0
    else
        print_error "✗ Google Cloud CLI is not installed"
        print_warning "
Please install Google Cloud CLI first:
1. Visit: https://cloud.google.com/sdk/docs/install
2. Follow installation instructions for your OS
3. Restart your terminal
4. Run this script again
"
        return 1
    fi
}

function get_gcloud_accounts() {
    gcloud auth list --format="value(account)" 2>/dev/null || echo ""
}

function show_gcloud_accounts() {
    print_info "\nConfigured Google Cloud Accounts:"
    gcloud auth list --format="table(account,status)" 2>/dev/null || echo "No accounts configured"
}

function add_gcloud_account() {
    local email="$1"

    print_step "Adding new Google account to gcloud..."
    print_info "A browser window will open for authentication..."
    print_info "Please sign in with: $email"

    sleep 2

    if gcloud auth login "$email"; then
        print_success "✓ Successfully authenticated $email"
        return 0
    else
        print_error "✗ Failed to authenticate"
        return 1
    fi
}

function switch_gcloud_account() {
    local email="$1"

    print_step "Switching to Google account: $email"

    if gcloud config set account "$email"; then
        print_success "✓ Switched to $email"
        return 0
    else
        print_error "✗ Failed to switch account"
        return 1
    fi
}

function create_gcloud_project() {
    local project_id="$1"
    local project_name="$2"

    print_step "Creating Google Cloud project..."
    print_info "  Project ID: $project_id"
    print_info "  Project Name: $project_name"

    if gcloud projects create "$project_id" --name="$project_name" 2>/dev/null; then
        print_success "✓ Project created successfully"
    else
        print_warning "Project may already exist. Setting as active project..."
    fi

    # Set as active project
    if gcloud config set project "$project_id"; then
        print_success "✓ Set as active project"
        return 0
    else
        print_error "✗ Failed to set active project"
        return 1
    fi
}

function enable_gmail_api() {
    local project_id="$1"

    print_step "Enabling Gmail API..."

    if gcloud services enable gmail.googleapis.com --project="$project_id"; then
        print_success "✓ Gmail API enabled"
        return 0
    else
        print_error "✗ Failed to enable Gmail API"
        return 1
    fi
}

function configure_oauth_consent() {
    local project_id="$1"

    print_step "Configuring OAuth consent screen..."
    print_info "Opening Google Cloud Console in browser..."

    local consent_url="https://console.cloud.google.com/apis/credentials/consent?project=$project_id"

    # Try to open browser (works on most Linux/Mac systems)
    if command -v xdg-open &> /dev/null; then
        xdg-open "$consent_url" 2>/dev/null &
    elif command -v open &> /dev/null; then
        open "$consent_url" 2>/dev/null &
    else
        print_warning "Could not auto-open browser. Please open this URL manually:"
        print_info "$consent_url"
    fi

    print_warning "
MANUAL STEP REQUIRED:
=====================
A browser window should have opened to configure the OAuth consent screen.

Please follow these steps:
1. Select \"External\" user type (unless you have Google Workspace)
2. Click \"Create\"
3. Fill in the required fields:
   - App name: Gmail Triage
   - User support email: (select your email)
   - Developer contact: (enter your email)
4. Click \"Save and Continue\"
5. On \"Scopes\" page: Click \"Save and Continue\"
6. On \"Test users\" page: Click \"Save and Continue\"
7. Review and click \"Back to Dashboard\"
"

    read -p "Press Enter when you've completed the OAuth consent screen setup..."
    print_success "✓ OAuth consent screen configured"
}

function create_oauth_credentials() {
    local project_id="$1"
    local account_name="$2"

    print_step "Creating OAuth 2.0 credentials..."
    print_info "Opening credentials page in browser..."

    local creds_url="https://console.cloud.google.com/apis/credentials?project=$project_id"

    # Try to open browser
    if command -v xdg-open &> /dev/null; then
        xdg-open "$creds_url" 2>/dev/null &
    elif command -v open &> /dev/null; then
        open "$creds_url" 2>/dev/null &
    else
        print_warning "Could not auto-open browser. Please open this URL manually:"
        print_info "$creds_url"
    fi

    print_warning "
MANUAL STEP REQUIRED:
=====================
A browser window should have opened to create OAuth credentials.

Please follow these steps:
1. Click \"Create Credentials\" at the top
2. Select \"OAuth client ID\"
3. Application type: Select \"Desktop app\"
4. Name: Enter \"Gmail Triage - $account_name\"
5. Click \"Create\"
6. A dialog will appear - click \"OK\"
7. Find your newly created credential in the list
8. Click the download icon (⬇) on the right side
9. The JSON file will download
"

    read -p "Press Enter after you've downloaded the credentials JSON file..."

    print_info "\nPlease locate the downloaded JSON file and enter its path:"
    print_info "(It's usually in your Downloads folder with a name like 'client_secret_*.json')"

    read -p "Enter the full path to the downloaded JSON file: " source_path

    # Expand tilde to home directory
    source_path="${source_path/#\~/$HOME}"

    if [[ ! -f "$source_path" ]]; then
        print_error "✗ File not found: $source_path"
        return 1
    fi

    local dest_path="credentials_$account_name.json"
    cp "$source_path" "$dest_path"

    print_success "✓ Credentials saved as: $dest_path"
    echo "$dest_path"
}

function show_next_steps() {
    local account_name="$1"
    local credentials_file="$2"

    print_step "Setup Complete!"

    print_success "
✓ Gmail API access configured for account: $account_name
✓ Credentials saved: $credentials_file

NEXT STEPS:
===========

1. Update your config.local.yaml (or create it from config.yaml):

   accounts:
     - name: \"$account_name\"
       enabled: true
       credentials_file: \"$credentials_file\"
       token_file: \"token_$account_name.json\"
       custom_tags:
         - \"reviewed\"
         - \"2025\"

2. Run Gmail Triage:

   python gmail_triage_cli.py

   (On first run, a browser will open for OAuth authorization)

3. To set up another account:

   ./setup_gmail_account.sh -n work -e work@company.com
"
}

# Main script execution
function main() {
    echo -e "${CYAN}
╔═══════════════════════════════════════════════╗
║  Gmail Triage - Gmail API Setup Script       ║
║  Automated OAuth Configuration                ║
╚═══════════════════════════════════════════════╝
${NC}"

    local account_name=""
    local gmail_address=""
    local list_accounts=false

    # Parse command line arguments
    while getopts "n:e:lh" opt; do
        case $opt in
            n) account_name="$OPTARG" ;;
            e) gmail_address="$OPTARG" ;;
            l) list_accounts=true ;;
            h) show_help; exit 0 ;;
            *) show_help; exit 1 ;;
        esac
    done

    if $list_accounts; then
        show_gcloud_accounts
        exit 0
    fi

    # Check for required parameters
    if [[ -z "$account_name" ]] || [[ -z "$gmail_address" ]]; then
        print_error "Error: Both -n (account name) and -e (email) are required"
        print_info "Run with -h for usage information"
        exit 1
    fi

    # Validate email format
    if ! [[ "$gmail_address" =~ ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$ ]]; then
        print_error "Error: Invalid email format: $gmail_address"
        exit 1
    fi

    # Step 1: Check gcloud installation
    if ! check_gcloud_installed; then
        exit 1
    fi

    # Step 2: Get configured accounts
    local existing_accounts=$(get_gcloud_accounts)

    if [[ -z "$existing_accounts" ]]; then
        print_info "No Google accounts configured in gcloud"
        if ! add_gcloud_account "$gmail_address"; then
            exit 1
        fi
    else
        print_info "\nConfigured accounts:"
        local i=1
        while IFS= read -r account; do
            print_info "  [$i] $account"
            ((i++))
        done <<< "$existing_accounts"

        if echo "$existing_accounts" | grep -q "^$gmail_address$"; then
            print_info "\nAccount $gmail_address is already configured"
            if ! switch_gcloud_account "$gmail_address"; then
                exit 1
            fi
        else
            print_warning "\n$gmail_address is not configured in gcloud"
            read -p "Add this account to gcloud? (y/n): " add_new
            if [[ "$add_new" == "y" ]]; then
                if ! add_gcloud_account "$gmail_address"; then
                    exit 1
                fi
            else
                exit 1
            fi
        fi
    fi

    # Step 3: Create project
    local timestamp=$(date +%Y%m%d%H%M%S)
    local project_id="gmail-triage-$account_name-$timestamp"
    local project_name="Gmail Triage - $account_name"

    if ! create_gcloud_project "$project_id" "$project_name"; then
        print_error "Failed to create project. Exiting."
        exit 1
    fi

    # Step 4: Enable Gmail API
    if ! enable_gmail_api "$project_id"; then
        print_error "Failed to enable Gmail API. Exiting."
        exit 1
    fi

    # Step 5: Configure OAuth consent screen
    configure_oauth_consent "$project_id"

    # Step 6: Create and download OAuth credentials
    local credentials_file=$(create_oauth_credentials "$project_id" "$account_name")

    if [[ -z "$credentials_file" ]]; then
        print_error "Failed to save credentials. Exiting."
        exit 1
    fi

    # Step 7: Show next steps
    show_next_steps "$account_name" "$credentials_file"
}

# Run main function
main "$@"
