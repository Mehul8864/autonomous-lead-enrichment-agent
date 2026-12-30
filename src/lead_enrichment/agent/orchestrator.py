"""Main orchestrator for autonomous company research workflow."""

from lead_enrichment.agent.decision_engine import (
    assess_completeness,
    should_perform_search,
)
from lead_enrichment.agent.state import ResearchState, WorkflowStage
from lead_enrichment.agent.tools import (
    ContentProcessorTool,
    CrawlerTool,
    LinkedInDiscoveryTool,
    LLMExtractionTool,
)
from lead_enrichment.config import Settings
from lead_enrichment.llm.confidence import calculate_confidence
from lead_enrichment.logging_config import get_logger
from lead_enrichment.models import CompanyIntelligence, Evidence, LeadershipMember, ProcessingStatus
from lead_enrichment.search.client import SearchClient

logger = get_logger(__name__)


class ResearchOrchestrator:
    """Orchestrates autonomous company research workflow."""

    def __init__(self, settings: Settings):
        """
        Initialize orchestrator.

        Args:
            settings: Application settings
        """
        self.settings = settings

        # Initialize tools
        self.crawler_tool = CrawlerTool(settings)
        self.content_tool = ContentProcessorTool(settings)
        self.llm_tool = LLMExtractionTool(settings)
        self.linkedin_tool = LinkedInDiscoveryTool(settings)

        # Check search availability
        search_client = SearchClient(settings)
        self._search_available = search_client.is_available()

    async def research_company(self, domain: str) -> CompanyIntelligence:
        """
        Execute full autonomous research workflow for a company.

        Args:
            domain: Company domain to research

        Returns:
            Structured company intelligence
        """
        # Initialize state
        state = ResearchState(
            domain=domain,
            search_available=self._search_available,
            max_iterations=3,  # Bounded workflow
        )

        logger.info(f"Starting research workflow for {domain}")

        try:
            # Stage 1: Crawl website
            state.advance_stage(WorkflowStage.CRAWLING)
            crawl_result = await self.crawler_tool.execute(domain)

            if not crawl_result.success:
                state.mark_failed(f"Crawl failed: {crawl_result.error}")
                return self._create_failed_intelligence(state)

            state.crawl_result = crawl_result.data

            # Stage 2: Process content
            state.advance_stage(WorkflowStage.CONTENT_PROCESSING)
            content_result = await self.content_tool.execute(state.crawl_result, domain)

            if not content_result.success:
                state.mark_failed(f"Content processing failed: {content_result.error}")
                return self._create_failed_intelligence(state)

            state.processed_content = content_result.data

            # Stage 3: LLM extraction
            state.advance_stage(WorkflowStage.LLM_EXTRACTION)
            extraction_result = await self.llm_tool.execute(state.processed_content)

            if not extraction_result.success:
                state.mark_failed(f"LLM extraction failed: {extraction_result.error}")
                return self._create_failed_intelligence(state)

            state.llm_extraction = extraction_result.data
            state.tokens_used = content_result.metrics.get("optimized_tokens", 0)
            state.api_cost = extraction_result.metrics.get("estimated_cost", 0.0)

            # Set company name in state
            if state.llm_extraction.company_name:
                state.company_name = state.llm_extraction.company_name

            # Assess completeness
            is_complete, missing = assess_completeness(state.llm_extraction)
            state.missing_fields = missing

            if not is_complete:
                state.add_warning(f"Incomplete extraction: missing {', '.join(missing)}")

            # Stage 4: Decide on search
            state.advance_stage(WorkflowStage.SEARCH_DISCOVERY)

            if should_perform_search(state, state.llm_extraction):
                state.needs_search = True

                # Stage 5: LinkedIn enrichment
                state.advance_stage(WorkflowStage.LINKEDIN_ENRICHMENT)

                if state.llm_extraction.leadership:
                    linkedin_result = await self.linkedin_tool.execute(
                        leadership=state.llm_extraction.leadership,
                        company_name=state.company_name or domain,
                    )

                    if linkedin_result.success:
                        state.llm_extraction.leadership = linkedin_result.data
                        state.linkedin_profiles_discovered = linkedin_result.metrics.get(
                            "profiles_discovered", 0
                        )
                        state.search_queries_made = state.linkedin_profiles_discovered

                        if state.linkedin_profiles_discovered > 0:
                            logger.info(
                                f"Enriched {state.linkedin_profiles_discovered} LinkedIn profiles"
                            )
                    else:
                        state.add_warning(f"LinkedIn discovery failed: {linkedin_result.error}")

            # Stage 6: Final assembly
            state.advance_stage(WorkflowStage.FINAL_ASSEMBLY)
            intelligence = self._assemble_final_intelligence(state)
            state.final_intelligence = intelligence

            # Mark complete
            state.mark_completed()

            logger.info(
                f"Research completed for {domain} "
                f"(confidence: {intelligence.confidence_score:.2f}, "
                f"duration: {state.get_duration_seconds():.1f}s)"
            )

            return intelligence

        except Exception as e:
            logger.exception(f"Unexpected error in research workflow for {domain}")
            state.mark_failed(str(e))
            return self._create_failed_intelligence(state)

        finally:
            # Log final state
            logger.debug(f"Final state for {domain}: {state.to_dict()}")

    def _assemble_final_intelligence(self, state: ResearchState) -> CompanyIntelligence:
        """
        Assemble final intelligence from extraction results.

        Args:
            state: Research state with extraction results

        Returns:
            Complete company intelligence
        """
        extraction = state.llm_extraction

        # Convert extraction to intelligence model
        intelligence = CompanyIntelligence(
            company_name=extraction.company_name,
            domain=state.domain,
            company_overview=extraction.company_overview,
            target_audience=extraction.customer_profile.target_audience
            if extraction.customer_profile
            else None,
            contact_emails=extraction.public_contacts.contact_emails if extraction.public_contacts else [],
            leadership=[
                LeadershipMember(
                    full_name=member.full_name,
                    role=member.job_title,  # Map job_title to role
                    linkedin_url=member.linkedin_url,
                    source_url=member.supporting_source_url,
                )
                for member in (extraction.leadership or [])
            ],
            confidence_score=extraction.confidence_score,
            confidence_rationale=extraction.confidence_rationale,
            source_urls=state.processed_content.source_urls if state.processed_content else [],
            processing_status=ProcessingStatus.COMPLETED,
            warnings=state.warnings,
            evidence=[
                Evidence(
                    field_name=ev.field_name,
                    source_url=ev.source_url,
                    excerpt=ev.supporting_excerpt,
                )
                for ev in (extraction.evidence or [])
            ],
        )

        # Recalculate confidence with enriched data
        final_confidence = calculate_confidence(extraction)
        intelligence.confidence_score = final_confidence

        return intelligence

    def _create_failed_intelligence(self, state: ResearchState) -> CompanyIntelligence:
        """
        Create a failed intelligence record.

        Args:
            state: Research state

        Returns:
            Intelligence record marked as failed
        """
        return CompanyIntelligence(
            domain=state.domain,
            company_name=state.company_name,
            processing_status=ProcessingStatus.FAILED,
            warnings=state.warnings + state.errors,
            confidence_score=0.0,
        )

    async def close(self) -> None:
        """Clean up all resources."""
        await self.crawler_tool.close()
        await self.llm_tool.close()
        await self.linkedin_tool.close()
