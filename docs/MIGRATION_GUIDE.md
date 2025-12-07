# Migration Guide

This guide helps you migrate from the old monolithic `gmail_triage.py` to the new modular structure.

## What Changed?

### Old Structure
```
ivai-gmail/
├── gmail_triage.py  (single 650+ line file)
├── config.yaml
├── config.local.yaml
├── credentials.json
└── requirements.txt
```

### New Structure
```
ivai-gmail/
├── src/gmail_triage/  (modular package)
│   ├── cli.py
│   ├── config.py
│   ├── gmail_client.py
│   ├── ollama_client.py
│   ├── triage.py
│   └── ...
├── gmail_triage_cli.py  (entry point)
├── config.local.yaml
└── ...
```

## Migration Steps

### 1. Backup Your Current Setup

```bash
# Backup your configuration and credentials
cp config.local.yaml config.local.yaml.backup
cp credentials.json credentials.json.backup
cp token.json token.json.backup
```

### 2. Update to New Structure

Your existing configuration files will work as-is! The new code is backward compatible.

**No changes needed for:**
- `config.local.yaml` - Works exactly the same
- `credentials.json` - No changes
- `token.json` - No changes

### 3. Run with New Entry Point

**Old way:**
```bash
python gmail_triage.py
```

**New way:**
```bash
python gmail_triage_cli.py
```

Or after installing:
```bash
pip install -e .
ivai-gmail
```

### 4. Optional: Use Environment Variables

The new structure supports environment variable overrides:

Create `.env` file:
```env
OLLAMA_MODEL=ivai-gmail
DRY_RUN=true
MAX_EMAILS=10
LOG_LEVEL=INFO
```

These will override settings in `config.local.yaml`.

### 5. Update Logs Location (Optional)

By default, logs now go to `logs/gmail_triage.log`.

Update your `config.local.yaml` if you want:
```yaml
runtime:
  log_file: "logs/gmail_triage.log"  # New location
  # or keep old location:
  # log_file: "gmail_triage.log"
```

## What's Better in the New Structure?

### 1. **Modular Code**
- Each component has its own file
- Easier to understand and modify
- Better IDE support

### 2. **Environment Variables**
```env
# Override settings without editing YAML
DRY_RUN=false
MAX_EMAILS=50
```

### 3. **Better Package Structure**
```python
# Can import and use programmatically
from gmail_triage import Config, OllamaClient
```

### 4. **Improved Error Handling**
- Better error messages
- More robust retry logic
- Cleaner exception handling

### 5. **Enhanced Logging**
- Separate log directory
- No emoji errors on Windows
- Better structured output

### 6. **Installation Support**
```bash
# Install as a package
pip install -e .

# Use anywhere
ivai-gmail
```

## Compatibility Notes

### ✅ Fully Compatible
- All configuration files (`config.yaml`, `config.local.yaml`)
- OAuth credentials (`credentials.json`, `token.json`)
- Gmail labels and queries
- Ollama models and settings

### ⚠️ Minor Changes
- **Entry point**: Use `gmail_triage_cli.py` instead of `gmail_triage.py`
- **Log location**: Defaults to `logs/` directory (configurable)
- **Emojis**: Removed from console output to fix Windows display issues

### 🆕 New Features
- Environment variable support
- Package installation with `pip`
- Modular imports
- Better error messages

## Troubleshooting

### "Module not found" error
```bash
# Make sure you're in the project directory
cd c:\code\email

# Run with the new entry point
python gmail_triage_cli.py
```

### Configuration not found
```bash
# Ensure config.local.yaml is in the root directory
ls config.local.yaml

# If not, copy from example
cp config/config.example.yaml config.local.yaml
```

### Import errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

## Rolling Back

If you need to use the old version:

1. The old `gmail_triage.py` is still in your directory
2. You can run it directly:
```bash
python gmail_triage.py
```

3. Or rename it to avoid conflicts:
```bash
mv gmail_triage.py gmail_triage_old.py
```

## FAQ

**Q: Do I need to reconfigure everything?**
A: No! Your existing config files work as-is.

**Q: Will my OAuth tokens still work?**
A: Yes, no changes needed.

**Q: Can I use the old script?**
A: Yes, but we recommend migrating to the new structure for better maintainability.

**Q: What if I customized gmail_triage.py?**
A: Port your changes to the relevant module in `src/gmail_triage/`. For example:
- Email parsing → `email_parser.py`
- Categorization → `ollama_client.py`
- Gmail API → `gmail_client.py`

**Q: How do I update?**
A: Just use `gmail_triage_cli.py` instead of `gmail_triage.py`. Everything else stays the same!

## Getting Help

If you encounter issues:

1. Check this migration guide
2. Review [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
3. Check the main [README.md](../README.md)
4. Open an issue on GitHub
