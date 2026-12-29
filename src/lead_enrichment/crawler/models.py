"""Data models for web crawling operations."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl


class CrawlStatus(StrEnum):
    """Status of a crawl operation."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class CrawledPage(BaseModel):
    """Represents a single crawled web page."""

    original_url: HttpUrl = Field(
        ...,
        description="Original URL requested",
    )
    final_url: HttpUrl = Field(
        ...,
        description="Final URL after redirects",
    )
    title: str | None = Field(
        default=None,
        description="Page title",
    )
    status_code: int | None = Field(
        default=None,
        description="HTTP status code",
    )
    clean_content: str = Field(
        default="",
        description="Extracted clean text content",
    )
    content_length: int = Field(
        default=0,
        description="Length of extracted content in characters",
    )
    retrieved_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when page was retrieved",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Warnings encountered during crawling",
    )

    def add_warning(self, warning: str) -> None:
        """Add a warning to the page."""
        if warning not in self.warnings:
            self.warnings.append(warning)


class FailedPage(BaseModel):
    """Represents a failed page crawl attempt."""

    url: HttpUrl = Field(
        ...,
        description="URL that failed",
    )
    error_message: str = Field(
        ...,
        description="Error description",
    )
    status_code: int | None = Field(
        default=None,
        description="HTTP status code if available",
    )
    attempted_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the attempt was made",
    )


class CrawlResult(BaseModel):
    """Results of crawling a single domain."""

    domain: str = Field(
        ...,
        description="Domain that was crawled",
    )
    homepage_url: HttpUrl = Field(
        ...,
        description="Starting homepage URL",
    )
    discovered_urls: list[HttpUrl] = Field(
        default_factory=list,
        description="All discovered internal URLs",
    )
    successfully_crawled_pages: list[CrawledPage] = Field(
        default_factory=list,
        description="Successfully crawled pages",
    )
    failed_pages: list[FailedPage] = Field(
        default_factory=list,
        description="Failed page attempts",
    )
    total_pages: int = Field(
        default=0,
        description="Total pages attempted",
    )
    crawl_duration: float = Field(
        default=0.0,
        description="Total crawl duration in seconds",
    )
    status: CrawlStatus = Field(
        default=CrawlStatus.PENDING,
        description="Overall crawl status",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Domain-level warnings",
    )

    def add_warning(self, warning: str) -> None:
        """Add a domain-level warning."""
        if warning not in self.warnings:
            self.warnings.append(warning)


class ProcessedContent(BaseModel):
    """Processed and optimized content ready for LLM extraction."""

    domain: str = Field(
        ...,
        description="Domain this content is from",
    )
    pages: list[CrawledPage] = Field(
        default_factory=list,
        description="Source pages",
    )
    combined_content: str = Field(
        default="",
        description="Combined and optimized content",
    )
    source_urls: list[HttpUrl] = Field(
        default_factory=list,
        description="URLs included in final content",
    )
    original_character_count: int = Field(
        default=0,
        description="Original character count before optimization",
    )
    cleaned_character_count: int = Field(
        default=0,
        description="Character count after cleaning",
    )
    estimated_original_tokens: int = Field(
        default=0,
        description="Estimated tokens before optimization",
    )
    final_context_tokens: int = Field(
        default=0,
        description="Estimated tokens after optimization",
    )
    reduction_percentage: float = Field(
        default=0.0,
        description="Percentage reduction in token count",
        ge=0.0,
        le=100.0,
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Processing warnings",
    )

    def add_warning(self, warning: str) -> None:
        """Add a processing warning."""
        if warning not in self.warnings:
            self.warnings.append(warning)
