"""Confidence scoring for extracted intelligence."""

from lead_enrichment.llm.models import CompanyIntelligenceExtraction
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def calculate_confidence(extraction: CompanyIntelligenceExtraction) -> float:
    """
    Calculate deterministic confidence score for extraction.

    Args:
        extraction: Extraction result

    Returns:
        Confidence score between 0.0 and 1.0
    """
    score = 0.0

    # Company name (20 points)
    if extraction.company_name:
        score += 0.20

    # Company overview (20 points)
    if extraction.company_overview:
        score += 0.20

    # Customer profile (15 points)
    if extraction.customer_profile and extraction.customer_profile.target_audience:
        score += 0.10
    if extraction.customer_profile and extraction.customer_profile.customer_segments:
        score += 0.05

    # Contacts (15 points)
    if extraction.public_contacts and extraction.public_contacts.contact_emails:
        score += 0.15

    # Leadership (20 points)
    if extraction.leadership:
        score += 0.10
        # Bonus for LinkedIn URLs
        if any(leader.linkedin_url for leader in extraction.leadership):
            score += 0.10

    # Evidence (10 points)
    if extraction.evidence:
        score += 0.10

    return round(min(1.0, score), 2)


def identify_missing_fields(extraction: CompanyIntelligenceExtraction) -> list[str]:
    """
    Identify important missing fields.

    Args:
        extraction: Extraction result

    Returns:
        List of missing field names
    """
    missing = []

    if not extraction.company_name:
        missing.append("company_name")

    if not extraction.company_overview:
        missing.append("company_overview")

    if not extraction.customer_profile or not extraction.customer_profile.target_audience:
        missing.append("target_audience")

    if not extraction.public_contacts or not extraction.public_contacts.contact_emails:
        missing.append("contact_emails")

    if not extraction.leadership:
        missing.append("leadership")

    return missing
