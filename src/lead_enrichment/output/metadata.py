"""Output metadata generation."""

from datetime import datetime

from lead_enrichment.models import CompanyIntelligence, ProcessingStatus


def create_metadata(
    intelligence_results: dict[str, CompanyIntelligence],
    model: str,
    version: str,
) -> dict:
    """
    Create metadata for output.

    Args:
        intelligence_results: Intelligence results
        model: Model used
        version: System version

    Returns:
        Metadata dictionary
    """
    total_domains = len(intelligence_results)
    successful = sum(
        1
        for intel in intelligence_results.values()
        if intel.processing_status == ProcessingStatus.COMPLETED
    )
    failed = sum(
        1
        for intel in intelligence_results.values()
        if intel.processing_status == ProcessingStatus.FAILED
    )

    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "total_domains": total_domains,
        "successful_domains": successful,
        "failed_domains": failed,
        "model": model,
        "version": version,
    }
