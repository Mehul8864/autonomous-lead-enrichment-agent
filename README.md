# Autonomous Lead Enrichment Agent

A professional Python-based company intelligence enrichment system that accepts company domains, autonomously explores their public websites, and extracts structured business intelligence using LLM-powered analysis.

## Problem Statement

Sales and marketing teams need accurate, up-to-date company intelligence to personalize outreach and qualify leads. Manual research is time-consuming and doesn't scale. This system automates the extraction of:

- Company overview and positioning
- Target audience / Ideal Customer Profile (ICP)
- Public business contact emails
- Leadership team members with roles and LinkedIn profiles
- Confidence scoring for data quality

## Planned Capabilities

This system will provide:

- **Autonomous Web Crawling**: Playwright-based browser automation with JavaScript rendering support
- **Intelligent Navigation**: Agentic exploration to discover relevant internal pages (About, Team, Contact)
- **Content Extraction**: Clean text extraction using BeautifulSoup4 and Trafilatura with token optimization
- **LLM-Powered Analysis**: Structured extraction using OpenAI with Pydantic validation
- **Quality Assurance**: Confidence scoring with supporting evidence and source tracking
- **Failure Recovery**: Graceful degradation and partial results when data is unavailable
- **Search Integration**: Optional search API support for enhanced company discovery
- **Cost Tracking**: Token usage and API cost monitoring
- **Professional Output**: Structured JSON with comprehensive metadata

## Current Status

**Milestone 2 Complete** ✅ - Autonomous Web Crawling and Content Extraction

The crawler and extraction system is fully implemented:
- ✅ Playwright-based asynchronous browser automation
- ✅ Intelligent page discovery and prioritization
- ✅ JavaScript-rendered content support
- ✅ BeautifulSoup4 and Trafilatura content extraction
- ✅ HTML cleaning and normalization
- ✅ Email extraction from pages
- ✅ Token budget optimization for LLM context
- ✅ Content relevance scoring and prioritization
- ✅ Resilient multi-domain crawling with error handling
- ✅ CLI integration with progress reporting
- ✅ Comprehensive test suite (73+ tests passing)

**Next Milestones**:
- Milestone 3: LLM integration and structured extraction
- Milestone 4: Advanced features (search, enhanced navigation, cost tracking)
- Milestone 5: Testing, optimization, and final polish

## Technology Stack

### Core Dependencies
- **Python 3.11+**: Modern Python with type hints
- **Playwright**: Browser automation with JavaScript rendering
- **BeautifulSoup4**: HTML parsing and navigation
- **Trafilatura**: Web content extraction and cleaning
- **Pydantic v2**: Data validation and settings management
- **OpenAI SDK**: LLM integration for structured extraction

### Additional Libraries
- **httpx**: Modern async HTTP client
- **Rich**: Beautiful console output and logging
- **python-dotenv**: Environment variable management

### Development Tools
- **pytest**: Testing framework with async support
- **Ruff**: Fast Python linter and formatter

## Repository Structure

```
autonomous-lead-enrichment-agent/
│
├── src/lead_enrichment/       # Main application package
│   ├── __init__.py            # Package initialization
│   ├── config.py              # Centralized configuration
│   ├── models.py              # Pydantic data models
│   ├── exceptions.py          # Custom exceptions
│   ├── logging_config.py      # Logging configuration
│   ├── cli.py                 # Command-line interface
│   ├── crawler/               # Web crawling components
│   ├── extraction/            # Content extraction
│   ├── llm/                   # LLM integration
│   └── utils/                 # Utility functions
│
├── tests/                     # Test suite
│   ├── test_config.py         # Configuration tests
│   ├── test_models.py         # Model validation tests
│   └── test_cli.py            # CLI tests
│
├── docs/                      # Documentation
│   └── architecture.md        # System architecture
│
├── main.py                    # Entry point
├── requirements.txt           # Python dependencies
├── pyproject.toml             # Package configuration
├── .env.example               # Environment template
├── .gitignore                 # Git exclusions
└── README.md                  # This file
```

## Installation

### Prerequisites

- Python 3.11 or higher
- pip package manager
- Git

### Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Mehul8864/autonomous-lead-enrichment-agent.git
   cd autonomous-lead-enrichment-agent
   ```

2. **Create a virtual environment**:
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux/macOS
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright browsers**:
   ```bash
   # Install Chromium for browser automation
   playwright install chromium
   ```

5. **Configure environment**:
   ```bash
   # Copy the example environment file
   cp .env.example .env

   # Edit .env and add your OpenAI API key
   # OPENAI_API_KEY=your-api-key-here
   ```

## Configuration

The system uses environment variables for configuration. See `.env.example` for all options:

### Required Configuration
- `OPENAI_API_KEY`: Your OpenAI API key

### Optional Configuration
- `OPENAI_MODEL`: Model to use (default: gpt-4o-mini)
- `LOG_LEVEL`: Logging verbosity (default: INFO)
- `BROWSER_HEADLESS`: Run browser headless (default: true)
- `MAX_PAGES_PER_DOMAIN`: Pages to crawl per domain (default: 10)
- `OUTPUT_PATH`: Output directory (default: output)

## Usage

### Quick Start

```bash
# Process company domains with autonomous crawling
python main.py --domains postman.com supabase.com vapi.ai

# Enable verbose logging
python main.py --domains example.com --verbose

# Load domains from file
python main.py --domains companies.txt
```

### What It Does

The crawler will:
1. Launch a headless Chromium browser
2. Navigate to each company's homepage
3. Discover and prioritize relevant internal pages (About, Team, Contact, etc.)
4. Extract clean content from each page
5. Remove HTML noise, scripts, and boilerplate
6. Optimize content to fit within token budgets
7. Display crawl statistics and results

### Example Output

```
🚀 Starting Crawler

  ✓ postman.com: 10 pages crawled (45.2s)
  ✓ supabase.com: 8 pages crawled (32.1s)
  ✓ vapi.ai: 7 pages crawled (28.5s)

📊 Crawl Summary

Domain         Status     Pages  Failed  Duration
─────────────────────────────────────────────────
postman.com    completed  10     0       45.2s
supabase.com   completed  8      1       32.1s
vapi.ai        completed  7      0       28.5s

Total: 25 pages crawled, 1 failed

🔧 Token Optimization Example (postman.com):
  • Original: 15,432 tokens
  • Optimized: 8,120 tokens
  • Reduction: 47.4%
  • Pages included: 10
```

### Domain Input File Format

Create a text file with one domain per line:
```
postman.com
supabase.com
vapi.ai
# Comments start with #
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_models.py

# Run with coverage
pytest --cov=lead_enrichment
```

### Code Quality

```bash
# Run Ruff linter
ruff check src/ tests/

# Auto-fix issues
ruff check src/ tests/ --fix

# Format code
ruff format src/ tests/
```

### Project Development Standards

This project follows professional engineering practices:

- **Type Safety**: Comprehensive type hints throughout
- **Validation**: Pydantic models with strict validation
- **Testing**: Automated tests for all core functionality
- **Documentation**: Clear docstrings and inline comments
- **Error Handling**: Structured exception hierarchy
- **Logging**: Rich console output with appropriate log levels
- **Configuration**: Environment-based with validation
- **Code Quality**: Ruff linting and formatting

## Target Companies

The system is designed to work with any company domain. Test cases include:

1. **Postman** (postman.com) - API platform
2. **Supabase** (supabase.com) - Open source Firebase alternative
3. **Vapi** (vapi.ai) - Voice AI platform

## License

MIT License - See [LICENSE](LICENSE) for details

## Contributing

This is a practical assignment project. For questions or issues, please open a GitHub issue.

## Project Status

🚀 **Active Development** - Milestone 1 of 5 complete

This project is part of the SoftwareBrio AI Engineer Intern practical assignment, demonstrating:
- Professional Python architecture
- AI/LLM integration skills
- Web automation expertise
- Software engineering best practices
- Clean, maintainable, testable code

---

**Repository**: https://github.com/Mehul8864/autonomous-lead-enrichment-agent  
**Author**: Mehul Gupta  
**Last Updated**: 2024
