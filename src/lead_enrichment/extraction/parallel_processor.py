"""Parallel multi-domain processing with controlled concurrency."""

import asyncio
from collections.abc import Awaitable, Callable

from lead_enrichment.config import Settings
from lead_enrichment.logging_config import get_logger
from lead_enrichment.models import CompanyIntelligence

logger = get_logger(__name__)


class ParallelProcessor:
    """Process multiple domains concurrently with resource management."""

    def __init__(self, settings: Settings):
        """
        Initialize parallel processor.

        Args:
            settings: Application settings
        """
        self.settings = settings
        # Use Groq-specific concurrency if Groq provider
        if settings.llm_provider == "groq":
            self.max_concurrent = settings.groq_max_concurrent_domains
            logger.info(f"Using Groq concurrency limit: {self.max_concurrent}")
        else:
            self.max_concurrent = settings.max_concurrent_domains
            logger.info(f"Using standard concurrency limit: {self.max_concurrent}")

    async def process_domains(
        self,
        domains: list[str],
        process_func: Callable[[str], Awaitable[CompanyIntelligence]],
    ) -> dict[str, CompanyIntelligence]:
        """
        Process multiple domains in parallel with concurrency control.

        Args:
            domains: List of domains to process
            process_func: Async function to process a single domain

        Returns:
            Dictionary mapping domain to intelligence result
        """
        logger.info(f"Processing {len(domains)} domains with max concurrency {self.max_concurrent}")

        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def process_with_semaphore(domain: str) -> tuple[str, CompanyIntelligence]:
            """Process domain with semaphore."""
            async with semaphore:
                try:
                    logger.info(f"Starting processing for {domain}")
                    result = await process_func(domain)
                    logger.info(f"Completed processing for {domain}")
                    return domain, result
                except Exception as e:
                    logger.error(f"Error processing {domain}: {e}")
                    # Return failed intelligence
                    from lead_enrichment.models import ProcessingStatus

                    failed_result = CompanyIntelligence(
                        domain=domain,
                        processing_status=ProcessingStatus.FAILED,
                        warnings=[f"Processing error: {str(e)}"],
                        confidence_score=0.0,
                    )
                    return domain, failed_result

        # Create tasks for all domains
        tasks = [process_with_semaphore(domain) for domain in domains]

        # Execute with progress tracking
        results_dict = {}

        try:
            # Gather all results
            results = await asyncio.gather(*tasks, return_exceptions=False)

            for domain, result in results:
                results_dict[domain] = result

        except asyncio.CancelledError:
            logger.warning("Processing cancelled")
            raise

        logger.info(
            f"Completed processing {len(results_dict)} domains "
            f"({sum(1 for r in results_dict.values() if r.processing_status.value == 'completed')} successful)"
        )

        return results_dict

    async def process_domains_sequentially(
        self,
        domains: list[str],
        process_func: Callable[[str], Awaitable[CompanyIntelligence]],
    ) -> dict[str, CompanyIntelligence]:
        """
        Process domains sequentially (useful for debugging or rate limiting).

        Args:
            domains: List of domains to process
            process_func: Async function to process a single domain

        Returns:
            Dictionary mapping domain to intelligence result
        """
        logger.info(f"Processing {len(domains)} domains sequentially")

        results_dict = {}

        for i, domain in enumerate(domains, 1):
            try:
                logger.info(f"Processing domain {i}/{len(domains)}: {domain}")
                result = await process_func(domain)
                results_dict[domain] = result
            except Exception as e:
                logger.error(f"Error processing {domain}: {e}")
                from lead_enrichment.models import ProcessingStatus

                results_dict[domain] = CompanyIntelligence(
                    domain=domain,
                    processing_status=ProcessingStatus.FAILED,
                    warnings=[f"Processing error: {str(e)}"],
                    confidence_score=0.0,
                )

        return results_dict
