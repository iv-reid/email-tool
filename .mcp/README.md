# MCP Configuration for Gmail Triage

This folder contains example MCP (Model Context Protocol) configuration files for integrating Gmail Triage with AI agents like Claude Desktop.

## Files

### `config.example.json`
Generic MCP server configuration. Use this as a template for any MCP-compatible client.

### `claude_desktop_config.json`
Specific configuration for Claude Desktop integration.

## Setup Instructions

### For Claude Desktop (Windows)

1. **Find your Claude Desktop config file**:
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **Update the file** (create if it doesn't exist):
   - Replace `YourUser` with your Windows username
   - Replace `C:\\path\\to\\your\\config.yaml` with the full path to your Gmail Triage config.yaml
   - Example path: `C:\\Users\\John\\code\\email\\config.yaml`

3. **Full config example**:
   ```json
   {
     "mcpServers": {
       "ivai-gmail": {
         "command": "C:\\Users\\John\\AppData\\Local\\Programs\\Python\\Python311\\Scripts\\ivai-gmail-mcp.exe",
         "args": [],
         "env": {
           "CONFIG_PATH": "C:\\Users\\John\\code\\email\\config.yaml"
         }
       }
     }
   }
   ```

4. **Restart Claude Desktop**

5. **Test the integration**:
   - Ask Claude: "What MCP servers are available?"
   - Ask Claude: "List my Gmail accounts"
   - Ask Claude: "Triage my personal email"

### For Claude Desktop (macOS/Linux)

1. **Find your Claude Desktop config file**:
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Linux: `~/.config/Claude/claude_desktop_config.json`

2. **Update the file**:
   ```json
   {
     "mcpServers": {
       "ivai-gmail": {
         "command": "/usr/local/bin/ivai-gmail-mcp",
         "args": [],
         "env": {
           "CONFIG_PATH": "/path/to/your/config.yaml"
         }
       }
     }
   }
   ```

3. **Find the correct command path**:
   ```bash
   which ivai-gmail-mcp
   ```

### For Generic MCP Clients

Use the `config.example.json` template and adapt it to your client's configuration format.

## Available MCP Tools

Once configured, AI agents can use these tools:

### Core Tools
- **`list_accounts`** - List all configured Gmail accounts
- **`triage_emails`** - Triage emails with statistics
- **`triage_emails_stream`** - Triage with real-time progress
- **`search_emails`** - Search Gmail with query syntax

### Advanced Tools
- **`get_account_stats`** - Get email statistics
- **`verify_setup`** - Verify API credentials
- **`create_label`** - Create Gmail labels

### Resources
- **`ivai-gmail://status`** - Server status
- **`ivai-gmail://config`** - Configuration info
- **`ivai-gmail://categories`** - Email categories

## Example Agent Interactions

```
User: "Check my personal Gmail"
Claude → list_accounts()
Claude → get_account_stats(account="personal")

User: "Triage my work emails"
Claude → triage_emails(account="work", max_emails=50, dry_run=false)

User: "Find important emails in personal"
Claude → search_emails(account="personal", query="is:important is:unread")
```

## Troubleshooting

### "MCP server not found"
- Check that the `command` path is correct
- Run `where ivai-gmail-mcp` (Windows) or `which ivai-gmail-mcp` (macOS/Linux)
- Make sure you installed ivai-gmail: `pip install -e .`

### "Config file not found"
- Check the `CONFIG_PATH` environment variable
- Use absolute paths, not relative paths
- Escape backslashes on Windows: `C:\\path\\to\\config.yaml`

### "Permission denied"
- On macOS/Linux, make the script executable:
  ```bash
  chmod +x $(which ivai-gmail-mcp)
  ```

### "Import errors"
- Reinstall dependencies:
  ```bash
  pip install -e .
  ```

## Security Notes

- The MCP server runs locally using stdio transport
- No network ports are opened
- Credentials are never exposed through MCP resources
- All operations are logged in `logs/gmail_triage.log`

## Rate Limiting

The MCP server has built-in rate limiting to protect Gmail API quotas:

- `triage_emails`: 5 requests/minute
- `search_emails`: 20 requests/minute
- `list_accounts`: 60 requests/minute
- `get_account_stats`: 10 requests/minute
- `verify_setup`: 10 requests/minute
- `create_label`: 10 requests/minute

If you hit a rate limit, the agent will receive an error and can retry after waiting.

## Monitoring

For development and debugging, you can run the MCP server with TUI monitoring:

```bash
ivai-gmail-mcp-monitor
```

This shows real-time MCP calls, progress, and statistics in the terminal.

## Support

For issues or questions:
- Check the main [README.md](../README.md)
- Review [MCP_INTEGRATION.md](../MCP_INTEGRATION.md) for detailed documentation
- See [MCP_IMPLEMENTATION_TASKS.md](../MCP_IMPLEMENTATION_TASKS.md) for implementation details
