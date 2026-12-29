"""Intelligent page discovery and URL prioritization."""

from collections import defaultdict

from bs4 import BeautifulSoup
from playwright.async_api import Page
from pydantic import HttpUrl

from lead_enrichment.crawler.url_utils import (
    calculate_url_priority,
    is_internal_link,
    normalize_url,
    resolve_url,
    should_exclude_url,
)
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class PageDiscovery:
    """Discovers and prioritizes internal pages for crawling."""

    def __init__(self, homepage_url: HttpUrl | str, max_pages: int):
        """
        Initialize page discovery.

        Args:
            homepage_url: Starting homepage URL
            max_pages: Maximum pages to discover
        """
        self.homepage_url = str(homepage_url)
        self.max_pages = max_pages
        self.discovered_urls: set[str] = set()
        self.url_priorities: dict[str, int] = {}
        self.visited_urls: set[str] = set()

    def discover_links_from_html(self, html: str, current_url: str) -> list[str]:
        """
        Discover internal links from HTML content.

        Args:
            html: HTML content
            current_url: Current page URL

        Returns:
            List of discovered internal URLs
        """
        soup = BeautifulSoup(html, "html.parser")
        discovered = []

        for link_tag in soup.find_all("a", href=True):
            href = link_tag.get("href", "")
            anchor_text = link_tag.get_text(strip=True)

            # Resolve and validate URL
            resolved = resolve_url(current_url, href)
            if not resolved:
                continue

            # Check if internal and not excluded
            if not is_internal_link(self.homepage_url, resolved):
                continue

            if should_exclude_url(resolved):
                continue

            # Normalize URL
            normalized = normalize_url(resolved)

            # Skip if already discovered
            if normalized in self.discovered_urls or normalized in self.visited_urls:
                continue

            # Calculate priority
            priority = calculate_url_priority(normalized, anchor_text)

            discovered.append(normalized)
            self.discovered_urls.add(normalized)
            self.url_priorities[normalized] = priority

            logger.debug(f"Discovered: {normalized} (priority: {priority})")

        return discovered

    async def discover_links_from_page(self, page: Page) -> list[str]:
        """
        Discover internal links from a Playwright page.

        Args:
            page: Playwright page

        Returns:
            List of discovered internal URLs
        """
        try:
            html = await page.content()
            current_url = page.url
            return self.discover_links_from_html(html, current_url)
        except Exception as e:
            logger.warning(f"Error discovering links from page: {e}")
            return []

    def get_next_urls_to_crawl(self, limit: int | None = None) -> list[str]:
        """
        Get next URLs to crawl in priority order.

        Args:
            limit: Maximum number of URLs to return

        Returns:
            List of URLs sorted by priority
        """
        # Get uncrawled URLs
        uncrawled = self.discovered_urls - self.visited_urls

        # Sort by priority (highest first)
        sorted_urls = sorted(
            uncrawled,
            key=lambda url: self.url_priorities.get(url, 0),
            reverse=True,
        )

        if limit:
            return sorted_urls[:limit]
        return sorted_urls

    def mark_visited(self, url: str) -> None:
        """
        Mark a URL as visited.

        Args:
            url: URL to mark as visited
        """
        normalized = normalize_url(url)
        self.visited_urls.add(normalized)
        self.discovered_urls.discard(normalized)

    def should_continue_crawling(self) -> bool:
        """
        Check if should continue crawling.

        Returns:
            True if should continue
        """
        total_crawled = len(self.visited_urls)
        has_more_urls = len(self.discovered_urls) > 0

        if total_crawled >= self.max_pages:
            logger.debug(f"Reached max pages limit: {self.max_pages}")
            return False

        return has_more_urls

    def get_statistics(self) -> dict[str, int]:
        """
        Get discovery statistics.

        Returns:
            Dictionary with statistics
        """
        return {
            "discovered": len(self.discovered_urls) + len(self.visited_urls),
            "visited": len(self.visited_urls),
            "pending": len(self.discovered_urls),
        }
