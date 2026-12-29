"""Main crawler orchestration with resilience and multi-domain support."""

import asyncio
import time
from urllib.parse import urlparse

from pydantic import HttpUrl

from lead_enrichment.config import Settings
from lead_enrichment.crawler.browser import BrowserManager
from lead_enrichment.crawler.models import CrawlResult, CrawlStatus, FailedPage
from lead_enrichment.crawler.page_discovery import PageDiscovery
from lead_enrichment.exceptions import CrawlingError, PageRetrievalError
from lead_enrichment.extraction.content_processor import process_html_to_crawled_page
from lead_enrichment.extraction.token_optimizer import optimize_content_for_tokens
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class WebCrawler:
    """Autonomous web crawler with intelligent page discovery."""

    def __init__(self, settings: Settings):
        """
        Initialize crawler.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.browser_manager = BrowserManager(settings)

    async def crawl_domain(self, domain: str) -> CrawlResult:
        """
        Crawl a single domain.

        Args:
            domain: Domain to crawl (e.g., "example.com")

        Returns:
            CrawlResult with discovered pages and content
        """
        start_time = time.time()

        # Normalize domain to URL
        if not domain.startswith("http"):
            homepage_url = f"https://{domain}"
        else:
            homepage_url = domain
            parsed = urlparse(domain)
            domain = parsed.netloc

        logger.info(f"Starting crawl of {domain}")

        result = CrawlResult(
            domain=domain,
            homepage_url=homepage_url,
            status=CrawlStatus.IN_PROGRESS,
        )

        try:
            # Initialize page discovery
            discovery = PageDiscovery(homepage_url, self.settings.max_pages_per_domain)

            # Crawl homepage first
            await self._crawl_page(homepage_url, homepage_url, result, discovery)

            # Crawl discovered pages in priority order
            crawl_count = 1
            while discovery.should_continue_crawling() and crawl_count < self.settings.max_pages_per_domain:
                next_urls = discovery.get_next_urls_to_crawl(limit=5)
                if not next_urls:
                    break

                for url in next_urls:
                    if crawl_count >= self.settings.max_pages_per_domain:
                        break

                    await asyncio.sleep(self.settings.crawl_delay_seconds)
                    await self._crawl_page(url, homepage_url, result, discovery)
                    crawl_count += 1

            # Update status
            if len(result.successfully_crawled_pages) > 0:
                if len(result.failed_pages) > 0:
                    result.status = CrawlStatus.PARTIAL
                else:
                    result.status = CrawlStatus.COMPLETED
            else:
                result.status = CrawlStatus.FAILED
                result.add_warning("No pages successfully crawled")

        except Exception as e:
            logger.error(f"Critical error crawling {domain}: {e}")
            result.status = CrawlStatus.FAILED
            result.add_warning(f"Crawl failed: {str(e)}")

        # Finalize result
        result.total_pages = len(result.successfully_crawled_pages) + len(result.failed_pages)
        result.crawl_duration = time.time() - start_time
        result.discovered_urls = list(discovery.discovered_urls.union(discovery.visited_urls))

        logger.info(
            f"Completed crawl of {domain}: "
            f"{len(result.successfully_crawled_pages)} successful, "
            f"{len(result.failed_pages)} failed "
            f"in {result.crawl_duration:.1f}s"
        )

        return result

    async def _crawl_page(
        self,
        url: str,
        base_url: str,
        result: CrawlResult,
        discovery: PageDiscovery,
    ) -> None:
        """
        Crawl a single page with error handling.

        Args:
            url: URL to crawl
            base_url: Base homepage URL
            result: CrawlResult to update
            discovery: PageDiscovery instance
        """
        logger.debug(f"Crawling {url}")
        discovery.mark_visited(url)

        try:
            async with self.browser_manager.new_context() as context:
                page, final_url, status_code = await self.browser_manager.navigate_to_page(
                    context, url
                )

                try:
                    # Get content
                    html, title = await self.browser_manager.get_page_content(page)

                    # Process HTML
                    crawled_page = process_html_to_crawled_page(
                        html,
                        url,
                        final_url,
                        title,
                        status_code,
                    )

                    result.successfully_crawled_pages.append(crawled_page)

                    # Discover more links
                    new_links = await discovery.discover_links_from_page(page)
                    if new_links:
                        logger.debug(f"Discovered {len(new_links)} new links from {url}")

                finally:
                    await self.browser_manager.close_page(page)

        except PageRetrievalError as e:
            logger.warning(f"Failed to retrieve {url}: {e}")
            result.failed_pages.append(
                FailedPage(
                    url=url,
                    error_message=str(e),
                )
            )
        except Exception as e:
            logger.warning(f"Error crawling {url}: {e}")
            result.failed_pages.append(
                FailedPage(
                    url=url,
                    error_message=f"Unexpected error: {str(e)}",
                )
            )

    async def crawl_multiple_domains(
        self,
        domains: list[str],
    ) -> list[tuple[str, CrawlResult]]:
        """
        Crawl multiple domains sequentially.

        Args:
            domains: List of domains to crawl

        Returns:
            List of (domain, CrawlResult) tuples
        """
        results = []

        try:
            await self.browser_manager.start()

            for domain in domains:
                try:
                    result = await self.crawl_domain(domain)
                    results.append((domain, result))
                except Exception as e:
                    logger.error(f"Failed to crawl {domain}: {e}")
                    # Create failed result
                    parsed_domain = urlparse(domain if "://" in domain else f"https://{domain}")
                    domain_name = parsed_domain.netloc or domain
                    failed_result = CrawlResult(
                        domain=domain_name,
                        homepage_url=domain if "://" in domain else f"https://{domain}",
                        status=CrawlStatus.FAILED,
                    )
                    failed_result.add_warning(f"Critical failure: {str(e)}")
                    results.append((domain, failed_result))

                # Small delay between domains
                if domain != domains[-1]:
                    await asyncio.sleep(self.settings.crawl_delay_seconds * 2)

        finally:
            await self.browser_manager.close()

        return results
