# Autonomous Lead Enrichment Agent

A Python-based system that autonomously crawls company websites, extracts business intelligence using LLM-powered analysis, and generates structured JSON output with confidence scoring and evidence tracking.

## Problem Statement

Sales and marketing teams need accurate company intelligence to personalize outreach and qualify leads. Manual research doesn't scale. This system automates the extraction of:

- Company overview and industry
- Target audience and Ideal Customer Profile (ICP)
- Public business contact emails
- Leadership team members with LinkedIn profiles
- Confidence scores with supporting evidence

## Key Features

- **Autonomous Web Crawling**: Playwright-based browser automation with JavaScript rendering
- **Intelligent Page Discovery**: Prioritizes About, Team, Contact, and Company pages
- **RFC 9309 Robots.txt Compliance**: Respects robots.txt rules with fail-closed behavior
- **Content Optimization**: Filters boilerplate, optimizes for LLM token limits
- **LLM-Powered Extraction**: Structured output via Groq (free tier) or OpenAI
- **LinkedIn URL Discovery**: Extracts profile links directly from crawled pages
- **Confidence Scoring**: 0.0-1.0 scores based on data completeness and quality
- **Evidence Tracking**: Links every extracted claim to source URLs and excerpts
- **Graceful Degradation**: Handles missing data, timeouts, and errors without crashing
- **Free to Run**: Uses Groq's free tier by default (no paid APIs required)

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   CLI       │─────▶│  Orchestrator│─────▶│   Output    │
│ (main.py)   │      │  (agent/)    │      │ (JSON file) │
└─────────────┘      └──────────────┘      └─────────────┘
                            │
                    ┌───────┴────────┐
                    │                │
              ┌─────▼─────┐    ┌────▼──────┐
              │  Crawler  │    │    LLM    │
              │(Playwright│    │ Extractor │
              │ + robots) │    │ (Groq/OAI)│
              └───────────┘    └───────────┘
                    │
              ┌─────▼─────┐
              │  Content  │
              │ Processor │
              │ (cleaner/ │
              │ optimizer)│
              └───────────┘
```

### Execution Flow

1. **Input**: Domain list (e.g., postman.com, supabase.com, vapi.ai)
2. **Crawl**: Playwright fetches homepage and discovers internal pages
3. **Filter**: Robots.txt compliance, URL deduplication, priority scoring
4. **Extract**: HTML parsing, boilerplate removal, LinkedIn URL extraction
5. **Optimize**: Token counting, content truncation to fit LLM limits
6. **Analyze**: LLM extracts structured intelligence with Pydantic validation
7. **Score**: Confidence calculation based on completeness
8. **Output**: Structured JSON with metadata, evidence, and warnings

## Repository Structure

```
autonomous-lead-enrichment-agent/
├── main.py                        # Entry point (runs CLI)
├── pyproject.toml                 # Dependencies and package config
├── .env.example                   # Environment variable template
├── README.md                      # This file
│
├── src/lead_enrichment/           # Main application package
│   ├── cli.py                     # Command-line interface
│   ├── config.py                  # Settings (Pydantic)
│   ├── models.py                  # Output data models
│   ├── exceptions.py              # Custom exceptions
│   ├── logging_config.py          # Logging setup
│   │
│   ├── agent/                     # Orchestration layer
│   │   ├── orchestrator.py        # Main workflow coordinator
│   │   ├── decision_engine.py     # Completeness checks
│   │   ├── state.py               # Research state model
│   │   └── tools.py               # Crawler, processor, LLM tools
│   │
│   ├── crawler/                   # Web crawling
│   │   ├── crawler.py             # Playwright automation
│   │   ├── robots.py              # Robots.txt parser
│   │   ├── page_discovery.py      # Link discovery & prioritization
│   │   └── url_utils.py           # URL normalization & filtering
│   │
│   ├── extraction/                # Content processing
│   │   ├── html_parser.py         # BeautifulSoup + Trafilatura
│   │   ├── content_cleaner.py     # Boilerplate removal
│   │   ├── token_optimizer.py     # LLM context optimization
│   │   └── tokenizer.py           # Token counting (tiktoken fallback)
│   │
│   ├── llm/                       # LLM integration
│   │   ├── client.py              # OpenAI-compatible client (Groq/OpenAI)
│   │   ├── models.py              # Extraction Pydantic schemas
│   │   ├── prompts.py             # Extraction prompt templates
│   │   ├── confidence.py          # Confidence scoring logic
│   │   └── retry.py               # Retry logic with backoff
│   │
│   ├── search/                    # Optional external search
│   │   ├── client.py              # Tavily API client (optional)
│   │   └── linkedin_discovery.py  # LinkedIn profile search
│   │
│   └── output/                    # Output formatting
│       ├── json_writer.py         # JSON file writer
│       ├── serializers.py         # Model → JSON conversion
│       └── metadata.py            # Output metadata
│
├── tests/                         # Test suite (206 tests)
│   ├── test_config.py
│   ├── test_crawler.py
│   ├── test_extraction.py
│   ├── test_llm_models.py
│   ├── test_confidence.py
│   ├── test_robots_integration.py
│   └── ...
│
├── docs/                          # Documentation
│   └── architecture.md
│
└── output/                        # Generated output (gitignored)
    └── output.json                # Sample result (not committed)
