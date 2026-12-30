# Quick Start Guide

Get the autonomous lead enrichment agent running in under 5 minutes.

## Prerequisites

- Python 3.11+
- pip
- Git
- OpenAI API key

## Installation (3 minutes)

```bash
# 1. Clone repository
git clone https://github.com/Mehul8864/autonomous-lead-enrichment-agent.git
cd autonomous-lead-enrichment-agent

# 2. Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install browser
playwright install chromium

# 5. Configure API key
cp .env.example .env
# Edit .env and add: OPENAI_API_KEY=your-key-here
```

## Run (1 minute)

```bash
# Process three companies
python main.py --domains postman.com supabase.com vapi.ai --output output/output.json
```

Expected output:
```
🚀 Starting Autonomous Research

[Crawling and analysis progress...]

📊 Research Summary

Domain         Status     Confidence  Leadership  Contacts
─────────────────────────────────────────────────────────
postman.com    completed  0.82        3           2
supabase.com   completed  0.78        4           1
vapi.ai        completed  0.75        2           1

Total: 3 domains processed, 3 successful

✓ Output written to: output/output.json
```

## Verify (1 minute)

```bash
# Check output file
cat output/output.json

# Run tests
pytest -v

# Expected: 165 tests passing
```

## What Just Happened?

The system autonomously:
1. ✅ Crawled each company website (respecting robots.txt)
2. ✅ Discovered relevant pages (About, Team, Contact)
3. ✅ Extracted and optimized content
4. ✅ Used OpenAI to extract structured intelligence
5. ✅ Optionally searched for LinkedIn profiles
6. ✅ Calculated confidence scores with evidence
7. ✅ Generated structured JSON output

## Output Structure

```json
{
  "results": [
    {
      "domain": "postman.com",
      "status": "completed",
      "company_data": {
        "company_name": "Postman",
        "company_overview": "...",
        "target_audience": "...",
        "contact_emails": ["support@postman.com"],
        "leadership_team": [
          {
            "name": "Abhinav Asthana",
            "role": "CEO & Co-Founder",
            "linkedin_url": "https://www.linkedin.com/in/..."
          }
        ]
      },
      "confidence_scores": {
        "overall": 0.82,
        "company_name": 1.0,
        "overview": 0.85,
        "audience": 0.80
      },
      "evidence": { ... },
      "metadata": { ... }
    }
  ],
  "summary": {
    "total_domains": 3,
    "successful": 3,
    "failed": 0
  }
}
```

## Optional: Enhanced LinkedIn Discovery

To improve LinkedIn profile discovery, add Tavily API key:

```bash
# In .env
TAVILY_API_KEY=your-tavily-key
```

Then run again - the system will search for missing LinkedIn profiles.

## Common Issues

### Browser Installation Failed
```bash
# Try manual installation
python -m playwright install chromium --with-deps
```

### OpenAI API Key Error
- Verify key is correct in `.env`
- Check key has credits available
- Ensure no extra spaces around key

### Import Errors
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

## Next Steps

- 📖 Read `docs/architecture.md` for system design
- 🧪 Explore `tests/` for usage examples
- 🎥 Watch demo (see `docs/loom-demo-script.md`)
- 📋 Review `SUBMISSION_CHECKLIST.md` for deliverables

## Documentation

- **README.md**: Full project documentation
- **docs/setup.md**: Detailed installation guide
- **docs/architecture.md**: System design and components
- **docs/sample-output-generation.md**: API key setup
- **docs/loom-demo-script.md**: Demo recording script
- **docs/final-submission-email.md**: Submission template
- **SUBMISSION_CHECKLIST.md**: Complete submission checklist

## Support

Questions? Check:
1. This guide
2. `docs/setup.md`
3. Test files in `tests/` for examples
4. GitHub issues

## Testing

```bash
# Run all tests
pytest

# Verbose output
pytest -v

# Specific test file
pytest tests/test_models.py

# With coverage
pytest --cov=lead_enrichment
```

Expected: 165/165 tests passing ✅

---

**You're ready to explore autonomous lead enrichment!** 🚀
