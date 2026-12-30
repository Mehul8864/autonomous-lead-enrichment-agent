# Sample Output Generation Guide

## Important Notice

The assignment requires **actual extracted output** from running the pipeline against:
1. postman.com
2. supabase.com  
3. vapi.ai

## Prerequisites

To generate real output, you need:

### 1. OpenAI API Key (Required)
```bash
# Get your API key from: https://platform.openai.com/api-keys
export OPENAI_API_KEY="sk-..."
```

### 2. Tavily API Key (Optional - for LinkedIn discovery)
```bash
# Get your API key from: https://tavily.com
export TAVILY_API_KEY="tvly-..."
```

## Configuration Steps

1. **Copy environment template:**
```bash
cp .env.example .env
```

2. **Edit `.env` file:**
```bash
# Required
OPENAI_API_KEY=your-actual-openai-key-here

# Optional (improves LinkedIn discovery)
TAVILY_API_KEY=your-actual-tavily-key-here

# Other settings (defaults are fine)
OPENAI_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
BROWSER_HEADLESS=true
MAX_PAGES_PER_DOMAIN=10
```

## Generating Real Output

### Command
```bash
python main.py --domains postman.com supabase.com vapi.ai --output output/output.json --verbose
```

### Expected Behavior

The system will:
1. Launch Playwright browser (headless Chromium)
2. Crawl each domain (homepage + discovered pages)
3. Extract and clean HTML content
4. Optimize content for token limits
5. Send to OpenAI for structured extraction
6. Optionally search for LinkedIn profiles (if Tavily configured)
7. Calculate confidence scores
8. Generate `output/output.json`

### Expected Duration
- **Without search:** ~2-3 minutes (depends on website response times)
- **With search:** ~3-5 minutes (additional API calls)

### Expected Cost
- **OpenAI API:** Approximately $0.01-0.05 per domain with gpt-4o-mini
- **Tavily API:** Approximately $0.001-0.01 per search query
- **Total for 3 domains:** Under $0.20

## Output Structure

The generated `output/output.json` will contain:

```json
{
  "metadata": {
    "generated_at": "2026-12-30T12:45:00Z",
    "total_domains": 3,
    "successful_domains": 3,
    "failed_domains": 0,
    "model": "gpt-4o-mini",
    "version": "1.0.0"
  },
  "companies": [
    {
      "company_name": "Actual extracted name",
      "domain": "postman.com",
      "company_overview": "Two actual sentences extracted from website.",
      "target_audience": "Extracted ICP description",
      "contact_emails": ["actual@email.com"],
      "leadership": [
        {
          "full_name": "Actual Name",
          "role": "Actual Role",
          "linkedin_url": "https://www.linkedin.com/in/actual-profile",
          "source_url": "https://postman.com/about"
        }
      ],
      "confidence_score": 0.85,
      "confidence_rationale": "Extracted rationale",
      "source_urls": ["https://postman.com", "https://postman.com/about"],
      "processing_status": "completed",
      "warnings": [],
      "evidence": [...],
      "extraction_timestamp": "2026-12-30T12:44:30.123456"
    }
  ]
}
```

## Troubleshooting

### "OPENAI_API_KEY is required"
- Ensure `.env` file exists
- Verify API key is correctly set (starts with `sk-`)
- Check for extra quotes or spaces

### "HTTP 401 Unauthorized"  
- API key is invalid or expired
- Get a new key from OpenAI dashboard

### "HTTP 429 Rate Limit"
- You've exceeded OpenAI rate limits
- Wait a few minutes and try again
- Consider using gpt-3.5-turbo for lower cost

### "Website blocks access"
- Some sites detect automation
- System handles this gracefully with partial results
- Check warnings in output

### Browser fails to launch
```bash
# Reinstall Playwright browsers
py -m playwright install chromium --force
```

## Without API Keys

If you cannot obtain API keys:
1. The system cannot generate real output
2. Tests use mocked responses (no API calls needed)
3. Architecture and code quality can still be evaluated

## Verification

After generation, verify:
```bash
# Check file exists
ls output/output.json

# Validate JSON structure
python -m json.tool output/output.json

# Count companies
python -c "import json; data=json.load(open('output/output.json')); print(f\"Companies: {len(data['companies'])}\")"
```

Expected: 3 companies (postman.com, supabase.com, vapi.ai)

## Committing Output

Once generated:
```bash
git add output/output.json
git commit -m "feat: add real three-domain extraction output"
git push origin main
```

**Note:** The `.gitignore` has been configured to allow `output/output.json` while blocking other output files.