```

## Technologies Used

### Core Dependencies
- **Python 3.11+**: Modern type hints and asyncio
- **Playwright 1.40+**: Browser automation with JavaScript support
- **BeautifulSoup4**: HTML parsing and navigation
- **Trafilatura**: Web content extraction
- **Pydantic 2.5+**: Data validation and settings management
- **OpenAI SDK 1.12+**: LLM API client (supports Groq)
- **Rich**: Console output formatting

### Development Tools
- **pytest**: Test framework (206 tests)
- **pytest-asyncio**: Async test support
- **Ruff**: Fast Python linter and formatter
- **httpx**: Modern async HTTP client

## Installation

### Prerequisites

- **Python 3.11 or higher**
- **pip** package manager
- **Git**
- **Internet connection** for crawling and LLM API calls

### Setup Instructions

#### 1. Clone the Repository

```bash
git clone https://github.com/Mehul8864/autonomous-lead-enrichment-agent.git
cd autonomous-lead-enrichment-agent
```

#### 2. Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### 3. Install Dependencies

```bash
pip install -e .
```

This installs all required packages listed in `pyproject.toml`.

#### 4. Install Playwright Browser

Playwright requires Chromium to be installed:

```bash
playwright install chromium
```

This downloads ~300MB of browser binaries.

#### 5. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your Groq API key:

```bash
# LLM Provider (choose "openai" or "groq")
LLM_PROVIDER=groq

# Groq Configuration (Free tier: https://console.groq.com/keys)
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=openai/gpt-oss-120b

# Optional: OpenAI Configuration
# OPENAI_API_KEY=your-openai-api-key-here
# OPENAI_MODEL=gpt-4o-mini

# Optional: Tavily Search for enhanced LinkedIn discovery
# TAVILY_API_KEY=your-tavily-api-key-here
```

**To get a free Groq API key:**
1. Visit https://console.groq.com
2. Sign up for a free account
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key into `.env`

Groq offers a generous free tier with no credit card required.

## Usage

### Basic Command

Process the three required domains and generate JSON output:

```bash
python main.py --domains postman.com supabase.com vapi.ai --output output/output.json
```

### Command-Line Options

```bash
python main.py --help
```

**Arguments:**
- `--domains`: Space-separated domain list OR path to text file (one domain per line)
- `--output`: Output JSON file path (default: `output/output.json`)
- `--verbose`: Enable debug logging
- `--sequential`: Process domains sequentially (default: parallel with Groq concurrency=1)

### Examples

**Single domain:**
```bash
python main.py --domains example.com --output results.json
```

**Multiple domains:**
```bash
python main.py --domains postman.com github.com stripe.com
```

**Load domains from file:**
```bash
# Create domains.txt with one domain per line
echo -e "postman.com\nsupabase.com\nvapi.ai" > domains.txt

python main.py --domains domains.txt --output results.json
```

**Verbose logging:**
```bash
python main.py --domains postman.com --verbose
```

### Expected Output

The command will:
1. Crawl each domain (up to 10 pages per domain)
2. Extract content and optimize for LLM context
3. Send content to Groq for structured extraction
4. Calculate confidence scores
5. Write JSON to specified output path

**Console output example:**
```
🚀 Starting Autonomous Research

