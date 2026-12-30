"""Robots.txt compliance and policy management."""

import urllib.parse
import urllib.robotparser
from datetime import datetime, timedelta

import httpx

from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class RobotsPolicy:
    """Cached robots.txt policy for a domain."""

    def __init__(
        self,
        domain: str,
        parser: urllib.robotparser.RobotFileParser,
        crawl_delay: float | None = None,
    ):
        """
        Initialize robots policy.

        Args:
            domain: Domain this policy applies to
            parser: Configured robot file parser
            crawl_delay: Crawl delay in seconds (if specified)
        """
        self.domain = domain
        self.parser = parser
        self.crawl_delay = crawl_delay
        self.fetched_at = datetime.now()
        self.cache_duration = timedelta(hours=24)

    def is_allowed(self, url: str, user_agent: str = "*") -> bool:
        """
        Check if URL can be fetched.

        Args:
            url: URL to check
            user_agent: User agent string

        Returns:
            True if URL is allowed
        """
        try:
            return self.parser.can_fetch(user_agent, url)
        except Exception as e:
            logger.warning(f"Error checking robots.txt permission: {e}")
            # Conservative default: allow if checking fails
            return True

    def is_expired(self) -> bool:
        """Check if cached policy is expired."""
        return datetime.now() - self.fetched_at > self.cache_duration

    def get_crawl_delay(self, user_agent: str = "*") -> float:
        """
        Get crawl delay for user agent.

        Args:
            user_agent: User agent string

        Returns:
            Crawl delay in seconds (0 if not specified)
        """
        if self.crawl_delay is not None:
            return self.crawl_delay

        # Try to get from parser
        try:
            delay = self.parser.crawl_delay(user_agent)
            return float(delay) if delay else 0.0
        except Exception:
            return 0.0


class RobotsManager:
    """Manages robots.txt policies with caching."""

    def __init__(self, default_user_agent: str = "*"):
        """
        Initialize robots manager.

        Args:
            default_user_agent: Default user agent for robots.txt checks
        """
        self.default_user_agent = default_user_agent
        self._cache: dict[str, RobotsPolicy] = {}

    async def get_policy(self, domain: str, timeout: int = 10) -> RobotsPolicy:
        """
        Get robots.txt policy for a domain (cached).

        Args:
            domain: Domain to get policy for
            timeout: Request timeout in seconds

        Returns:
            Robots policy (may be permissive default if fetch fails)
        """
        # Check cache
        if domain in self._cache:
            policy = self._cache[domain]
            if not policy.is_expired():
                logger.debug(f"Using cached robots.txt for {domain}")
                return policy

        # Fetch new policy
        logger.info(f"Fetching robots.txt for {domain}")
        policy = await self._fetch_policy(domain, timeout)
        self._cache[domain] = policy
        return policy

    async def _fetch_policy(self, domain: str, timeout: int) -> RobotsPolicy:
        """
        Fetch and parse robots.txt.

        Args:
            domain: Domain to fetch from
            timeout: Request timeout

        Returns:
            Robots policy (permissive default on error)
        """
        # Normalize domain
        if not domain.startswith("http"):
            domain = f"https://{domain}"

        parsed = urllib.parse.urlparse(domain)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = f"{base_url}/robots.txt"

        # Create parser
        parser = urllib.robotparser.RobotFileParser()
        parser.set_url(robots_url)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(robots_url, follow_redirects=True)

                if response.status_code == 200:
                    # Parse robots.txt content
                    content = response.text
                    parser.parse(content.splitlines())

                    # Extract crawl delay if present
                    crawl_delay = self._extract_crawl_delay(content)

                    logger.info(f"Successfully fetched robots.txt from {robots_url}")
                    return RobotsPolicy(
                        domain=parsed.netloc,
                        parser=parser,
                        crawl_delay=crawl_delay,
                    )
                elif response.status_code == 404:
                    # No robots.txt means everything is allowed
                    logger.debug(f"No robots.txt found at {robots_url} (allowing all)")
                    parser.parse([])  # Empty rules = allow all
                    return RobotsPolicy(domain=parsed.netloc, parser=parser)
                else:
                    logger.warning(
                        f"Unexpected status {response.status_code} for {robots_url}"
                    )
                    # Conservative: allow all on error
                    parser.parse([])
                    return RobotsPolicy(domain=parsed.netloc, parser=parser)

        except (httpx.TimeoutException, httpx.NetworkError) as e:
            logger.warning(f"Network error fetching robots.txt from {robots_url}: {e}")
            # Conservative: allow all on network error
            parser.parse([])
            return RobotsPolicy(domain=parsed.netloc, parser=parser)

        except Exception as e:
            logger.error(f"Error fetching robots.txt from {robots_url}: {e}")
            # Conservative: allow all on error
            parser.parse([])
            return RobotsPolicy(domain=parsed.netloc, parser=parser)

    def _extract_crawl_delay(self, robots_content: str) -> float | None:
        """
        Extract crawl-delay directive from robots.txt.

        Args:
            robots_content: Raw robots.txt content

        Returns:
            Crawl delay in seconds, or None if not specified
        """
        for line in robots_content.splitlines():
            line = line.strip().lower()
            if line.startswith("crawl-delay:"):
                try:
                    delay_str = line.split(":", 1)[1].strip()
                    delay = float(delay_str)
                    logger.debug(f"Found crawl-delay: {delay}s")
                    return delay
                except (ValueError, IndexError):
                    continue
        return None

    def clear_cache(self) -> None:
        """Clear all cached policies."""
        self._cache.clear()
        logger.debug("Cleared robots.txt cache")

    async def is_url_allowed(
        self,
        url: str,
        user_agent: str | None = None,
        timeout: int = 10,
    ) -> bool:
        """
        Check if URL is allowed by robots.txt.

        Args:
            url: URL to check
            user_agent: User agent (uses default if None)
            timeout: Request timeout

        Returns:
            True if URL is allowed
        """
        try:
            parsed = urllib.parse.urlparse(url)
            domain = parsed.netloc

            if not domain:
                logger.warning(f"Cannot extract domain from URL: {url}")
                return True  # Conservative default

            policy = await self.get_policy(domain, timeout)
            agent = user_agent or self.default_user_agent

            return policy.is_allowed(url, agent)

        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {e}")
            return True  # Conservative default: allow on error
