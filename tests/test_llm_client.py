"""Tests for LLM client."""

import pytest
from pydantic import BaseModel

from lead_enrichment.config import Settings
from lead_enrichment.exceptions import LLMExtractionError
from lead_enrichment.llm.client import LLMClient


class SimpleModel(BaseModel):
    """Simple test model."""

    text: str


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings with valid API key."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-12345")
    return Settings()


def test_llm_client_creation(test_settings):
    """Test creating LLM client."""
    client = LLMClient(test_settings)
    assert client.settings == test_settings
    assert client._client is None


def test_llm_client_empty_api_key(monkeypatch):
    """Test that empty API key is caught by validate_required_config."""
    monkeypatch.setenv("OPENAI_API_KEY", "")
    settings = Settings()

    # Empty key will be caught when validate_required_config is called
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        settings.validate_required_config()


def test_llm_client_placeholder_api_key(monkeypatch):
    """Test that placeholder API key raises error on use."""
    monkeypatch.setenv("OPENAI_API_KEY", "your-api-key-here")
    settings = Settings()
    client = LLMClient(settings)

    with pytest.raises(LLMExtractionError, match="placeholder"):
        client._ensure_client()


# Note: Actual API calls are tested with mocking or in live integration tests
# to avoid requiring real API credentials in unit tests


def test_retry_logic_basic():
    """Test retry logic module imports."""
    from lead_enrichment.llm.retry import retry_with_backoff

    assert retry_with_backoff is not None


def test_prompts_build():
    """Test prompt building."""
    from lead_enrichment.llm.prompts import build_extraction_prompt

    prompt = build_extraction_prompt(
        domain="example.com",
        content="Test content",
        source_urls=["https://example.com"],
    )

    assert "example.com" in prompt
    assert "Test content" in prompt
    assert "https://example.com" in prompt
