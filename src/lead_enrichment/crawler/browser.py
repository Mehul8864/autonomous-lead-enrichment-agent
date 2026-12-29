"""Playwright-based browser automation for web crawling."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright
from pydantic import HttpUrl

from lead_enrichment.config import Settings
from lead_enrichment.exceptions import CrawlingError, PageRetrievalError
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class BrowserManager:
    """Manages Playwright browser lifecycle and page operations."""

    def __init__(self, settings: Settings):
        """
        Initialize browser manager.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    async def start(self) -> None:
        """Start Playwright and launch browser."""
        try:
            logger.debug("Starting Playwright")
            self._playwright = await async_playwright().start()

            logger.debug(f"Launching Chromium (headless={self.settings.browser_headless})")
            self._browser = await self._playwright.chromium.launch(
                headless=self.settings.browser_headless,
            )
            logger.info("Browser started successfully")
        except Exception as e:
            raise CrawlingError(f"Failed to start browser: {e}") from e

    async def close(self) -> None:
        """Close browser and Playwright."""
        if self._browser:
            try:
                await self._browser.close()
                logger.debug("Browser closed")
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")

        if self._playwright:
            try:
                await self._playwright.stop()
                logger.debug("Playwright stopped")
            except Exception as e:
                logger.warning(f"Error stopping Playwright: {e}")

    @asynccontextmanager
    async def new_context(self) -> AsyncIterator[BrowserContext]:
        """
        Create a new browser context.

        Yields:
            Browser context

        Raises:
            CrawlingError: If browser is not started
        """
        if not self._browser:
            raise CrawlingError("Browser not started")

        context = await self._browser.new_context(
            user_agent=self.settings.user_agent,
            viewport={"width": 1920, "height": 1080},
            java_script_enabled=True,
        )
        try:
            yield context
        finally:
            try:
                await context.close()
            except Exception as e:
                logger.warning(f"Error closing context: {e}")

    async def navigate_to_page(
        self,
        context: BrowserContext,
        url: HttpUrl | str,
    ) -> tuple[Page, str, int | None]:
        """
        Navigate to a URL and return the page, final URL, and status code.

        Args:
            context: Browser context
            url: URL to navigate to

        Returns:
            Tuple of (page, final_url, status_code)

        Raises:
            PageRetrievalError: If navigation fails
        """
        url_str = str(url)
        page = await context.new_page()

        try:
            logger.debug(f"Navigating to {url_str}")
            response = await page.goto(
                url_str,
                wait_until="domcontentloaded",
                timeout=self.settings.request_timeout * 1000,
            )

            # Wait a bit for dynamic content
            try:
                await page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                # NetworkIdle may timeout on pages with continuous requests
                logger.debug(f"NetworkIdle timeout for {url_str}, continuing anyway")

            final_url = page.url
            status_code = response.status if response else None

            logger.debug(f"Successfully loaded {url_str} (status: {status_code})")
            return page, final_url, status_code

        except asyncio.TimeoutError as e:
            await page.close()
            raise PageRetrievalError(f"Timeout navigating to {url_str}") from e
        except Exception as e:
            await page.close()
            raise PageRetrievalError(f"Failed to navigate to {url_str}: {e}") from e

    async def get_page_content(self, page: Page) -> tuple[str, str | None]:
        """
        Get page HTML content and title.

        Args:
            page: Playwright page

        Returns:
            Tuple of (html_content, title)
        """
        try:
            html = await page.content()
            title = await page.title()
            return html, title
        except Exception as e:
            logger.warning(f"Error getting page content: {e}")
            return "", None

    async def close_page(self, page: Page) -> None:
        """
        Close a page safely.

        Args:
            page: Page to close
        """
        try:
            await page.close()
        except Exception as e:
            logger.warning(f"Error closing page: {e}")