📊 Research Summary

Domain         Status     Confidence  Leadership  Contacts
─────────────────────────────────────────────────────────
postman.com    completed  0.95        3           2
supabase.com   completed  0.75        0           4
vapi.ai        completed  0.20        0           0

Total: 3 domains processed, 3 successful

✓ Output written to: output/output.json
```

## Output Format

The generated JSON file contains structured intelligence for each domain:

```json
{
  "metadata": {
    "generated_at": "2026-12-30T17:03:01Z",
    "total_domains": 3,
    "successful_domains": 3,
    "failed_domains": 0,
    "model": "gpt-4o-mini",
    "version": "1.0.0"
  },
  "companies": [
    {
      "company_name": "Postman",
      "domain": "postman.com",
      "company_overview": "Postman is an API platform for building and using APIs. It simplifies each step of the API lifecycle and streamlines collaboration to create better APIs faster.",
      "target_audience": "Developers and engineering teams building APIs",
      "contact_emails": ["info@postman.com"],
      "leadership": [
        {
          "full_name": "Abhinav Asthana",
          "role": "CEO & Co-Founder",
          "linkedin_url": "https://www.linkedin.com/in/abhinavasthana",
          "source_url": "https://www.postman.com/company/about-postman/"
        }
      ],
      "confidence_score": 0.95,
      "confidence_rationale": "Key company details are directly stated on official pages; leadership names and LinkedIn URLs are explicitly provided.",
      "source_urls": [
        "https://www.postman.com/company/about-postman/",
        "https://www.postman.com/company/press-media/"
      ],
      "processing_status": "completed",
      "warnings": [],
      "evidence": [
        {
          "field_name": "company_overview",
          "source_url": "https://www.postman.com/company/about-postman/",
          "excerpt": "Postman is an API platform..."
        }
      ],
      "extraction_timestamp": "2026-12-30T17:00:41Z"
    }
  ]
}
```

### Field Descriptions

- **company_name**: Official company name
- **domain**: Input domain
- **company_overview**: Exactly 2 sentences describing the company
- **target_audience**: Target audience / ICP
- **contact_emails**: Public business email addresses
- **leadership**: Array of team members with names, roles, LinkedIn URLs
- **confidence_score**: 0.0-1.0 (see scoring below)
- **confidence_rationale**: Explanation for the score
- **source_urls**: All pages crawled
- **processing_status**: "completed" or "failed"
- **warnings**: Issues encountered (e.g., missing data)
- **evidence**: Supporting excerpts for key claims
- **extraction_timestamp**: When extraction occurred

## Confidence Scoring

Confidence scores are calculated deterministically based on data completeness:

| Component | Points | Description |
|-----------|--------|-------------|
| Company name | 20% | Official name extracted |
| Company overview | 20% | 2-sentence overview extracted |
| Customer profile | 15% | Target audience and segments identified |
| Contact emails | 15% | Public business emails found |
| Leadership | 20% | Team members extracted (bonus for LinkedIn URLs) |
| Evidence | 10% | Supporting evidence provided |

**Score ranges:**
- **0.8-1.0**: Excellent - comprehensive information
- **0.6-0.8**: Good - most key information present
- **0.4-0.6**: Fair - basic information available
- **0.2-0.4**: Limited - minimal information found
- **0.0-0.2**: Very limited - almost no information

## Error Handling

The system handles common errors gracefully:

- **HTTP Errors**: Retries transient errors (429, 500, 502, 503, 504)
- **Timeouts**: 30-second timeout per page, skips slow pages
- **Bot Detection**: Accepts 403/401 as "disallowed by robots.txt"
- **Missing Pages**: 404s and redirects handled without crashing
- **LLM Errors**: Validation errors logged, extraction fails gracefully
- **Groq Rate Limits**: Respects Retry-After headers
- **One Domain Failure**: Other domains continue processing

**Non-retryable errors** (fail fast):
- Authentication errors (invalid API key)
- 413 Request Too Large
- Validation errors (malformed LLM response)

## Token Optimization & Free Tier Limits

### Groq Free Tier
- **Model**: `openai/gpt-oss-120b`
- **Tokens Per Minute (TPM)**: 8,000
- **Max Request Size**: ~5,000 tokens (with prompt overhead)
- **Concurrency**: 1 request at a time

### Content Optimization
1. Remove scripts, styles, navigation boilerplate
2. Prioritize About/Team/Contact pages
3. Truncate to fit token limit (~5,000 tokens for Groq)
4. Use fallback token estimation if tiktoken unavailable

If a page exceeds the limit, content is truncated, potentially losing some information.

## Testing

### Run All Tests

```bash
pytest
```

**Expected output:**
```
====================== 206 passed, 71 warnings in 9.38s =======================
```

### Run Specific Tests

```bash
# Configuration tests
pytest tests/test_config.py -v

