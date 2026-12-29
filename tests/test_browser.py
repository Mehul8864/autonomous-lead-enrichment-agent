"""Tests for browser automation."""

import pytest

from lead_enrichment.config import Settings
from lead_enrichment.crawler.browser import BrowserManager
from lead_enrichment.exceptions import CrawlingError


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings with mocked API key."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-for-browser-tests")
    return Settings()


def test_browser_manager_creation(test_settings):
    """Test creating a browser manager."""
    manager = BrowserManager(test_settings)
    assert manager.settings == test_settings
    assert manager._browser is None
    assert manager._playwright is None


def test_browser_manager_requires_started(test_settings):
    """Test that operations require started browser."""
    import asyncio

    async def _test():
        manager = BrowserManager(test_settings)
        # Should raise error when creating context without starting
        with pytest.raises(CrawlingError, match="Browser not started"):
            async with manager.new_context():
                pass

    asyncio.run(_test())


# Note: Full browser tests with actual Playwright are in integration tests
# These unit tests focus on the manager logic and error handling
