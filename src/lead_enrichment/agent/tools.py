"""Agent tools for autonomous research workflow."""

from dataclasses import dataclass
from typing import Protocol

from lead_enrichment.config import Settings
from lead_enrichment.crawler import WebCrawler
from lead_enrichment.crawler.models import CrawlResult, ProcessedContent
from lead_enrichment.extraction.token_optimizer import optimize_content_for_tokens
from lead_enrichment.llm.cost_tracker import estimate_cost
from lead_enrichment.llm.extractor import IntelligenceExtractor
from lead_enrichment.llm.models import CompanyIntelligenceExtraction
from lead_enrichment.logging_config import get_logger
from lead_enrichment.models import LeadershipMember
from lead_enrichment.search.client import SearchClient
from lead_enrichment.search.linkedin_discovery import discover_linkedin_profile

logger = get_logger(__name__)


@dataclass
class ToolResult:
    """Result from a tool execution."""

    success: bool
    data: any = None
    error: str | None = None
    metrics: dict | None = None


class ResearchTool(Protocol):
    """Protocol for research tools."""

    async def execute(self, *args, **kwargs) -> ToolResult:
        """Execute the tool."""
        ...


class CrawlerTool:
    """Tool for web crawling."""

    def __init__(self, settings: Settings):
        """Initialize crawler tool."""
        self.settings = settings
        self.crawler = WebCrawler(settings)

    async def execute(self, domain: str) -> ToolResult:
        """
        Crawl a company domain.

        Args:
            domain: Domain to crawl

        Returns:
            Tool result with crawl data
        """
        try:
            logger.info(f"CrawlerTool: Starting crawl for {domain}")

            # Start browser if needed
            if not self.crawler.browser_manager._browser:
                await self.crawler.browser_manager.start()

            result: CrawlResult = await self.crawler.crawl_domain(domain)

            if result.status.value == "failed":
                return ToolResult(
                    success=False,
                    error=f"Crawl failed: {result.error_message}",
                )

            logger.info(
                f"CrawlerTool: Crawled {len(result.successfully_crawled_pages)} pages for {domain}"
            )

            return ToolResult(
                success=True,
                data=result,
                metrics={
                    "pages_crawled": len(result.successfully_crawled_pages),
                    "pages_failed": len(result.failed_pages),
                    "duration": result.crawl_duration,
                },
            )

        except Exception as e:
            logger.error(f"CrawlerTool error for {domain}: {e}")
            return ToolResult(success=False, error=str(e))

    async def close(self) -> None:
        """Close crawler resources."""
        await self.crawler.browser_manager.close()


class ContentProcessorTool:
    """Tool for content processing and optimization."""

    def __init__(self, settings: Settings):
        """Initialize content processor."""
        self.settings = settings

    async def execute(self, crawl_result: CrawlResult, domain: str) -> ToolResult:
        """
        Process and optimize crawled content.

        Args:
            crawl_result: Result from crawler
            domain: Domain being processed

        Returns:
            Tool result with processed content
        """
        try:
            logger.info(f"ContentProcessorTool: Processing content for {domain}")

            # Use Groq-specific token limit if Groq provider
            max_tokens = self.settings.max_context_tokens
            if self.settings.llm_provider == "groq":
                max_tokens = self.settings.groq_max_tokens_per_request
                logger.debug(f"Using Groq token limit: {max_tokens}")

            processed = optimize_content_for_tokens(
                pages=crawl_result.successfully_crawled_pages,
                max_tokens=max_tokens,
                domain=domain,
                model=self.settings.openai_model,
            )

            return ToolResult(
                success=True,
                data=processed,
                metrics={
                    "original_tokens": processed.estimated_original_tokens,
                    "optimized_tokens": processed.final_context_tokens,
                    "reduction_pct": processed.reduction_percentage,
                },
            )

        except Exception as e:
            logger.error(f"ContentProcessorTool error for {domain}: {e}")
            return ToolResult(success=False, error=str(e))


class LLMExtractionTool:
    """Tool for LLM-powered intelligence extraction."""

    def __init__(self, settings: Settings):
        """Initialize LLM extraction tool."""
        self.settings = settings
        self.extractor = IntelligenceExtractor(settings)

    async def execute(self, processed_content: ProcessedContent) -> ToolResult:
        """
        Extract intelligence using LLM.

        Args:
            processed_content: Processed content from previous stage

        Returns:
            Tool result with extracted intelligence
        """
        try:
            logger.info(
                f"LLMExtractionTool: Extracting intelligence for {processed_content.domain}"
            )

            extraction: CompanyIntelligenceExtraction = await self.extractor.extract_intelligence(
                processed_content
            )

            # Calculate cost
            cost = estimate_cost(
                model_name=self.settings.openai_model,
                input_tokens=processed_content.final_context_tokens,
                output_tokens=len(str(extraction.model_dump_json())) // 4,
            )

            return ToolResult(
                success=True,
                data=extraction,
                metrics={
                    "confidence_score": extraction.confidence_score,
                    "estimated_cost": cost,
                },
            )

        except Exception as e:
            logger.error(f"LLMExtractionTool error: {e}")
            return ToolResult(success=False, error=str(e))

    async def close(self) -> None:
        """Close extractor resources."""
        await self.extractor.close()


class LinkedInDiscoveryTool:
    """Tool for LinkedIn profile discovery."""

    def __init__(self, settings: Settings):
        """Initialize LinkedIn discovery tool."""
        self.settings = settings
        self.search_client = SearchClient(settings)

    async def execute(
        self,
        leadership: list[LeadershipMember],
        company_name: str,
    ) -> ToolResult:
        """
        Discover LinkedIn profiles for leadership members.

        Args:
            leadership: List of leadership members
            company_name: Company name for context

        Returns:
            Tool result with enriched leadership
        """
        try:
            if not self.search_client.is_available():
                logger.debug("LinkedInDiscoveryTool: Search unavailable, skipping")
                return ToolResult(
                    success=True,
                    data=leadership,  # Return unchanged
                    metrics={"profiles_discovered": 0, "search_available": False},
                )

            logger.info(
                f"LinkedInDiscoveryTool: Discovering profiles for {len(leadership)} members"
            )

            enriched_leadership = []
            profiles_discovered = 0

            for member in leadership:
                # Skip if already has LinkedIn URL
                if member.linkedin_url:
                    enriched_leadership.append(member)
                    continue

                # Attempt discovery
                url, confidence, query = await discover_linkedin_profile(
                    leadership_member=LeadershipMember(
                        full_name=member.full_name,
                        role=member.job_title,
                    ),
                    company_name=company_name,
                    search_client=self.search_client,
                    min_confidence=0.7,
                )

                if url:
                    # Create enriched member with discovered URL
                    enriched_member = member.model_copy(update={"linkedin_url": url})
                    enriched_leadership.append(enriched_member)
                    profiles_discovered += 1
                else:
                    enriched_leadership.append(member)

            logger.info(
                f"LinkedInDiscoveryTool: Discovered {profiles_discovered} LinkedIn profiles"
            )

            return ToolResult(
                success=True,
                data=enriched_leadership,
                metrics={
                    "profiles_discovered": profiles_discovered,
                    "search_available": True,
                },
            )

        except Exception as e:
            logger.error(f"LinkedInDiscoveryTool error: {e}")
            return ToolResult(success=False, error=str(e))

    async def close(self) -> None:
        """Close search client."""
        await self.search_client.close()
