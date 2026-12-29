# System Architecture

## Overview

The Autonomous Lead Enrichment Agent is built as a modular Python application with clear separation of concerns. The architecture prioritizes maintainability, testability, and extensibility.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      CLI Interface                          │
│                   (lead_enrichment.cli)                     │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  Orchestration Layer                        │
│            (Coordinates workflow execution)                 │
└──────┬────────────────┬────────────────┬────────────────────┘
       │                │                │
       ▼                ▼                ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Crawler    │ │  Extraction  │ │     LLM      │
│   Module     │ │    Module    │ │   Module     │
└──────────────┘ └──────────────┘ └──────────────┘
       │                │                │
       └────────────────┴────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │  Data Models   │
              │   (Pydantic)   │
              └────────────────┘
```

## Core Components

### 1. Configuration Management (`config.py`)

**Purpose**: Centralized application configuration with environment variable support.

**Key Features**:
- Pydantic Settings for type-safe configuration
- Environment variable validation
- Sensible defaults for all optional settings
- Automatic configuration error detection

**Configuration Categories**:
- **OpenAI Settings**: API key, model selection, custom endpoints
- **Search Integration**: Optional search API configuration
- **Logging**: Configurable log levels and formatting
- **Browser Control**: Headless mode, timeouts
- **Crawling Limits**: Pages per domain, concurrent domains
- **Token Management**: Context size limits
- **Output**: Configurable output paths

**Design Decisions**:
- Never store secrets in code or version control
- Fail fast on missing required configuration
- Provide helpful error messages for configuration issues
- Support optional features gracefully

### 2. Data Models (`models.py`)

**Purpose**: Strongly-typed data structures with comprehensive validation.

**Models**:

#### `LeadershipMember`
Represents a company leadership team member.
- Full name (required)
- Role/title (required)
- LinkedIn profile URL (optional, validated)
- Source URL for verification

#### `Evidence`
Supporting evidence for extracted information.
- Field name being evidenced
- Source URL
- Text excerpt (max 500 characters)

#### `CompanyIntelligence`
Complete company intelligence record.
- **Identification**: Company name, domain
- **Business Info**: Overview (2 sentences), target audience
- **Contacts**: Public business emails (validated, deduplicated)
- **Leadership**: Team members with LinkedIn profiles
- **Quality Metrics**: Confidence score (0.0-1.0), rationale
- **Metadata**: Source URLs, timestamp, processing status
- **Evidence**: Supporting excerpts for all claims

**Validation Rules**:
- Confidence scores between 0.0 and 1.0
- LinkedIn URLs must be from linkedin.com domain
- Email addresses validated with RFC compliance
- Company overview limited to ~2 sentences
- Duplicate emails automatically removed
- All URLs validated as proper HTTP/HTTPS URIs

**Helper Methods**:
- `add_warning()`: Track issues during extraction
- `is_complete()`: Check if extraction meets quality threshold

### 3. Exception Hierarchy (`exceptions.py`)

**Purpose**: Structured error handling throughout the application.

**Exception Tree**:
```
LeadEnrichmentError (base)
├── ConfigurationError
├── CrawlingError
│   └── PageRetrievalError
├── ContentExtractionError
├── LLMExtractionError
│   └── StructuredOutputError
```

**Benefits**:
- Specific error handling at appropriate levels
- Clear error messages for debugging
- Graceful degradation on partial failures
- Proper error logging and tracking

### 4. Logging System (`logging_config.py`)

**Purpose**: Centralized, structured logging with rich formatting.

**Features**:
- Rich console output with colors and formatting
- Configurable log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Automatic timestamp formatting
- Exception tracebacks with syntax highlighting
- Suppression of noisy third-party library logs

**Design Principles**:
- Never log API keys or secrets
- Provide context for debugging
- Clear error messages for users
- Performance-aware logging levels

### 5. Command-Line Interface (`cli.py`)

**Purpose**: User-facing interface for system interaction.

**Features**:
- Domain input (individual or file-based)
- Output path configuration
- Verbose logging mode
- Helpful error messages
- Progress indication

**Input Formats**:
- Direct domain list: `--domains example.com test.com`
- File input: `--domains companies.txt`
- Mixed input supported

**Current Status**:
Foundation complete with argument parsing and validation. Full enrichment pipeline will be implemented in future milestones.

## Planned Processing Pipeline

The complete data flow will work as follows:

### Phase 1: Input Processing
1. Parse command-line arguments
2. Load and validate domains
3. Initialize configuration
4. Set up logging and output directories

### Phase 2: Web Crawling (Milestone 2)
1. Launch Playwright browser
2. Navigate to company domain
3. Identify relevant internal pages (About, Team, Contact, etc.)
4. Retrieve page content with JavaScript rendering
5. Handle navigation errors and timeouts

### Phase 3: Content Extraction (Milestone 2)
1. Parse HTML with BeautifulSoup4
2. Extract clean text with Trafilatura
3. Identify structured content (team sections, contact forms)
4. Optimize token usage
5. Prepare context for LLM

### Phase 4: LLM Extraction (Milestone 3)
1. Build extraction prompt with examples
2. Call OpenAI API with structured output
3. Parse response into Pydantic models
4. Validate extracted data
5. Calculate confidence scores
6. Track token usage and costs

### Phase 5: Output Generation (Milestone 3)
1. Serialize to JSON
2. Add metadata and timestamps
3. Write to output file
4. Generate summary report
5. Log final statistics

## Data Flow

```
Domain Input
    ↓
