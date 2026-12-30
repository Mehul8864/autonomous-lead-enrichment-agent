"""Tests for configuration management."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lead_enrichment.config import Settings


def test_settings_defaults(monkeypatch, tmp_path):
    """Test that Settings has sensible defaults."""
    # Set minimal required config (Groq as default)
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    # Clear any override for token limits
    monkeypatch.delenv("GROQ_MAX_TOKENS_PER_REQUEST", raising=False)
    # Change to temporary directory to avoid loading project .env file
    monkeypatch.chdir(tmp_path)

    settings = Settings()

    assert settings.llm_provider == "groq"
    assert settings.groq_model == "openai/gpt-oss-120b"
    assert settings.openai_model == "gpt-4o-mini"
    assert settings.log_level == "INFO"
    assert settings.browser_headless is True
    assert settings.request_timeout == 30
    assert settings.max_pages_per_domain == 10
    assert settings.max_concurrent_domains == 3
    assert settings.groq_max_concurrent_domains == 1
    assert settings.max_context_tokens == 100000
    assert settings.groq_max_tokens_per_request == 5000
    assert settings.output_path == Path("output")


def test_settings_missing_api_key(monkeypatch, tmp_path):
    """Test that missing API key raises appropriate error."""
    # Test with OpenAI provider
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)

    settings = Settings()
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        settings.validate_required_config()

    # Test with Groq provider
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    settings = Settings()
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        settings.validate_required_config()


def test_settings_invalid_log_level(monkeypatch, tmp_path):
    """Test that invalid log level is rejected."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    monkeypatch.setenv("LOG_LEVEL", "INVALID")
    # Change to temporary directory to avoid loading project .env file
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValidationError) as exc_info:
        Settings()

    assert "log_level" in str(exc_info.value).lower()


def test_settings_valid_log_levels(monkeypatch, tmp_path):
    """Test that all valid log levels are accepted."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    # Change to temporary directory to avoid loading project .env file
    monkeypatch.chdir(tmp_path)

    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

    for level in valid_levels:
        monkeypatch.setenv("LOG_LEVEL", level)
        settings = Settings()
        assert settings.log_level == level


def test_settings_timeout_bounds(monkeypatch, tmp_path):
    """Test request timeout validation bounds."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    # Change to temporary directory to avoid loading project .env file
    monkeypatch.chdir(tmp_path)

    # Too low
    monkeypatch.setenv("REQUEST_TIMEOUT", "2")
    with pytest.raises(ValidationError):
        Settings()

    # Too high
    monkeypatch.setenv("REQUEST_TIMEOUT", "400")
    with pytest.raises(ValidationError):
        Settings()

    # Valid
    monkeypatch.setenv("REQUEST_TIMEOUT", "60")
    settings = Settings()
    assert settings.request_timeout == 60


def test_validate_required_config(monkeypatch, tmp_path):
    """Test that validate_required_config catches invalid API keys."""
    # Test OpenAI provider with placeholder
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "your-api-key-here")
    # Change to temporary directory to avoid loading project .env file
    monkeypatch.chdir(tmp_path)

    settings = Settings()

    with pytest.raises(ValueError) as exc_info:
        settings.validate_required_config()

    assert "OPENAI_API_KEY" in str(exc_info.value)

    # Test Groq provider with placeholder
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "your-groq-api-key-here")

    settings = Settings()

    with pytest.raises(ValueError) as exc_info:
        settings.validate_required_config()

    assert "GROQ_API_KEY" in str(exc_info.value)


def test_groq_specific_config(monkeypatch, tmp_path):
    """Test Groq-specific configuration fields."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    monkeypatch.setenv("GROQ_MAX_TOKENS_PER_REQUEST", "5000")
    monkeypatch.setenv("GROQ_MAX_CONCURRENT_DOMAINS", "2")
    monkeypatch.chdir(tmp_path)

    settings = Settings()

    assert settings.groq_max_tokens_per_request == 5000
    assert settings.groq_max_concurrent_domains == 2


def test_concurrency_config_independence(monkeypatch, tmp_path):
    """Test that OpenAI and Groq concurrency settings are independent."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    monkeypatch.setenv("MAX_CONCURRENT_DOMAINS", "5")
    monkeypatch.setenv("GROQ_MAX_CONCURRENT_DOMAINS", "1")
    monkeypatch.chdir(tmp_path)

    settings = Settings()

    # Should respect both settings independently
    assert settings.max_concurrent_domains == 5
    assert settings.groq_max_concurrent_domains == 1
