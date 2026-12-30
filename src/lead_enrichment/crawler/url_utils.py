"""URL manipulation and validation utilities."""

import re
from urllib.parse import urljoin, urlparse, urlunparse

from pydantic import HttpUrl


def normalize_url(url: str) -> str:
    """
    Normalize a URL by removing fragments and standardizing format.

    Args:
        url: URL to normalize

    Returns:
        Normalized URL string
    """
    parsed = urlparse(url)

    # Remove fragment
    normalized = urlunparse(
        (
            parsed.scheme,
            parsed.netloc.lower(),
            parsed.path or "/",
            parsed.params,
            parsed.query,
            "",  # No fragment
        )
    )

    # Remove trailing slash if not root
    if normalized.endswith("/") and len(parsed.path) > 1:
        normalized = normalized.rstrip("/")

    return normalized


def get_domain(url: HttpUrl | str) -> str:
    """
    Extract domain from URL.

    Args:
        url: URL to extract from

    Returns:
        Domain string (e.g., "example.com")
    """
    parsed = urlparse(str(url))
    return parsed.netloc.lower()


def get_base_domain(url: HttpUrl | str) -> str:
    """
    Extract base registrable domain (e.g., "example.com" from "sub.example.com").

    Args:
        url: URL to extract from

    Returns:
        Base domain string
    """
    domain = get_domain(url)

    # Simple heuristic: take last two parts
    # (doesn't handle .co.uk etc., but sufficient for our use)
    parts = domain.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return domain


def is_same_domain(url1: HttpUrl | str, url2: HttpUrl | str) -> bool:
    """
    Check if two URLs are from the same base domain.

    Args:
        url1: First URL
        url2: Second URL

    Returns:
        True if same base domain
    """
    return get_base_domain(url1) == get_base_domain(url2)


def is_internal_link(base_url: HttpUrl | str, link: str) -> bool:
    """
    Check if a link is internal relative to base URL.

    Args:
        base_url: Base URL to compare against
        link: Link to check

    Returns:
        True if internal link
    """
    if not link or link.startswith("#") or link.startswith("javascript:"):
        return False

    # Resolve relative URLs
    full_url = urljoin(str(base_url), link)
    return is_same_domain(base_url, full_url)


def resolve_url(base_url: str, link: str) -> str | None:
    """
    Resolve a potentially relative URL against a base URL.

    Args:
        base_url: Base URL
        link: Link to resolve

    Returns:
        Absolute URL or None if invalid
    """
    if not link or link.startswith("#") or link.startswith("javascript:"):
        return None

    try:
        resolved = urljoin(base_url, link)
        # Basic validation
        parsed = urlparse(resolved)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return resolved
    except Exception:
        pass

    return None


def should_exclude_url(url: str) -> bool:
    """
    Check if URL should be excluded from crawling.

    Args:
        url: URL to check

    Returns:
        True if URL should be excluded
    """
    exclude_patterns = [
        r"\.(pdf|jpg|jpeg|png|gif|svg|css|js|ico|woff|woff2|ttf|eot)$",
        r"/(login|signin|signup|register|logout)",
        r"/(auth|oauth)",
        r"/api/",
        r"#",
    ]

    url_lower = url.lower()
    for pattern in exclude_patterns:
        if re.search(pattern, url_lower):
            return True

    return False


def calculate_url_priority(url: str, anchor_text: str = "") -> int:
    """
    Calculate priority score for URL based on relevance.

    Higher scores indicate higher priority for crawling.

    Args:
        url: URL to score
        anchor_text: Link anchor text

    Returns:
        Priority score (0-100)
    """
    score = 0
    url_lower = url.lower()
    text_lower = anchor_text.lower()

    # High-priority paths
    high_priority_paths = [
        "/about",
        "/team",
        "/leadership",
        "/company",
        "/contact",
        "/founders",
        "/our-team",
        "/about-us",
        "/contact-us",
    ]

    for path in high_priority_paths:
        if path in url_lower:
            score += 50
            break

    # Medium-priority paths
    medium_priority_paths = [
        "/product",
        "/solutions",
        "/careers",
        "/pricing",
    ]

    for path in medium_priority_paths:
        if path in url_lower:
            score += 30
            break

    # Anchor text relevance
    relevant_keywords = [
        "about",
        "team",
        "leadership",
        "company",
        "contact",
        "founders",
        "our team",
        "meet the team",
        "who we are",
    ]

    for keyword in relevant_keywords:
        if keyword in text_lower:
            score += 20
            break

    # Penalize deep URLs
    path_depth = url.count("/") - 2  # Subtract scheme and domain
    score -= path_depth * 5

    # Penalize query parameters
    if "?" in url:
        score -= 10

    return max(0, min(100, score))
