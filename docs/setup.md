# Installation and Setup Guide

## Prerequisites

- **Python 3.11 or higher**
- **pip** package manager
- **Git**
- **Valid OpenAI API key** (required for LLM extraction)
- **Tavily API key** (optional, for LinkedIn discovery)

## Fresh Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Mehul8864/autonomous-lead-enrichment-agent.git
cd autonomous-lead-enrichment-agent
```

### 2. Create Virtual Environment

**Windows:**
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Upgrade pip

```bash
py -m pip install --upgrade pip
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

**Expected packages:**
- playwright (browser automation)
- beautifulsoup4 (HTML parsing)
- trafilatura (content extraction)
- openai (LLM integration)
- pydantic (data validation)
- rich (CLI formatting)
- tiktoken (token counting)
- httpx (async HTTP)
- pytest (testing)

### 5. Install Playwright Browsers

```bash
py -m playwright install chromium
```

This downloads the Chromium browser (~100MB) for automated browsing.

### 6. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```bash
# REQUIRED
OPENAI_API_KEY=sk-your-actual-openai-key-here

# OPTIONAL (improves LinkedIn discovery)
TAVILY_API_KEY=tvly-your-actual-tavily-key-here

# Other settings (defaults work well)
OPENAI_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
BROWSER_HEADLESS=true
MAX_PAGES_PER_DOMAIN=10
MAX_CONCURRENT_DOMAINS=3
```

### 7. Verify Installation

```bash
# Run test suite
py -m pytest -v

# Expected: 165 tests passing

# Check CLI
py main.py --help
```

## Getting API Keys

### OpenAI API Key (Required)

1. Visit: https://platform.openai.com/api-keys
2. Sign in or create account
3. Click "Create new secret key"
4. Copy the key (starts with `sk-`)
5. Add to `.env` file

**Cost:** ~$0.01-0.05 per domain with gpt-4o-mini

### Tavily API Key (Optional)

1. Visit: https://tavily.com
2. Sign up for account
3. Navigate to API keys section
4. Copy your API key
5. Add to `.env` file

**Cost:** ~$0.001-0.01 per search query

## Troubleshooting

### "OPENAI_API_KEY is required"
- Ensure `.env` file exists in project root
- Verify no extra quotes or spaces in API key
- Key must start with `sk-`

### "playwright install failed"
```bash
# Force reinstall
py -m playwright install chromium --force

# Check playwright version
py -m playwright --version
```

### Import errors
```bash
# Reinstall in development mode
pip install -e .
```

### Tests fail
```bash
# Clear pytest cache
rm -rf .pytest_cache
py -m pytest -v --tb=short
```

### Browser fails to launch
- Check firewall/antivirus settings
- Ensure chromium was installed successfully
- Try headless=false for debugging

## Verification Checklist

- [ ] Python 3.11+ installed
- [ ] Virtual environment activated
- [ ] All dependencies installed
- [ ] Playwright chromium installed
- [ ] `.env` file configured
- [ ] OpenAI API key valid
- [ ] Tests pass (165 tests)
- [ ] CLI responds to `--help`

## Next Steps

Once setup is complete:
1. Review [Usage Guide](../README.md#usage)
2. Run sample extraction: `python main.py --domains example.com`
3. Generate three-domain output (see [sample-output-generation.md](sample-output-generation.md))

## Uninstallation

```bash
# Deactivate virtual environment
deactivate

# Remove project
cd ..
rm -rf autonomous-lead-enrichment-agent
```
