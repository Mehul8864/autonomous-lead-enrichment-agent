"""Build focused search queries for leadership discovery."""

from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


def build_linkedin_search_query(
    person_name: str,
    company_name: str,
    role: str | None = None,
) -> str:
    """
    Build a focused search query to find a person's LinkedIn profile.

    Args:
        person_name: Full name of the person
        company_name: Company name
        role: Optional job title/role

    Returns:
        Formatted search query
    """
    # Basic query with name and company
    query_parts = [person_name, company_name, "linkedin"]

    # Add role if available and meaningful
    if role and len(role) > 3:
        # Clean role for search
        clean_role = role.lower().strip()
        # Add role if it's not too generic
        if clean_role not in ["member", "employee", "staff"]:
            query_parts.insert(2, role)

    query = " ".join(query_parts)
    logger.debug(f"Built LinkedIn search query: {query}")
    return query


def build_company_search_query(domain: str) -> str:
    """
    Build a search query to find company information.

    Args:
        domain: Company domain

    Returns:
        Formatted search query
    """
    # Extract company name from domain if possible
    company_base = domain.split(".")[0] if "." in domain else domain
    query = f"{company_base} company about"
    logger.debug(f"Built company search query: {query}")
    return query


def build_contact_search_query(domain: str) -> str:
    """
    Build a search query to find company contact information.

    Args:
        domain: Company domain

    Returns:
        Formatted search query
    """
    query = f"{domain} contact email"
    logger.debug(f"Built contact search query: {query}")
    return query
