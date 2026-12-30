"""Tests for LLM extraction models."""

import pytest
from pydantic import ValidationError

from lead_enrichment.llm.models import (
    CompanyIntelligenceExtraction,
    CustomerProfile,
    ExtractionEvidence,
    LeadershipExtraction,
    PublicContacts,
)


def test_leadership_extraction_valid():
    """Test creating a valid leadership extraction."""
    leader = LeadershipExtraction(
        full_name="Jane Doe",
        job_title="Chief Executive Officer",
        linkedin_url="https://www.linkedin.com/in/janedoe",
        supporting_source_url="https://example.com/team",
        confidence=0.9,
    )

    assert leader.full_name == "Jane Doe"
    assert leader.job_title == "Chief Executive Officer"
    assert leader.confidence == 0.9


def test_leadership_extraction_invalid_linkedin():
    """Test that non-LinkedIn URLs are rejected."""
    with pytest.raises(ValidationError) as exc_info:
        LeadershipExtraction(
            full_name="Jane Doe",
            job_title="CEO",
            linkedin_url="https://twitter.com/janedoe",
        )

    assert "linkedin.com" in str(exc_info.value).lower()


def test_extraction_evidence_creation():
    """Test creating extraction evidence."""
    evidence = ExtractionEvidence(
        field_name="company_name",
        extracted_value="Acme Corporation",
        source_url="https://example.com/about",
        supporting_excerpt="Welcome to Acme Corporation, the leader in...",
    )

    assert evidence.field_name == "company_name"
    assert evidence.extracted_value == "Acme Corporation"


def test_customer_profile_creation():
    """Test creating a customer profile."""
    profile = CustomerProfile(
        target_audience="Enterprise software companies",
        customer_segments=["SaaS companies", "Tech startups"],
        ideal_company_types=["B2B", "Enterprise"],
        buyer_personas=["CTOs", "VPs of Engineering"],
        use_cases=["API development", "Testing"],
        target_industries=["Technology", "Finance"],
    )

    assert len(profile.customer_segments) == 2
    assert "CTOs" in profile.buyer_personas


def test_public_contacts_email_validation():
    """Test public contacts email validation."""
    contacts = PublicContacts(
        contact_emails=["contact@example.com", "sales@example.com"],
        contact_page_url="https://example.com/contact",
    )

    assert len(contacts.contact_emails) == 2


def test_public_contacts_unique_emails():
    """Test that duplicate emails are removed."""
    contacts = PublicContacts(
        contact_emails=[
            "contact@example.com",
            "sales@example.com",
            "contact@example.com",  # Duplicate
        ],
    )

    assert len(contacts.contact_emails) == 2


def test_company_intelligence_extraction_defaults():
    """Test company intelligence extraction with minimal data."""
    extraction = CompanyIntelligenceExtraction(domain="example.com")

    assert extraction.domain == "example.com"
    assert extraction.confidence_score == 0.0
    assert extraction.extraction_status == "pending"
    assert len(extraction.leadership) == 0


def test_company_intelligence_extraction_confidence_bounds():
    """Test confidence score must be between 0 and 1."""
    # Valid
    extraction = CompanyIntelligenceExtraction(domain="example.com", confidence_score=0.75)
    assert extraction.confidence_score == 0.75

    # Invalid - too low
    with pytest.raises(ValidationError):
        CompanyIntelligenceExtraction(domain="example.com", confidence_score=-0.1)

    # Invalid - too high
    with pytest.raises(ValidationError):
        CompanyIntelligenceExtraction(domain="example.com", confidence_score=1.5)


def test_company_intelligence_extraction_confidence_rounding():
    """Test that confidence scores are rounded to 2 decimals."""
    extraction = CompanyIntelligenceExtraction(domain="example.com", confidence_score=0.123456)
    assert extraction.confidence_score == 0.12


def test_company_intelligence_extraction_overview_sentences():
    """Test company overview sentence validation."""
    # Valid - 2 sentences
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_overview="We build software. Our products are great.",
    )
    assert extraction.company_overview is not None

    # Too many sentences - should truncate to 2
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_overview="First. Second. Third. Fourth.",
    )
    # Should be truncated to first 2 sentences
    assert extraction.company_overview == "First. Second."


def test_company_intelligence_add_warning():
    """Test adding warnings."""
    extraction = CompanyIntelligenceExtraction(domain="example.com")

    extraction.add_warning("Could not extract headquarters")
    extraction.add_warning("Limited leadership information")
    extraction.add_warning("Could not extract headquarters")  # Duplicate

    assert len(extraction.warnings) == 2


def test_company_intelligence_add_evidence():
    """Test adding evidence."""
    extraction = CompanyIntelligenceExtraction(domain="example.com")

    evidence = ExtractionEvidence(
        field_name="company_name",
        extracted_value="Acme Corp",
        source_url="https://example.com",
        supporting_excerpt="Welcome to Acme Corp",
    )

    extraction.add_evidence(evidence)

    assert len(extraction.evidence) == 1
    assert extraction.evidence[0].field_name == "company_name"


def test_company_intelligence_is_complete():
    """Test completeness check."""
    # Incomplete
    extraction = CompanyIntelligenceExtraction(domain="example.com")
    assert extraction.is_complete() is False

    # Complete
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Acme Corp",
        company_overview="We build software. We serve enterprises.",
        confidence_score=0.8,
    )
    extraction.public_contacts.contact_emails.append("contact@example.com")

    assert extraction.is_complete() is True


def test_company_intelligence_full_extraction():
    """Test creating a complete extraction."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Acme Corporation",
        company_overview="Acme builds B2B SaaS tools. We serve enterprises.",
        industry="Software",
        products_or_services=["API Platform", "Testing Tools"],
        headquarters="San Francisco, CA",
        company_website="https://acme.com",
        confidence_score=0.85,
        confidence_rationale="High-quality extraction from official pages",
        extraction_status="completed",
    )

    extraction.customer_profile.target_audience = "Enterprise developers"
    extraction.customer_profile.customer_segments.append("SaaS companies")

    extraction.public_contacts.contact_emails.append("contact@acme.com")
    extraction.public_contacts.contact_page_url = "https://acme.com/contact"

    leader = LeadershipExtraction(
        full_name="John Doe",
        job_title="CEO",
        linkedin_url="https://www.linkedin.com/in/johndoe",
        confidence=0.9,
    )
    extraction.leadership.append(leader)

    assert extraction.company_name == "Acme Corporation"
    assert len(extraction.products_or_services) == 2
    assert len(extraction.leadership) == 1
    assert extraction.is_complete() is True


def test_company_intelligence_serialization():
    """Test JSON serialization."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Test Corp",
        confidence_score=0.9,
    )

    json_data = extraction.model_dump_json()
    assert "example.com" in json_data
    assert "Test Corp" in json_data

    # Test deserialization
    extraction_copy = CompanyIntelligenceExtraction.model_validate_json(json_data)
    assert extraction_copy.domain == extraction.domain
    assert extraction_copy.company_name == extraction.company_name
