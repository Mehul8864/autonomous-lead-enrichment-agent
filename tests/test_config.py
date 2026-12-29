"""Tests for configuration management."""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from lead_enrichment.config import Settings


def test_settings_defaults():
    """Test that Settings has sensible defaults."""
    # Set minimal required config
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    
    settings = Settings()
    
    assert settings.openai_model == "gpt-4o-mini"
    assert settings.log_level == "INFO"
    assert settings.browser_headless is True
    assert settings.request_timeout == 30
    assert settings.max_pages_per_domain == 10
    assert settings.max_concurrent_domains == 3
    assert settings.max_context_tokens == 100000
    assert settings.output_path == Path("output")
    
    # Cleanup
    del os.environ["OPENAI_API_KEY"]


def test_settings_missing_api_key():
    """Test that missing API key raises appropriate error."""
    # Ensure no API key in environment
    os.environ.pop("OPENAI_API_KEY", None)
    
    with pytest.raises(ValidationError):
        Settings()


def test_settings_invalid_log_level():
    """Test that invalid log level is rejected."""
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    os.environ["LOG_LEVEL"] = "INVALID"
    
    with pytest.raises(ValidationError) as exc_info:
        Settings()
    
    assert "log_level" in str(exc_info.value).lower()
    
    # Cleanup
    del os.environ["OPENAI_API_KEY"]
    del os.environ["LOG_LEVEL"]


def test_settings_valid_log_levels():
    """Test that all valid log levels are accepted."""
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    
    valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    
    for level in valid_levels:
        os.environ["LOG_LEVEL"] = level
        settings = Settings()
        assert settings.log_level == level
    
    # Cleanup
    del os.environ["OPENAI_API_KEY"]
    del os.environ["LOG_LEVEL"]


def test_settings_timeout_bounds():
    """Test request timeout validation bounds."""
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    
    # Too low
    os.environ["REQUEST_TIMEOUT"] = "2"
    with pytest.raises(ValidationError):
        Settings()
    
    # Too high
    os.environ["REQUEST_TIMEOUT"] = "400"
    with pytest.raises(ValidationError):
        Settings()
    
    # Valid
    os.environ["REQUEST_TIMEOUT"] = "60"
    settings = Settings()
    assert settings.request_timeout == 60
    
    # Cleanup
    del os.environ["OPENAI_API_KEY"]
    del os.environ["REQUEST_TIMEOUT"]


def test_validate_required_config():
    """Test that validate_required_config catches invalid API keys."""
    os.environ["OPENAI_API_KEY"] = "your-api-key-here"
    
    settings = Settings()
    
    with pytest.raises(ValueError) as exc_info:
        settings.validate_required_config()
    
    assert "OPENAI_API_KEY" in str(exc_info.value)
    
    # Cleanup
    del os.environ["OPENAI_API_KEY"]
