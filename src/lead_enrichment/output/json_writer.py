"""JSON output writer for company intelligence."""

import json
from datetime import datetime
from pathlib import Path

from pydantic import HttpUrl

from lead_enrichment.logging_config import get_logger
from lead_enrichment.models import CompanyIntelligence
from lead_enrichment.output.metadata import create_metadata
from lead_enrichment.output.serializers import intelligence_to_dict

logger = get_logger(__name__)


def write_json_output(
    intelligence_results: dict[str, CompanyIntelligence],
    output_path: Path,
    model: str = "gpt-4o-mini",
    version: str = "1.0.0",
) -> None:
    """
    Write company intelligence to JSON file.

    Args:
        intelligence_results: Dictionary mapping domain to intelligence
        output_path: Output file path
        model: OpenAI model used
        version: System version

    Raises:
        IOError: If file write fails
    """
    logger.info(f"Writing JSON output to {output_path}")

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create metadata
    metadata = create_metadata(
        intelligence_results=intelligence_results,
        model=model,
        version=version,
    )

    # Serialize companies
    companies_data = []
    for domain, intelligence in intelligence_results.items():
        company_data = intelligence_to_dict(intelligence)
        companies_data.append(company_data)

    # Assemble complete output
    output_data = {
        "metadata": metadata,
        "companies": companies_data,
    }

    # Write atomically using temp file
    temp_path = output_path.with_suffix(".tmp")

    try:
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        # Atomic replace
        temp_path.replace(output_path)

        logger.info(
            f"Successfully wrote {len(companies_data)} companies to {output_path}"
        )

    except Exception as e:
        logger.error(f"Failed to write JSON output: {e}")
        # Clean up temp file if it exists
        if temp_path.exists():
            temp_path.unlink()
        raise IOError(f"Failed to write JSON output: {e}") from e


def write_json_string(
    intelligence_results: dict[str, CompanyIntelligence],
    model: str = "gpt-4o-mini",
    version: str = "1.0.0",
) -> str:
    """
    Generate JSON string without writing to file.

    Args:
        intelligence_results: Dictionary mapping domain to intelligence
        model: OpenAI model used
        version: System version

    Returns:
        JSON string
    """
    metadata = create_metadata(
        intelligence_results=intelligence_results,
        model=model,
        version=version,
    )

    companies_data = [
        intelligence_to_dict(intel) for intel in intelligence_results.values()
    ]

    output_data = {
        "metadata": metadata,
        "companies": companies_data,
    }

    return json.dumps(output_data, indent=2, ensure_ascii=False)
