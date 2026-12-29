"""Tests for crawler data models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from lead_enrichment.crawler.models import (
    CrawledPage,
    CrawlResult,
    CrawlStatus,
    FailedPage,
    ProcessedContent,
)


def test_crawled_page_creation():
    """Test creating a crawled page."""
    page = CrawledPage(
        original_url="https://example.com/about",
        final_url="https://example.com/about",
        title="About Us",
        status_code=200,
        clean_content="This is the about page content.",
        content_length=32,
    )

    assert str(page.original_url) == "https://example.com/about"
    assert page.title == "About Us"
    assert page.status_code == 200
    assert page.content_length == 32
    assert len(page.warnings) == 0


def test_crawled_page_add_warning():
    """Test adding warnings to a page."""
    page = CrawledPage(
        original_url="https://example.com",
        final_url="https://example.com",
    )

    page.add_warning("No title found")
    page.add_warning("Limited content")
    page.add_warning("No title found")  # Duplicate

    assert len(page.warnings) == 2
    assert "No title found" in page.warnings
    assert "Limited content" in page.warnings


def test_failed_page_creation():
    """Test creating a failed page record."""
    failed = FailedPage(
        url="https://example.com/broken",
        error_message="404 Not Found",
        status_code=404,
    )

    assert str(failed.url) == "https://example.com/broken"
    assert failed.error_message == "404 Not Found"
    assert failed.status_code == 404
    assert isinstance(failed.attempted_at, datetime)


def test_crawl_result_creation():
    """Test creating a crawl result."""
    result = CrawlResult(
        domain="example.com",
        homepage_url="https://example.com",
    )

    assert result.domain == "example.com"
    assert result.status == CrawlStatus.PENDING
    assert result.total_pages == 0
    assert len(result.successfully_crawled_pages) == 0
    assert len(result.failed_pages) == 0


def test_crawl_result_with_pages():
    """Test crawl result with successful and failed pages."""
    page = CrawledPage(
        original_url="https://example.com",
        final_url="https://example.com",
        clean_content="Homepage content",
        content_length=16,
    )

    failed = FailedPage(
        url="https://example.com/404",
        error_message="Not found",
        status_code=404,
    )

    result = CrawlResult(
        domain="example.com",
        homepage_url="https://example.com",
        successfully_crawled_pages=[page],
        failed_pages=[failed],
        total_pages=2,
        status=CrawlStatus.PARTIAL,
    )

    assert len(result.successfully_crawled_pages) == 1
    assert len(result.failed_pages) == 1
    assert result.total_pages == 2
    assert result.status == CrawlStatus.PARTIAL


def test_processed_content_creation():
    """Test creating processed content."""
    page = CrawledPage(
        original_url="https://example.com",
        final_url="https://example.com",
        clean_content="Content here",
        content_length=12,
    )

    processed = ProcessedContent(
        domain="example.com",
        pages=[page],
        combined_content="Optimized content",
        source_urls=["https://example.com"],
        original_character_count=1000,
        cleaned_character_count=800,
        estimated_original_tokens=250,
        final_context_tokens=200,
        reduction_percentage=20.0,
    )

    assert processed.domain == "example.com"
    assert len(processed.pages) == 1
    assert processed.reduction_percentage == 20.0
    assert processed.final_context_tokens == 200


def test_processed_content_reduction_bounds():
    """Test reduction percentage validation."""
    # Valid percentages
    for pct in [0.0, 50.0, 100.0]:
        processed = ProcessedContent(
            domain="example.com",
            combined_content="test",
            reduction_percentage=pct,
        )
        assert processed.reduction_percentage == pct

    # Invalid percentages
    with pytest.raises(ValidationError):
        ProcessedContent(
            domain="example.com",
            combined_content="test",
            reduction_percentage=150.0,
        )

    with pytest.raises(ValidationError):
        ProcessedContent(
            domain="example.com",
            combined_content="test",
            reduction_percentage=-10.0,
        )


def test_crawl_status_enum():
    """Test crawl status enum values."""
    assert CrawlStatus.PENDING == "pending"
    assert CrawlStatus.IN_PROGRESS == "in_progress"
    assert CrawlStatus.COMPLETED == "completed"
    assert CrawlStatus.FAILED == "failed"
    assert CrawlStatus.PARTIAL == "partial"