# Crawler tests
pytest tests/test_crawler.py -v

# LLM extraction tests
pytest tests/test_llm_models.py -v

# End-to-end integration
pytest tests/test_end_to_end.py -v
```

### Code Quality Checks

```bash
# Run Ruff linter
python -m ruff check src/ tests/

# Auto-fix issues
python -m ruff check src/ tests/ --fix

# Format code
python -m ruff format src/ tests/
```

## Known Limitations

### 1. LinkedIn URL Discovery Rate
**Current**: ~60% of leadership members have LinkedIn URLs

**Reason**: URLs are only extracted if explicitly present on crawled pages. Many companies don't link to profiles on their public About/Team pages.

**Mitigation**: Optional Tavily search integration can enhance discovery (also has free tier).

### 2. Token Limits
**Groq**: 5,000 tokens/request to stay within 8K TPM limit

**Impact**: Large websites may have content truncated

**Mitigation**: Prioritizes most relevant pages (About, Team, Contact)

### 3. Bot Detection
Some websites block automated crawlers even when robots.txt allows them.

**Handling**: Accept 403 as "disallowed", log warning, continue

### 4. Missing Public Data
Not all companies publish:
- Leadership names and roles
- Contact emails
- Target audience details

**Handling**: Missing fields are null/empty arrays, confidence scores reflect incompleteness, warnings indicate missing data

### 5. Rate Limits
Groq free tier: 8,000 TPM

**Handling**: Sequential processing (concurrency=1), respects Retry-After

## Responsible Scraping

This system follows web scraping best practices:

- **Robots.txt Compliance**: RFC 9309 compliant, fail-closed for server errors
- **User-Agent**: Identifies as browser (not bot)
- **Rate Limiting**: 1-second delay between requests
- **Crawl Depth**: Limited to 3 levels
- **Page Limit**: Maximum 10 pages per domain
- **No Authentication**: Only public pages
- **No Aggressive Retries**: Respects 403/404 as final

## Troubleshooting

### "No module named 'playwright'"
**Solution**: Run `pip install -e .` to install dependencies

### "Executable doesn't exist"
**Solution**: Run `playwright install chromium`

### "Authentication error: Invalid API key"
**Solution**: Check `.env` file has correct `GROQ_API_KEY`

### "Request too large" / 413 error
**Solution**: Reduce `GROQ_MAX_TOKENS_PER_REQUEST` in `.env` (default: 5000)

### "No results for domain X"
**Possible causes:**
- Website blocks automated crawlers (check warnings)
- robots.txt disallows crawling
- No About/Team/Contact pages found
- Groq rate limit exceeded (wait 1 minute)

**Check logs**: Run with `--verbose` to see detailed crawl/extraction logs

### Tests fail with "No module named X"
**Solution**: Install dev dependencies: `pip install -e ".[dev]"`

## Sample Output

A sample `output.json` file is generated in the `output/` directory (gitignored). The latest execution results for postman.com, supabase.com, and vapi.ai are preserved as reference.

## License

MIT License

## Assignment Context

This project was created as a practical assignment for the **SoftwareBrio AI Engineer Intern** position. It demonstrates:

- Python architecture with type safety
- Autonomous AI agent development
- LLM integration with structured outputs
- Web automation and content extraction
- RFC 9309 robots.txt compliance
- Evidence-backed information extraction
- Production-quality error handling
- Comprehensive testing (206 tests)

**Repository**: https://github.com/Mehul8864/autonomous-lead-enrichment-agent

---

**Note**: This system is designed for lead research and qualification. Always respect website terms of service and privacy policies. Do not use for spam or unauthorized data collection.
