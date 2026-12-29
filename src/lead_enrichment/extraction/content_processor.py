"""Content processing orchestration."""

from lead_enrichment.crawler.models import CrawledPage
from lead_enrichment.extraction.content_cleaner import clean_content
from lead_enrichment.extraction.html_parser import extract_clean_content
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def process_html_to_crawled_page(
    html: str,
    original_url: str,
    final_url: str,
    title: str | None,
    status_code: int | None,
) -> CrawledPage:
    """
    Process HTML into a CrawledPage with clean content.

    Args:
        html: Raw HTML content
        original_url: Original requested URL
        final_url: Final URL after redirects
        title: Page title
        status_code: HTTP status code

    Returns:
        CrawledPage with extracted content
    """
    page = CrawledPage(
        original_url=original_url,
        final_url=final_url,
        title=title,
        status_code=status_code,
    )

    try:
        # Extract content
        raw_content, emails = extract_clean_content(html)

        # Clean content
        clean = clean_content(raw_content)

        # Update page
        page.clean_content = clean
        page.content_length = len(clean)

        # Log email discoveries (we'll use them later in LLM extraction)
        if emails:
            logger.debug(f"Found {len(emails)} email(s) on {final_url}")

        # Add warnings if needed
        if not clean:
            page.add_warning("No content extracted")
        elif len(clean) < 100:
            page.add_warning("Very little content extracted")

    except Exception as e:
        logger.warning(f"Error processing HTML from {final_url}: {e}")
        page.add_warning(f"Content extraction error: {str(e)}")

    return page
