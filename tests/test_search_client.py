"""Tests for search client."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from lead_enrichment.config import Settings
from lead_enrichment.search.client import SearchClient
from lead_enrichment.search.models import SearchResponse


@pytest.fixture
def settings_with_search():
    """Settings with search API key."""
    return Settings(
        openai_api_key="test-openai-key",
        search_api_key="test-tavily-key",  # Use search_api_key alias
    )


@pytest.fixture
def settings_no_search():
    """Settings without search API key."""
    return Settings(
        openai_api_key="test-openai-key",
        search_api_key=None,
    )


@pytest.mark.asyncio
async def test_search_client_available_with_key(settings_with_search):
    """Test search client reports available when API key is set."""
    client = SearchClient(settings_with_search)
    assert client.is_available() is True


@pytest.mark.asyncio
async def test_search_client_unavailable_without_key(settings_no_search):
    """Test search client reports unavailable without API key."""
    client = SearchClient(settings_no_search)
    assert client.is_available() is False


@pytest.mark.asyncio
async def test_search_returns_empty_when_unavailable(settings_no_search):
    """Test search returns empty results when unavailable."""
    client = SearchClient(settings_no_search)
    response = await client.search("test query")
    
    assert response.query == "test query"
    assert response.results == []
    assert response.total_results == 0


@pytest.mark.asyncio
async def test_search_success(settings_with_search):
    """Test successful search request."""
    client = SearchClient(settings_with_search)
    
    # Ensure client sees the API key as available
    assert client.is_available() is True
    
    mock_response = {
        "results": [
            {
                "title": "Test Result",
                "url": "https://example.com/test",
                "content": "Test snippet content",
                "score": 0.95,
            }
        ],
        "response_time": 0.5,
    }
    
    # Create actual HTTP client and patch it
    await client._get_client()
    
    with patch.object(client, '_search_with_retry', new_callable=AsyncMock) as mock_search:
        mock_search.return_value = mock_response
        
        response = await client.search("test query", max_results=5)
        
        assert response.query == "test query"
        assert len(response.results) == 1
        assert response.results[0].title == "Test Result"
        assert str(response.results[0].url) == "https://example.com/test"
        assert response.results[0].snippet == "Test snippet content"
        assert response.results[0].score == 0.95
    
    await client.close()


@pytest.mark.asyncio
async def test_search_with_domain_filter(settings_with_search):
    """Test search with domain filtering."""
    client = SearchClient(settings_with_search)
    
    # Ensure client is available
    assert client.is_available() is True
    
    # Create HTTP client
    await client._get_client()
    
    mock_json_response = {"results": [], "response_time": 0.3}
    mock_response = MagicMock()
    mock_response.json.return_value = mock_json_response
    mock_response.status_code = 200
    client._client.post = AsyncMock(return_value=mock_response)
    
    await client.search(
        "test query",
        max_results=5,
        include_domains=["linkedin.com"]
    )
    
    # Verify domain filter was included in payload
    call_args = client._client.post.call_args
    payload = call_args.kwargs['json']
    assert payload['include_domains'] == ["linkedin.com"]
    
    await client.close()


@pytest.mark.asyncio
async def test_search_handles_http_error_gracefully(settings_with_search):
    """Test search handles HTTP errors gracefully."""
    client = SearchClient(settings_with_search)
    
    with patch.object(client, '_search_with_retry', side_effect=httpx.HTTPError("Test error")):
        response = await client.search("test query")
        
        # Should return empty results, not raise
        assert response.results == []
        assert response.total_results == 0


@pytest.mark.asyncio
async def test_search_retry_on_rate_limit(settings_with_search):
    """Test search retries on rate limit (429)."""
    client = SearchClient(settings_with_search)
    client._client = AsyncMock(spec=httpx.AsyncClient)
    
    # First response: rate limited
    mock_rate_limit_response = MagicMock()
    mock_rate_limit_response.status_code = 429
    mock_rate_limit_response.headers = {"Retry-After": "0.1"}
    
    # Second response: success
    mock_success_response = MagicMock()
    mock_success_response.status_code = 200
    mock_success_response.json.return_value = {"results": []}
    
    client._client.post = AsyncMock(
        side_effect=[mock_rate_limit_response, mock_success_response]
    )
    
    result = await client._search_with_retry(client._client, {"query": "test"})
    assert result == {"results": []}
    assert client._client.post.call_count == 2


@pytest.mark.asyncio
async def test_search_no_retry_on_client_error(settings_with_search):
    """Test search doesn't retry on 4xx client errors."""
    client = SearchClient(settings_with_search)
    client._client = AsyncMock(spec=httpx.AsyncClient)
    
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Bad request",
        request=MagicMock(),
        response=mock_response,
    )
    
    client._client.post = AsyncMock(return_value=mock_response)
    
    with pytest.raises(httpx.HTTPStatusError):
        await client._search_with_retry(client._client, {"query": "test"}, max_retries=3)
    
    # Should only be called once (no retries)
    assert client._client.post.call_count == 1


@pytest.mark.asyncio
async def test_search_client_close(settings_with_search):
    """Test search client properly closes HTTP client."""
    client = SearchClient(settings_with_search)
    
    # First create a client by calling _get_client
    await client._get_client()
    assert client._client is not None
    
    # Store a reference before close
    http_client = client._client
    http_client.aclose = AsyncMock()
    
    await client.close()
    
    # Verify aclose was called
    http_client.aclose.assert_called_once()
    assert client._client is None
