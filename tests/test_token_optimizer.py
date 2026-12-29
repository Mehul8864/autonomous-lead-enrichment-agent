"""Tests for token optimization."""

from lead_enrichment.crawler.models import CrawledPage
from lead_enrichment.extraction.token_optimizer import (
    calculate_page_relevance_score,
    deduplicate_content,
    estimate_tokens,
    optimize_content_for_tokens,
)


def test_estimate_tokens():
    """Test token estimation."""
    text = "This is a test"  # 14 chars
    tokens = estimate_tokens(text)
    assert tokens > 0
    assert tokens <= 10  # Should be around 3-4 tokens


def test_calculate_page_relevance_score():
    """Test page relevance scoring."""
    # High relevance page
    high_relevance = CrawledPage(
        original_url="https://example.com/about",
        final_url="https://example.com/about",
        title="About Us",
        clean_content="We are a company founded by our CEO with a great team and leadership.",
        content_length=100,
    )
    high_score = calculate_page_relevance_score(high_relevance)

    # Low relevance page
    low_relevance = CrawledPage(
        original_url="https://example.com/blog/post",
        final_url="https://example.com/blog/post",
        title="Blog Post",
        clean_content="Random blog content here",
        content_length=50,
    )
    low_score = calculate_page_relevance_score(low_relevance)

    assert high_score > low_score


def test_deduplicate_content():
    """Test content deduplication."""
    page1 = CrawledPage(
        original_url="https://example.com/page1",
        final_url="https://example.com/page1",
        clean_content="This is unique content about our company",
        content_length=40,
    )

    page2 = CrawledPage(
        original_url="https://example.com/page2",
        final_url="https://example.com/page2",
        clean_content="This is unique content about our company",  # Duplicate
        content_length=40,
    )

    page3 = CrawledPage(
        original_url="https://example.com/page3",
        final_url="https://example.com/page3",
        clean_content="Different content here",
        content_length=20,
    )

    pages = [page1, page2, page3]
    unique = deduplicate_content(pages)

    # Should remove page2 as duplicate
    assert len(unique) == 2
    assert page1 in unique
    assert page3 in unique


def test_optimize_content_for_tokens():
    """Test full content optimization."""
    pages = [
        CrawledPage(
            original_url="https://example.com/about",
            final_url="https://example.com/about",
            title="About Us",
            clean_content="We are a great company with excellent leadership and team." * 20,
            content_length=1000,
        ),
        CrawledPage(
            original_url="https://example.com/blog",
            final_url="https://example.com/blog",
            title="Blog",
            clean_content="Blog post content here." * 10,
            content_length=200,
        ),
    ]

    result = optimize_content_for_tokens(pages, max_tokens=500, domain="example.com")

    assert result.domain == "example.com"
    assert result.final_context_tokens <= 500
    assert len(result.source_urls) > 0
    assert result.reduction_percentage >= 0


def test_optimize_content_prioritizes_relevant_pages():
    """Test that relevant pages are prioritized."""
    high_relevance = CrawledPage(
        original_url="https://example.com/about",
        final_url="https://example.com/about",
        title="About Us - Team and Leadership",
        clean_content="Founded by our CEO, we have a great team and leadership mission." * 10,
        content_length=500,
    )

    low_relevance = CrawledPage(
        original_url="https://example.com/random",
        final_url="https://example.com/random",
        title="Random Page",
        clean_content="Random content here." * 10,
        content_length=200,
    )

    # Optimize with tight budget
    result = optimize_content_for_tokens(
        [low_relevance, high_relevance],  # Low relevance first
        max_tokens=200,
        domain="example.com",
    )

    # High relevance page should be included despite order
    assert any("about" in str(url).lower() for url in result.source_urls)


def test_optimize_content_handles_empty_pages():
    """Test optimization with empty pages."""
    pages = [
        CrawledPage(
            original_url="https://example.com/empty",
            final_url="https://example.com/empty",
            clean_content="",
            content_length=0,
        ),
        CrawledPage(
            original_url="https://example.com/good",
            final_url="https://example.com/good",
            clean_content="Good content here",
            content_length=17,
        ),
    ]

    result = optimize_content_for_tokens(pages, max_tokens=1000, domain="example.com")

    # Should only include non-empty page
    assert len(result.source_urls) == 1
    assert "good" in str(result.source_urls[0]).lower()
