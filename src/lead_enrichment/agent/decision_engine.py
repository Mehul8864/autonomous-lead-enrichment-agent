"""Decision engine for autonomous research workflow."""

from lead_enrichment.agent.state import ResearchState
from lead_enrichment.llm.confidence import identify_missing_fields
from lead_enrichment.llm.models import CompanyIntelligenceExtraction
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def should_perform_search(
    state: ResearchState,
    extraction: CompanyIntelligenceExtraction,
) -> bool:
    """
    Decide whether external search would be beneficial.

    Args:
        state: Current research state
        extraction: LLM extraction result

    Returns:
        True if search should be performed
    """
    # Don't search if unavailable
    if not state.search_available:
        logger.debug("Search unavailable, skipping")
        return False

    # Don't search if already performed
    if state.search_queries_made > 0:
        logger.debug("Search already performed, skipping")
        return False

    # Identify missing information
    missing = identify_missing_fields(extraction)

    # Search is useful if we're missing leadership LinkedIn profiles
    has_leadership_without_linkedin = False
    if extraction.leadership and len(extraction.leadership) > 0:
        for member in extraction.leadership:
            if not member.linkedin_url:
                has_leadership_without_linkedin = True
                break

    # Search is also useful if confidence is low and we're missing key fields
    low_confidence = extraction.confidence_score < 0.6
    missing_key_fields = any(
        field in missing for field in ["company_name", "company_overview", "leadership"]
    )

    should_search = has_leadership_without_linkedin or (low_confidence and missing_key_fields)

    if should_search:
        logger.info(
            f"Decision: Perform search "
            f"(linkedin_missing={has_leadership_without_linkedin}, "
            f"low_confidence={low_confidence})"
        )
    else:
        logger.debug("Decision: Skip search (sufficient information)")

    return should_search


def assess_completeness(extraction: CompanyIntelligenceExtraction) -> tuple[bool, list[str]]:
    """
    Assess whether extraction is reasonably complete.

    Args:
        extraction: Extraction result

    Returns:
        Tuple of (is_complete, missing_fields)
    """
    missing = identify_missing_fields(extraction)

    # Consider complete if we have:
    # - Company name or overview
    # - At least one of: contacts, leadership, or high confidence ICP
    has_basic_info = extraction.company_name or extraction.company_overview
    has_actionable_data = (
        (extraction.public_contacts and extraction.public_contacts.contact_emails and len(extraction.public_contacts.contact_emails) > 0)
        or (extraction.leadership and len(extraction.leadership) > 0)
        or (extraction.customer_profile and extraction.confidence_score >= 0.6)
    )

    is_complete = has_basic_info and has_actionable_data

    return is_complete, missing


def should_continue_iteration(state: ResearchState) -> bool:
    """
    Decide whether to continue iterating.

    Args:
        state: Current research state

    Returns:
        True if iteration should continue
    """
    # Don't continue if max iterations reached
    if state.has_reached_max_iterations():
        logger.info("Max iterations reached, stopping")
        return False

    # Don't continue if already complete or failed
    if state.is_complete():
        return False

    # Continue if we have identified missing fields and can still improve
    if state.missing_fields and state.search_available and state.search_queries_made == 0:
        logger.info("Continue: Can still perform search to improve results")
        return True

    # Otherwise stop (single-pass extraction is usually sufficient)
    return False