Configuration Loading
    ↓
Browser Launch (Playwright)
    ↓
Page Discovery & Navigation
    ↓
Content Retrieval (HTML)
    ↓
Text Extraction (Trafilatura)
    ↓
Context Preparation
    ↓
LLM Analysis (OpenAI)
    ↓
Structured Parsing (Pydantic)
    ↓
Validation & Quality Check
    ↓
JSON Output + Evidence
    ↓
Report Generation
```

## Module Responsibilities

### `crawler/` (Future)
- Playwright browser management
- Page navigation and discovery
- JavaScript rendering
- Timeout and error handling
- URL normalization

### `extraction/` (Future)
- HTML parsing
- Text cleaning and extraction
- Token counting and optimization
- Content structure identification
- Relevant section detection

### `llm/` (Future)
- OpenAI API client
- Prompt engineering
- Structured output handling
- Retry logic and rate limiting
- Token usage tracking
- Cost calculation

### `utils/` (Future)
- URL validation and normalization
- Text processing utilities
- File I/O helpers
- Logging utilities
- Performance monitoring

## Design Principles

### 1. Modularity
Each component has a single, well-defined responsibility. Components communicate through clear interfaces.

### 2. Type Safety
Comprehensive type hints and Pydantic validation ensure data integrity throughout the pipeline.

### 3. Error Handling
Structured exceptions allow graceful degradation. The system attempts to provide partial results rather than complete failure.

### 4. Testability
Clear interfaces and dependency injection make all components easily testable. Test coverage is a priority.

### 5. Configurability
Behavior can be tuned through environment variables without code changes.

### 6. Observability
Rich logging and structured output make it easy to understand system behavior and debug issues.

### 7. Performance
Async operations, concurrent processing, and token optimization ensure efficient resource usage.

### 8. Reliability
Retry logic, timeout handling, and validation at every stage ensure robust operation.

## Security Considerations

### Secrets Management
- API keys loaded from environment only
- Never logged or printed
- Not stored in code or configuration files
- Validated on startup

### Web Scraping Ethics
- Respect robots.txt
- Reasonable rate limiting
- User-agent identification
- Public data only

### Output Security
- Sanitize extracted content
- Validate all URLs
- No script injection in output
- Safe file handling

## Scalability Considerations

### Current Design
Single-threaded with async support for I/O operations.

### Future Enhancements
- Multi-domain concurrent processing
- Request queuing and throttling
- Caching for repeated domains
- Batch processing mode
- Distributed execution support

## Testing Strategy

### Unit Tests
- Configuration validation
- Model validation and serialization
- Utility functions
- Exception handling

### Integration Tests (Future)
- End-to-end crawling
- LLM extraction accuracy
- Error recovery
- Output validation

### Test Coverage Goals
- Core models: 100%
- Configuration: 100%
- Business logic: >90%
- Integration: >80%

## Performance Targets

- **Latency**: <60 seconds per domain (average)
- **Throughput**: 3-5 domains per minute
- **Token Usage**: <100K tokens per domain
- **Cost**: <$0.10 per domain (target)
- **Success Rate**: >80% complete extraction

## Future Enhancements

### Milestone 2+
- Agentic navigation with reasoning
- Advanced page discovery
- LinkedIn scraping (with authentication)
- Multi-language support
- Database storage option
- API endpoint version
- Web dashboard
- Webhook notifications

## Conclusion

This architecture provides a solid foundation for autonomous company intelligence extraction. The modular design allows for independent development and testing of components while maintaining clean integration points.

The current implementation focuses on correctness and clarity. Future optimizations will address performance, scale, and additional features based on real-world usage patterns.
