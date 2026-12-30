"""Centralized configuration management for lead enrichment system."""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Provider Configuration
    llm_provider: str = Field(
        default="openai",
        description="LLM provider to use (openai or groq)",
    )

    # OpenAI Configuration
    openai_api_key: str | None = Field(
        default=None,
        description="OpenAI API key for LLM extraction",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        description="OpenAI model to use",
    )
    openai_base_url: str | None = Field(
        default=None,
        description="Optional OpenAI API base URL for custom endpoints",
    )

    # Groq Configuration
    groq_api_key: str | None = Field(
        default=None,
        description="Groq API key for LLM extraction",
    )
    groq_model: str = Field(
        default="openai/gpt-oss-120b",
        description="Groq model to use",
    )

    # Search API Configuration (optional - Tavily)
    tavily_api_key: str | None = Field(
        default=None,
        description="Optional Tavily API key for external search",
        alias="search_api_key",  # Accept both names
    )

    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )

    # Browser Configuration
    browser_headless: bool = Field(
        default=True,
        description="Run browser in headless mode",
    )

    # Request Configuration
    request_timeout: int = Field(
        default=30,
        description="HTTP request timeout in seconds",
        ge=5,
        le=300,
    )

    # Crawling Limits
    max_pages_per_domain: int = Field(
        default=10,
        description="Maximum pages to crawl per domain",
        ge=1,
        le=100,
    )
    max_concurrent_domains: int = Field(
        default=3,
        description="Maximum concurrent domains to process (OpenAI default)",
        ge=1,
        le=10,
    )
    groq_max_concurrent_domains: int = Field(
        default=1,
        description="Maximum concurrent domains for Groq (conservative due to rate limits)",
        ge=1,
        le=5,
    )
    max_crawl_depth: int = Field(
        default=3,
        description="Maximum crawl depth from homepage",
        ge=1,
        le=5,
    )
    crawl_delay_seconds: float = Field(
        default=1.0,
        description="Polite delay between page requests (seconds)",
        ge=0.1,
        le=10.0,
    )
    user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        description="User agent string for browser",
    )

    # Token Management
    max_context_tokens: int = Field(
        default=100000,
        description="Maximum tokens for LLM context",
        ge=1000,
        le=200000,
    )
    groq_max_tokens_per_request: int = Field(
        default=6000,
        description="Maximum tokens per Groq request (staying below 8K TPM limit)",
        ge=1000,
        le=10000,
    )

    # LLM Configuration
    llm_timeout: int = Field(
        default=60,
        description="LLM API request timeout in seconds",
        ge=10,
        le=300,
    )
    llm_max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for transient LLM errors",
        ge=0,
        le=10,
    )
    llm_temperature: float = Field(
        default=0.1,
        description="LLM temperature for extraction (lower = more deterministic)",
        ge=0.0,
        le=2.0,
    )

    # Output Configuration
    output_path: Path = Field(
        default=Path("output"),
        description="Directory for output files",
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is acceptable."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    @field_validator("llm_provider")
    @classmethod
    def validate_llm_provider(cls, v: str) -> str:
        """Validate LLM provider is supported."""
        valid_providers = {"openai", "groq"}
        v_lower = v.lower()
        if v_lower not in valid_providers:
            raise ValueError(f"llm_provider must be one of {valid_providers}")
        return v_lower

    @field_validator("output_path")
    @classmethod
    def ensure_path(cls, v: Path) -> Path:
        """Ensure output path is a Path object."""
        if isinstance(v, str):
            return Path(v)
        return v

    @property
    def search_api_key(self) -> str | None:
        """Get search API key (alias for tavily_api_key)."""
        return self.tavily_api_key

    def validate_required_config(self) -> None:
        """Validate that all required configuration is present."""
        # Validate based on selected provider
        if self.llm_provider == "openai":
            if not self.openai_api_key or self.openai_api_key == "your-api-key-here":
                raise ValueError(
                    "OPENAI_API_KEY is required when using OpenAI provider. "
                    "Set it in .env file or environment variable."
                )
        elif self.llm_provider == "groq":
            if not self.groq_api_key or self.groq_api_key == "your-groq-api-key-here":
                raise ValueError(
                    "GROQ_API_KEY is required when using Groq provider. "
                    "Set it in .env file or environment variable."
                )
        else:
            raise ValueError(f"Unknown LLM provider: {self.llm_provider}")

    def create_output_directory(self) -> None:
        """Create output directory if it doesn't exist."""
        self.output_path.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    """
    Get application settings instance.

    Returns:
        Configured Settings instance

    Raises:
        ValueError: If required configuration is missing or invalid
    """
    settings = Settings()
    settings.validate_required_config()
    return settings
