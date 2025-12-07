"""Command-line interface for Gmail Triage"""

import sys
import time
import argparse
from rich.console import Console

from .config import Config
from .gmail_client import GmailAccount
from .ollama_client import OllamaClient
from .triage import triage_account
from .display import display_results
from .logging_utils import setup_logging
from .interactive_cli import InteractiveCLI


def main():
    """Main entry point"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Gmail Triage - AI-powered email categorization',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  gmail-triage                    # Interactive mode (default)
  gmail-triage --no-interactive   # Non-interactive mode with all accounts
  gmail-triage --full-scan        # Process ALL emails (first run)
  gmail-triage --dry-run          # Preview changes without applying labels
  gmail-triage --config custom.yaml  # Use custom config file
        """
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        default=True,
        help='Use interactive mode (default)'
    )
    parser.add_argument(
        '--no-interactive',
        dest='interactive',
        action='store_false',
        help='Disable interactive mode'
    )
    parser.add_argument(
        '--full-scan',
        action='store_true',
        help='Process ALL emails, not just recent ones (useful for first run)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview changes without actually applying labels'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to config file (default: config.yaml)'
    )
    parser.add_argument(
        '--max-emails',
        type=int,
        help='Maximum emails to process per account (overrides config)'
    )
    parser.add_argument(
        '--accounts',
        type=str,
        nargs='+',
        help='Specific account names to process (space-separated)'
    )

    args = parser.parse_args()

    console = Console()

    try:
        # Load config
        config = Config(args.config)

        # Interactive mode
        if args.interactive:
            interactive_cli = InteractiveCLI(config, console)
            user_choices = interactive_cli.run()

            if not user_choices:
                return 0  # User cancelled

            # Apply interactive selections
            selected_accounts = user_choices['accounts']
            if user_choices['dry_run']:
                config._dry_run_override = True
            if user_choices['full_scan']:
                config._full_scan_override = True
            if user_choices['max_emails']:
                config._max_emails_override = user_choices['max_emails']

        else:
            # Non-interactive mode - use CLI arguments
            selected_accounts = args.accounts if args.accounts else None

            # Override config with CLI arguments
            if args.dry_run:
                config._dry_run_override = True
            if args.full_scan:
                config._full_scan_override = True
            if args.max_emails:
                config._max_emails_override = args.max_emails

        logger = setup_logging(config)

        logger.info("Starting Gmail Triage")
        logger.info(f"Config file: {config.config_path}")
        logger.info(f"Ollama model: {config.ollama_model}")
        logger.info(f"Ollama URL: {config.ollama_url}")
        logger.info(f"Dry run mode: {'ON (no changes will be made)' if config.dry_run else 'OFF (emails will be labeled)'}")
        logger.info(f"Full scan mode: {'ON (processing ALL emails)' if config.full_scan else 'OFF (recent emails only)'}")
        logger.info(f"Max emails per account: {config.max_emails_per_account}")
        logger.info(f"Log level: {config.log_level}")
        logger.info(f"Log file: {config.log_file}")

        # Initialize Ollama client
        logger.info(f"\nInitializing Ollama client...")
        ollama = OllamaClient(config, logger)
        logger.info(f"Ollama client ready")

        # Process each account
        all_results = []
        accounts = config.get_accounts(filter_names=selected_accounts)

        if not accounts:
            logger.error("No matching accounts found in config")
            console.print("[red]No matching accounts found in config[/red]")
            return 1

        logger.info(f"\nProcessing {len(accounts)} account(s)")
        for acc in accounts:
            logger.info(f"   - {acc['name']}")

        start_time = time.time()

        for account_config in accounts:
            try:
                account = GmailAccount(config, account_config, logger)
                results = triage_account(account, ollama, config, logger)
                all_results.extend(results)
            except Exception as e:
                logger.error(f"Failed to process account '{account_config['name']}': {e}")
                logger.exception("Full traceback:")
                continue

        elapsed = time.time() - start_time

        # Display results
        logger.info(f"\n{'═' * 80}")
        logger.info(f"FINAL SUMMARY")
        logger.info(f"{'═' * 80}")
        display_results(all_results, console, config)

        logger.info(f"\nTotal time: {elapsed:.1f} seconds")
        logger.info(f"Gmail Triage completed successfully")
        logger.info(f"{'═' * 80}\n")
        return 0

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        logger.warning("Interrupted by user")
        return 130
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/red]")
        logger.exception("Fatal error:")
        return 1


if __name__ == '__main__':
    sys.exit(main())
