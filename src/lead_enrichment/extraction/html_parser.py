"""HTML parsing and content extraction using BeautifulSoup and Trafilatura."""

import re

import trafilatura
from bs4 import BeautifulSoup
from bs4.element import Comment

from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def remove_unwanted_elements(soup: BeautifulSoup) -> None:
    """
    Remove unwanted HTML elements in-place.

    Args:
        soup: BeautifulSoup object to clean
    """
    # Remove scripts, styles, and other noise
    for element in soup(["script", "style", "noscript", "svg", "iframe", "canvas"]):
        element.decompose()

    # Remove comments
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    # Remove common navigation and footer elements
    for selector in ["nav", "header", "footer", ".navigation", ".menu", "#menu"]:
        for element in soup.select(selector):
            element.decompose()


def extract_emails_from_html(html: str) -> list[str]:
    """
    Extract email addresses from HTML.

    Args:
        html: HTML content

    Returns:
        List of extracted email addresses
    """
    emails = set()

    # Find mailto links
    soup = BeautifulSoup(html, "html.parser")
    for mailto in soup.find_all("a", href=re.compile(r"^mailto:")):
        href = mailto.get("href", "")
        email = href.replace("mailto:", "").split("?")[0].strip()
        if email and "@" in email:
            emails.add(email.lower())

    # Find email patterns in text
    email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
    found_emails = re.findall(email_pattern, html)
    for email in found_emails:
        emails.add(email.lower())

    return list(emails)


def extract_linkedin_urls_from_html(html: str) -> dict[str, str]:
    """
    Extract LinkedIn profile URLs with associated context (names, titles).

    Args:
        html: HTML content

    Returns:
        Dictionary mapping LinkedIn URLs to their context text
    """
    linkedin_profiles = {}

    soup = BeautifulSoup(html, "html.parser")

    # Find all links to LinkedIn profiles
    for link in soup.find_all("a", href=re.compile(r"linkedin\.com/in/[^/\s]+", re.I)):
        href = link.get("href", "").strip()

        # Normalize LinkedIn URL
        if "linkedin.com/in/" in href.lower():
            # Extract clean profile URL
            match = re.search(r"(https?://[^/]*linkedin\.com/in/[^/\s?#]+)", href, re.I)
            if match:
                url = match.group(1)

                # Get context: link text and surrounding text
                context_parts = []

                # Link text itself
                link_text = link.get_text(strip=True)
                if link_text:
                    context_parts.append(link_text)

                # Parent element text (e.g., name + title)
                parent = link.find_parent(["div", "p", "li", "span", "td"])
                if parent:
                    parent_text = parent.get_text(strip=True)
                    # Limit context length
                    if parent_text and len(parent_text) < 200:
                        context_parts.append(parent_text)

                context = " | ".join(context_parts) if context_parts else url
                linkedin_profiles[url] = context

    return linkedin_profiles


def extract_with_trafilatura(html: str) -> str | None:
    """
    Extract main content using Trafilatura.

    Args:
        html: HTML content

    Returns:
        Extracted text or None if extraction fails
    """
    try:
        text = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
            favor_precision=False,
            favor_recall=True,
        )
        return text
    except Exception as e:
        logger.debug(f"Trafilatura extraction failed: {e}")
        return None


def extract_with_beautiful_soup(html: str) -> str:
    """
    Extract content using BeautifulSoup as fallback.

    Args:
        html: HTML content

    Returns:
        Extracted text
    """
    soup = BeautifulSoup(html, "html.parser")
    remove_unwanted_elements(soup)

    # Extract meaningful text
    text_parts = []

    # Get headings
    for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
        text = heading.get_text(strip=True)
        if text:
            text_parts.append(f"\n## {text}\n")

    # Get paragraphs
    for paragraph in soup.find_all("p"):
        text = paragraph.get_text(strip=True)
        if text and len(text) > 20:  # Ignore very short paragraphs
            text_parts.append(text)

    # Get list items
    for list_item in soup.find_all("li"):
        text = list_item.get_text(strip=True)
        if text and len(text) > 10:
            text_parts.append(f"• {text}")

    # Join all parts
    combined = "\n\n".join(text_parts)
    return combined


def extract_clean_content(html: str) -> tuple[str, list[str]]:
    """
    Extract clean content and emails from HTML.

    Uses Trafilatura as primary method, falls back to BeautifulSoup.

    Args:
        html: HTML content

    Returns:
        Tuple of (clean_text, emails)
    """
    # Try Trafilatura first
    clean_text = extract_with_trafilatura(html)

    # Fallback to BeautifulSoup
    if not clean_text or len(clean_text) < 100:
        logger.debug("Using BeautifulSoup fallback for content extraction")
        clean_text = extract_with_beautiful_soup(html)

    # Extract emails separately
    emails = extract_emails_from_html(html)

    # Extract LinkedIn URLs with context
    linkedin_profiles = extract_linkedin_urls_from_html(html)

    # Append LinkedIn profiles to content if found
    if linkedin_profiles:
        linkedin_section = "\n\n## LinkedIn Profiles Found\n"
        for url, context in linkedin_profiles.items():
            linkedin_section += f"- {url}: {context}\n"
        clean_text = (clean_text or "") + linkedin_section
        logger.debug(f"Found {len(linkedin_profiles)} LinkedIn profile(s)")

    return clean_text or "", emails
