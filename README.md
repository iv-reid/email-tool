# Email Tool

AI-powered Gmail triage and automation using local LLMs via Ollama.

## Features

- AI-Powered Categorization using Ollama LLMs
- Multi-Account Support for Gmail
- Automatic Labeling based on AI categorization
- Privacy-First - runs completely locally
- MCP Server Integration for AI agents
- Modern CLI built with Typer

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Setup OAuth credentials
email-tool setup

# Run triage
email-tool run --account personal
```

## MCP Integration

The tool exposes 7 MCP tools for AI agent integration:
- `list_accounts` - List configured accounts
- `get_account_stats` - Get email statistics
- `triage_emails` - Run AI-powered triage
- And more...

## Architecture

Uses Hexagonal Architecture with Ports & Adapters pattern for clean separation of concerns.

## License

MIT License
