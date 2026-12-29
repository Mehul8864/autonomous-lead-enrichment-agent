"""Tests for confidence scoring."""

from lead_enrichment.llm.confidence import calculate_confidence, identify_missing_fields
from lead_enrichment.llm.models import (
    CompanyIntelligenceExtraction,
    LeadershipExtraction,
)


def test_confidence_minimum():
    """Test minimum confidence score."""
    extraction = CompanyIntelligenceExtraction(domain="example.com")
    score = calculate_confidence(extraction)
    assert score == 0.0


def test_confidence_complete():
    """Test confidence with complete data."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Acme Corp",
        company_overview="We build software. We serve enterprises.",
    )
    extraction.customer_profile.target_audience = "Developers"
    extraction.public_contacts.contact_emails.append("contact@example.com")
    extraction.leadership.append(
        LeadershipExtraction(
            full_name="Jane Doe",
            job_title="CEO",
            linkedin_url="https://www.linkedin.com/in/janedoe",
        )
    )

    score = calculate_confidence(extraction)
    assert score >= 0.8


def test_identify_missing_fields():
    """Test missing fields identification."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com", company_name="Acme Corp"
    )

    missing = identify_missing_fields(extraction)

    assert "company_overview" in missing
    assert "target_audience" in missing
    assert "contact_emails" in missing
    assert "leadership" in missing
    assert "company_name" not in missing


def test_cost_estimation():
    """Test cost estimation."""
    from lead_enrichment.llm.cost_tracker import estimate_cost

    cost = estimate_cost("gpt-4o-mini", 1000, 500)
    assert cost is not None
    assert cost > 0

    # Unknown model
    cost = estimate_cost("unknown-model", 1000, 500)
    assert cost is None
