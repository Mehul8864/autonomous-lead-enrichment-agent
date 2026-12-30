"""Company intelligence extraction service."""

from lead_enrichment.config import Settings
from lead_enrichment.crawler.models import ProcessedContent
from lead_enrichment.llm.client import LLMClient
from lead_enrichment.llm.models import CompanyIntelligenceExtraction
from lead_enrichment.llm.prompts import build_extraction_prompt
from lead_enrichment.llm.retry import retry_with_backoff
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class IntelligenceExtractor:
    """Orchestrates company intelligence extraction using LLM."""

    def __init__(self, settings: Settings):
        """
        Initialize extractor.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.llm_client = LLMClient(settings)

    async def extract_intelligence(
        self, processed_content: ProcessedContent
    ) -> CompanyIntelligenceExtraction:
        """
        Extract company intelligence from processed content.

        Args:
            processed_content: Token-optimized content from crawler

        Returns:
            Structured company intelligence

        Raises:
            LLMExtractionError: If extraction fails
        """
        logger.info(f"Extracting intelligence for {processed_content.domain}")

        # Build extraction prompt
        prompt = build_extraction_prompt(
            domain=processed_content.domain,
            content=processed_content.combined_content,
            source_urls=[str(url) for url in processed_content.source_urls],
        )

        # Extract with retry
        async def _extract():
            return await self.llm_client.extract_structured(
                prompt=prompt,
                response_model=CompanyIntelligenceExtraction,
                domain=processed_content.domain,
            )

        extraction = await retry_with_backoff(_extract, max_retries=self.settings.llm_max_retries)

        # Validate and enhance
        if not extraction.domain:
            extraction.domain = processed_content.domain

        if not extraction.company_website and processed_content.source_urls:
            extraction.company_website = processed_content.source_urls[0]

        # Check completeness before marking as completed
        if extraction.is_complete():
            extraction.extraction_status = "completed"
            logger.info(
                f"Successfully extracted intelligence for {processed_content.domain} "
                f"(confidence: {extraction.confidence_score:.2f})"
            )
        else:
            extraction.extraction_status = "incomplete"
            extraction.add_warning(
                "Extraction incomplete: missing required information "
                "(company_name, overview, or contacts/leadership)"
            )
            logger.warning(
                f"Incomplete extraction for {processed_content.domain}: "
                f"company_name={bool(extraction.company_name)}, "
                f"overview={bool(extraction.company_overview)}, "
                f"emails={len(extraction.public_contacts.contact_emails)}, "
                f"leadership={len(extraction.leadership)}, "
                f"confidence={extraction.confidence_score:.2f}"
            )

        return extraction

    async def close(self) -> None:
        """Close LLM client."""
        await self.llm_client.close()
