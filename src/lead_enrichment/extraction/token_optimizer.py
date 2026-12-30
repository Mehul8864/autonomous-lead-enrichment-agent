"""Token optimization and content prioritization for LLM context."""

import re

from lead_enrichment.crawler.models import CrawledPage, ProcessedContent
from lead_enrichment.extraction.content_cleaner import truncate_to_char_limit
from lead_enrichment.extraction.tokenizer import count_tokens, truncate_to_token_limit
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def estimate_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """
    Estimate token count for text using tiktoken or fallback.

    Args:
        text: Text to estimate
        model: OpenAI model for tokenizer selection

    Returns:
        Token count (accurate if tiktoken available, estimate otherwise)
    """
    return count_tokens(text, model)


def calculate_page_relevance_score(page: CrawledPage) -> int:
    """
    Calculate relevance score for a page.

    Higher scores indicate more relevant content for company intelligence.

    Args:
        page: Page to score

    Returns:
        Relevance score (0-100)
    """
    score = 0
    content_lower = page.clean_content.lower()
    url_lower = str(page.final_url).lower()
    title_lower = (page.title or "").lower()

    # High-value keywords in content
    high_value_keywords = [
        "about us",
        "our team",
        "leadership",
        "founded",
        "mission",
        "vision",
        "ceo",
        "cto",
        "founder",
        "contact",
        "email",
    ]

    for keyword in high_value_keywords:
        if keyword in content_lower:
            score += 10

    # URL relevance
    if any(term in url_lower for term in ["/about", "/team", "/contact", "/company"]):
        score += 20

    # Title relevance
    if any(term in title_lower for term in ["about", "team", "contact", "company"]):
        score += 15

    # Content length (more content generally means more information)
    if page.content_length > 1000:
        score += 10
    elif page.content_length > 500:
        score += 5

    # Penalize if warnings
    score -= len(page.warnings) * 5

    return max(0, min(100, score))


def deduplicate_content(pages: list[CrawledPage]) -> list[CrawledPage]:
    """
    Remove pages with duplicate content.

    Args:
        pages: List of pages to deduplicate

    Returns:
        Deduplicated list of pages
    """
    seen_content = set()
    unique_pages = []

    for page in pages:
        # Create a simple content signature
        normalized = re.sub(r"\s+", " ", page.clean_content[:500]).strip()
        signature = normalized[:200]  # First 200 chars as signature

        if signature and signature not in seen_content:
            seen_content.add(signature)
            unique_pages.append(page)
        else:
            logger.debug(f"Skipping duplicate content from {page.final_url}")

    return unique_pages


def optimize_content_for_tokens(
    pages: list[CrawledPage],
    max_tokens: int,
    domain: str,
    model: str = "gpt-4o-mini",
) -> ProcessedContent:
    """
    Optimize page content to fit within token budget.

    Args:
        pages: List of crawled pages
        max_tokens: Maximum token budget
        domain: Domain being processed
        model: OpenAI model for accurate tokenization

    Returns:
        Processed and optimized content
    """
    # Calculate statistics
    original_chars = sum(page.content_length for page in pages)
    original_tokens = estimate_tokens(
        "\n\n".join(page.clean_content for page in pages),
        model,
    )

    # Deduplicate
    pages = deduplicate_content(pages)

    # Sort by relevance
    pages_with_scores = [
        (page, calculate_page_relevance_score(page))
        for page in pages
    ]
    pages_with_scores.sort(key=lambda x: x[1], reverse=True)

    # Build optimized content within budget
    combined_parts = []
    current_tokens = 0
    included_urls = []

    for page, _relevance in pages_with_scores:
        if not page.clean_content.strip():
            continue

        # Create page section
        header = f"\n\n## Page: {page.title or 'Untitled'}\n"
        header += f"URL: {page.final_url}\n\n"
        section = header + page.clean_content

        section_tokens = estimate_tokens(section, model)

        # Check if adding this would exceed budget
        if current_tokens + section_tokens > max_tokens:
            # Try to fit a truncated version
            remaining_tokens = max_tokens - current_tokens
            if remaining_tokens > 100:  # Only if meaningful space remains
                remaining_chars = remaining_tokens * 4
                truncated_content = truncate_to_char_limit(
                    page.clean_content,
                    remaining_chars - len(header),
                )
                section = header + truncated_content
                combined_parts.append(section)
                included_urls.append(page.final_url)
                current_tokens = max_tokens
            break
        else:
            combined_parts.append(section)
            included_urls.append(page.final_url)
            current_tokens += section_tokens

    combined_content = "\n".join(combined_parts)
    final_chars = len(combined_content)
    final_tokens = estimate_tokens(combined_content, model)

    # Calculate reduction
    reduction = 0.0
    if original_tokens > 0:
        reduction = ((original_tokens - final_tokens) / original_tokens) * 100
        reduction = max(0.0, reduction)  # Ensure non-negative

    logger.info(
        f"Token optimization for {domain}: "
        f"{original_tokens:,} → {final_tokens:,} tokens "
        f"({reduction:.1f}% reduction)"
    )

    return ProcessedContent(
        domain=domain,
        pages=pages,
        combined_content=combined_content,
        source_urls=included_urls,
        original_character_count=original_chars,
        cleaned_character_count=final_chars,
        estimated_original_tokens=original_tokens,
        final_context_tokens=final_tokens,
        reduction_percentage=reduction,
    )
