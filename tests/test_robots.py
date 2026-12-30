"""Tests for robots.txt compliance."""

import pytest
from unittest.mock import AsyncMock, patch
import httpx

from lead_enrichment.crawler.robots import RobotsManager, RobotsPolicy


@pytest.fixture
def robots_manager():
    """Create robots manager instance."""
    return RobotsManager(default_user_agent="TestBot/1.0")


@pytest.mark.asyncio
async def test_robots_allows_all_when_404(robots_manager):
    """Test that missing robots.txt allows all URLs."""
    mock_response = httpx.Response(status_code=404, text="")
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response):
        policy = await robots_manager.get_policy("example.com")
        
        assert policy.is_allowed("https://example.com/page1")
        assert policy.is_allowed("https://example.com/page2")


@pytest.mark.asyncio
async def test_robots_respects_disallow_rules(robots_manager):
    """Test that disallow rules are respected."""
    robots_content = """
User-agent: *
Disallow: /admin/
Disallow: /private/
Allow: /public/
"""
    mock_response = httpx.Response(status_code=200, text=robots_content)
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response):
        policy = await robots_manager.get_policy("example.com")
        
        assert policy.is_allowed("https://example.com/public/page")
        assert not policy.is_allowed("https://example.com/admin/panel")
        assert not policy.is_allowed("https://example.com/private/data")


@pytest.mark.asyncio
async def test_robots_caches_policies(robots_manager):
    """Test that robots policies are cached."""
    robots_content = "User-agent: *\nDisallow: /admin/"
    mock_response = httpx.Response(status_code=200, text=robots_content)
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response) as mock_get:
        # First call - should fetch
        policy1 = await robots_manager.get_policy("example.com")
        
        # Second call - should use cache
        policy2 = await robots_manager.get_policy("example.com")
        
        # HTTP get should only be called once
        assert mock_get.call_count == 1
        assert policy1.domain == policy2.domain


@pytest.mark.asyncio
async def test_robots_extracts_crawl_delay(robots_manager):
    """Test crawl-delay extraction from robots.txt."""
    robots_content = """
User-agent: *
Crawl-delay: 2.5
Disallow: /admin/
"""
    mock_response = httpx.Response(status_code=200, text=robots_content)
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response):
        policy = await robots_manager.get_policy("example.com")
        
        assert policy.crawl_delay == 2.5
        assert policy.get_crawl_delay() == 2.5


@pytest.mark.asyncio
async def test_robots_handles_malformed_content(robots_manager):
    """Test handling of malformed robots.txt."""
    robots_content = "This is not valid robots.txt format!!!\n@#$%^&*()"
    mock_response = httpx.Response(status_code=200, text=robots_content)
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response):
        policy = await robots_manager.get_policy("example.com")
        
        # Should still work, defaulting to permissive
        assert policy.is_allowed("https://example.com/page")


@pytest.mark.asyncio
async def test_robots_handles_network_error(robots_manager):
    """Test graceful handling of network errors."""
    with patch('httpx.AsyncClient.get', side_effect=httpx.NetworkError("Connection failed")):
        policy = await robots_manager.get_policy("example.com")
        
        # Should default to allowing all on error
        assert policy.is_allowed("https://example.com/page")


@pytest.mark.asyncio
async def test_robots_handles_timeout(robots_manager):
    """Test handling of request timeout."""
    with patch('httpx.AsyncClient.get', side_effect=httpx.TimeoutException("Timeout")):
        policy = await robots_manager.get_policy("example.com")
        
        # Should default to allowing all on timeout
        assert policy.is_allowed("https://example.com/page")


@pytest.mark.asyncio
async def test_is_url_allowed_convenience_method(robots_manager):
    """Test convenience method for checking URLs."""
    robots_content = "User-agent: *\nDisallow: /private/"
    mock_response = httpx.Response(status_code=200, text=robots_content)
    
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock, return_value=mock_response):
        allowed = await robots_manager.is_url_allowed("https://example.com/public/page")
        disallowed = await robots_manager.is_url_allowed("https://example.com/private/page")
        
        assert allowed is True
        assert disallowed is False


def test_robots_policy_expiration():
    """Test robots policy expiration."""
    import urllib.robotparser
    from datetime import timedelta
    
    parser = urllib.robotparser.RobotFileParser()
    parser.parse([])
    
    policy = RobotsPolicy(domain="example.com", parser=parser)
    
    # Fresh policy should not be expired
    assert not policy.is_expired()
    
    # Simulate old fetch time
    policy.fetched_at = policy.fetched_at - timedelta(hours=25)
    assert policy.is_expired()


def test_robots_cache_clear(robots_manager):
    """Test cache clearing."""
    import urllib.robotparser
    
    parser = urllib.robotparser.RobotFileParser()
    parser.parse([])
    policy = RobotsPolicy(domain="example.com", parser=parser)
    
    robots_manager._cache["example.com"] = policy
    assert len(robots_manager._cache) == 1
    
    robots_manager.clear_cache()
    assert len(robots_manager._cache) == 0
