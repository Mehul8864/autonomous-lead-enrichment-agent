"""Serializers for converting models to output format."""

from lead_enrichment.models import CompanyIntelligence


def intelligence_to_dict(intelligence: CompanyIntelligence) -> dict:
    """
    Convert CompanyIntelligence to serializable dictionary.

    Args:
        intelligence: Company intelligence instance

    Returns:
        Dictionary representation
    """
    return {
        "company_name": intelligence.company_name,
        "domain": intelligence.domain,
        "company_overview": intelligence.company_overview,
        "target_audience": intelligence.target_audience,
        "contact_emails": intelligence.contact_emails,
        "leadership": [
            {
                "full_name": member.full_name,
                "role": member.role,
                "linkedin_url": str(member.linkedin_url) if member.linkedin_url else None,
                "source_url": str(member.source_url) if member.source_url else None,
            }
            for member in intelligence.leadership
        ],
        "confidence_score": intelligence.confidence_score,
        "confidence_rationale": intelligence.confidence_rationale,
        "source_urls": [str(url) for url in intelligence.source_urls],
        "processing_status": intelligence.processing_status.value,
        "warnings": intelligence.warnings,
        "evidence": [
            {
                "field_name": ev.field_name,
                "source_url": str(ev.source_url),
                "excerpt": ev.excerpt,
            }
            for ev in intelligence.evidence
        ],
        "extraction_timestamp": intelligence.extraction_timestamp.isoformat(),
    }
