"""Tavily search client for external information discovery."""

import asyncio
from typing import Any

import httpx

from lead_enrichment.config import Settings
from lead_enrichment.logging_config import get_logger
from lead_enrichment.search.models import SearchResponse, SearchResult

logger = get_logger(__name__)


class SearchClient:
    """Async client for Tavily search API."""

    def __init__(self, settings: Settings):
        """
        Initialize search client.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.api_key = settings.search_api_key
        self.base_url = "https://api.tavily.com"
        self.timeout = settings.request_timeout
        self._client: httpx.AsyncClient | None = None

    def is_available(self) -> bool:
        """
        Check if search is available (API key configured).

        Returns:
            True if search can be used
        """
        return bool(self.api_key and self.api_key != "your-search-api-key")

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def search(
        self,
        query: str,
        max_results: int = 5,
        include_domains: list[str] | None = None,
    ) -> SearchResponse:
        """
        Perform a search query.

        Args:
            query: Search query string
            max_results: Maximum number of results to return
            include_domains: Optional list of domains to focus on (e.g., ["linkedin.com"])

        Returns:
            Search response with results

        Raises:
            ValueError: If search is not available (no API key)
            httpx.HTTPError: If search request fails
        """
        if not self.is_available():
            logger.warning("Search unavailable: no API key configured")
            return SearchResponse(
                query=query,
                results=[],
                total_results=0,
            )

        logger.info(f"Searching: {query}")

        try:
            client = await self._get_client()

            # Build request payload
            payload: dict[str, Any] = {
                "api_key": self.api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",  # Use basic for speed
                "include_answer": False,  # We don't need AI-generated answers
            }

            # Add domain filtering if specified
            if include_domains:
                payload["include_domains"] = include_domains

            # Perform search with retry logic
            response = await self._search_with_retry(client, payload)

            # Parse results
            results = []
            for item in response.get("results", []):
                try:
                    result = SearchResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=item.get("content") or item.get("snippet"),
                        score=item.get("score"),
                    )
                    results.append(result)
                except Exception as e:
                    logger.warning(f"Failed to parse search result: {e}")
                    continue

            logger.info(f"Search returned {len(results)} results")

            return SearchResponse(
                query=query,
                results=results,
                total_results=len(results),
                search_time=response.get("response_time"),
            )

        except httpx.HTTPError as e:
            logger.error(f"Search request failed: {e}")
            # Return empty results instead of failing
            return SearchResponse(
                query=query,
                results=[],
                total_results=0,
            )

    async def _search_with_retry(
        self,
        client: httpx.AsyncClient,
        payload: dict[str, Any],
        max_retries: int = 3,
    ) -> dict[str, Any]:
        """
        Perform search with retry logic for transient failures.

        Args:
            client: HTTP client
            payload: Request payload
            max_retries: Maximum retry attempts

        Returns:
            API response data
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                response = await client.post(
                    f"{self.base_url}/search",
                    json=payload,
                )

                # Check for rate limiting
                if response.status_code == 429:
                    retry_after_str = response.headers.get("Retry-After", "2")
                    try:
                        retry_after = float(retry_after_str)
                    except ValueError:
                        retry_after = 2.0
                    logger.warning(
                        f"Rate limited, waiting {retry_after}s (attempt {attempt + 1}/{max_retries})"
                    )
                    await asyncio.sleep(retry_after)
                    continue

                response.raise_for_status()
                return response.json()

            except (httpx.TimeoutException, httpx.NetworkError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = 2**attempt  # Exponential backoff
                    logger.warning(
                        f"Transient error, retrying in {wait_time}s: {e}"
                    )
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    raise

            except httpx.HTTPStatusError as e:
                # Don't retry client errors (4xx except 429)
                if 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                    logger.error(f"Client error (no retry): {e}")
                    raise
                # Retry server errors (5xx)
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = 2**attempt
                    logger.warning(
                        f"Server error, retrying in {wait_time}s: {e}"
                    )
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    raise

        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError("Search failed after retries")

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
