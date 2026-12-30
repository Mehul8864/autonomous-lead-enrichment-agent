"""LinkedIn profile discovery using external search."""

from lead_enrichment.logging_config import get_logger
from lead_enrichment.models import LeadershipMember
from lead_enrichment.search.client import SearchClient
from lead_enrichment.search.models import SearchResult
from lead_enrichment.search.query_builder import build_linkedin_search_query

logger = get_logger(__name__)


def calculate_match_confidence(
    result: SearchResult,
    person_name: str,
    company_name: str,
) -> float:
    """
    Calculate confidence that a search result matches the target person.

    Args:
        result: Search result to evaluate
        person_name: Target person's name
        company_name: Company name

    Returns:
        Confidence score (0.0 to 1.0)
    """
    score = 0.0
    title_lower = result.title.lower()
    snippet_lower = (result.snippet or "").lower()
    name_parts = person_name.lower().split()

    # Check if name parts appear in title
    name_in_title = sum(1 for part in name_parts if part in title_lower)
    if name_in_title == len(name_parts):
        score += 0.5  # Full name in title is strong signal
    elif name_in_title > 0:
        score += 0.2 * name_in_title  # Partial name match

    # Check if company name appears
    company_lower = company_name.lower()
    if company_lower in title_lower:
        score += 0.3
    elif company_lower in snippet_lower:
        score += 0.15

    # Check URL is actually LinkedIn
    url_str = str(result.url).lower()
    if "linkedin.com/in/" in url_str:
        score += 0.2
    elif "linkedin.com" in url_str:
        score += 0.1

    # Use search engine's score if available
    if result.score is not None:
        score = (score + result.score) / 2

    return min(1.0, score)


async def discover_linkedin_profile(
    leadership_member: LeadershipMember,
    company_name: str,
    search_client: SearchClient,
    min_confidence: float = 0.7,
) -> tuple[str | None, float, str | None]:
    """
    Attempt to discover a LinkedIn profile for a leadership member.

    Args:
        leadership_member: Leadership member missing LinkedIn URL
        company_name: Company name
        search_client: Search client instance
        min_confidence: Minimum confidence threshold (0.0-1.0)

    Returns:
        Tuple of (linkedin_url, confidence_score, search_query)
        Returns (None, 0.0, None) if no confident match found
    """
    # Check if search is available (synchronous method)
    is_available = search_client.is_available()
    if not is_available:
        logger.debug("Search unavailable, skipping LinkedIn discovery")
        return None, 0.0, None

    # Build search query
    query = build_linkedin_search_query(
        person_name=leadership_member.full_name,
        company_name=company_name,
        role=leadership_member.role,
    )

    try:
        # Search with LinkedIn domain focus
        response = await search_client.search(
            query=query,
            max_results=5,
            include_domains=["linkedin.com"],
        )

        if not response.results:
            logger.debug(f"No search results for {leadership_member.full_name}")
            return None, 0.0, query

        # Evaluate each result
        best_match: SearchResult | None = None
        best_confidence = 0.0

        for result in response.results:
            # Only consider LinkedIn URLs
            if "linkedin.com/in/" not in str(result.url).lower():
                continue

            confidence = calculate_match_confidence(
                result=result,
                person_name=leadership_member.full_name,
                company_name=company_name,
            )

            if confidence > best_confidence:
                best_match = result
                best_confidence = confidence

        # Return result if confidence is sufficient
        if best_match and best_confidence >= min_confidence:
            logger.info(
                f"Found LinkedIn profile for {leadership_member.full_name} "
                f"(confidence: {best_confidence:.2f})"
            )
            return str(best_match.url), best_confidence, query
        else:
            logger.debug(
                f"No confident match for {leadership_member.full_name} "
                f"(best: {best_confidence:.2f})"
            )
            return None, best_confidence, query

    except Exception as e:
        logger.warning(
            f"LinkedIn discovery failed for {leadership_member.full_name}: {e}"
        )
        return None, 0.0, query
