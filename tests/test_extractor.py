"""Tests for intelligence extractor."""

import pytest

from lead_enrichment.config import Settings
from lead_enrichment.llm.extractor import IntelligenceExtractor


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-12345")
    return Settings()


def test_extractor_creation(test_settings):
    """Test creating intelligence extractor."""
    extractor = IntelligenceExtractor(test_settings)
    assert extractor.settings == test_settings
    assert extractor.llm_client is not None


def test_extractor_imports():
    """Test that extractor imports work."""
    from lead_enrichment.llm import IntelligenceExtractor

    assert IntelligenceExtractor is not None


# Integration tests with actual API calls would go here, but are mocked
# or run separately to avoid requiring API keys in CI/CD
