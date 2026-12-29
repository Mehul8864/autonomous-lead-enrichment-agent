"""Tests for Pydantic data models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from lead_enrichment.models import (
    CompanyIntelligence,
    Evidence,
    LeadershipMember,
    ProcessingStatus,
)


def test_leadership_member_valid():
    """Test valid leadership member creation."""
    member = LeadershipMember(
        full_name="Jane Doe",
        role="Chief Technology Officer",
        linkedin_url="https://www.linkedin.com/in/janedoe",
        source_url="https://example.com/team",
    )
    
    assert member.full_name == "Jane Doe"
    assert member.role == "Chief Technology Officer"
    assert "linkedin.com/in/janedoe" in str(member.linkedin_url)


def test_leadership_member_invalid_linkedin():
    """Test that non-LinkedIn URLs are rejected."""
    with pytest.raises(ValidationError) as exc_info:
        LeadershipMember(
            full_name="Jane Doe",
            role="CTO",
            linkedin_url="https://twitter.com/janedoe",
        )
    
    assert "linkedin.com" in str(exc_info.value).lower()


def test_leadership_member_minimum_fields():
    """Test leadership member with only required fields."""
    member = LeadershipMember(
        full_name="John Smith",
        role="CEO",
    )
    
    assert member.full_name == "John Smith"
    assert member.role == "CEO"
    assert member.linkedin_url is None
    assert member.source_url is None


def test_evidence_creation():
    """Test evidence model creation."""
    evidence = Evidence(
        field_name="company_name",
        source_url="https://example.com/about",
        excerpt="Acme Corporation is a leading provider...",
    )
    
    assert evidence.field_name == "company_name"
    assert evidence.excerpt.startswith("Acme Corporation")


def test_company_intelligence_defaults():
    """Test CompanyIntelligence with minimal data."""
    intel = CompanyIntelligence(domain="example.com")
    
    assert intel.domain == "example.com"
    assert intel.company_name is None
    assert intel.confidence_score == 0.0
    assert intel.processing_status == ProcessingStatus.PENDING
    assert len(intel.warnings) == 0
    assert len(intel.leadership) == 0


def test_company_intelligence_confidence_bounds():
    """Test confidence score must be between 0 and 1."""
    # Valid
    intel = CompanyIntelligence(domain="example.com", confidence_score=0.75)
    assert intel.confidence_score == 0.75
    
    # Invalid - too low
    with pytest.raises(ValidationError):
        CompanyIntelligence(domain="example.com", confidence_score=-0.1)
    
    # Invalid - too high
    with pytest.raises(ValidationError):
        CompanyIntelligence(domain="example.com", confidence_score=1.5)


def test_company_intelligence_confidence_rounding():
    """Test that confidence scores are rounded to 2 decimals."""
    intel = CompanyIntelligence(domain="example.com", confidence_score=0.123456)
    assert intel.confidence_score == 0.12


def test_company_intelligence_email_validation():
    """Test email validation and uniqueness."""
    intel = CompanyIntelligence(
        domain="example.com",
        contact_emails=["contact@example.com", "sales@example.com"],
    )
    
    assert len(intel.contact_emails) == 2
    
    # Test invalid email
    with pytest.raises(ValidationError):
        CompanyIntelligence(
            domain="example.com",
            contact_emails=["not-an-email"],
        )


def test_company_intelligence_unique_emails():
    """Test that duplicate emails are removed."""
    intel = CompanyIntelligence(
        domain="example.com",
        contact_emails=[
            "contact@example.com",
            "sales@example.com",
            "contact@example.com",  # Duplicate
        ],
    )
    
    assert len(intel.contact_emails) == 2
    assert intel.contact_emails[0] == "contact@example.com"
    assert intel.contact_emails[1] == "sales@example.com"


def test_company_intelligence_add_warning():
    """Test adding warnings to intelligence record."""
    intel = CompanyIntelligence(domain="example.com")
    
    intel.add_warning("Failed to extract leadership")
    intel.add_warning("Limited page access")
    intel.add_warning("Failed to extract leadership")  # Duplicate
    
    assert len(intel.warnings) == 2
    assert "Failed to extract leadership" in intel.warnings
    assert "Limited page access" in intel.warnings


def test_company_intelligence_is_complete():
    """Test completeness check."""
    # Incomplete
    intel = CompanyIntelligence(domain="example.com")
    assert intel.is_complete() is False
    
    # Complete
    intel = CompanyIntelligence(
        domain="example.com",
        company_name="Acme Corp",
        company_overview="Acme provides software solutions. We help businesses grow.",
        contact_emails=["contact@example.com"],
        confidence_score=0.8,
    )
    assert intel.is_complete() is True


def test_company_overview_sentence_limit():
    """Test that overly long overviews are rejected."""
    # Valid - 2 sentences
    intel = CompanyIntelligence(
        domain="example.com",
        company_overview="We build software. Our products are great.",
    )
    assert intel.company_overview is not None
    
    # Invalid - too many sentences
    with pytest.raises(ValidationError):
        CompanyIntelligence(
            domain="example.com",
            company_overview="First sentence. Second sentence. Third sentence. Fourth sentence.",
        )


def test_company_intelligence_full_model():
    """Test creating a complete company intelligence record."""
    intel = CompanyIntelligence(
        company_name="Acme Corporation",
        domain="acme.com",
        company_overview="Acme builds B2B SaaS tools. We serve enterprise customers.",
        target_audience="Enterprise companies with 500+ employees",
        contact_emails=["contact@acme.com", "sales@acme.com"],
        leadership=[
            LeadershipMember(
                full_name="Jane Smith",
                role="CEO",
                linkedin_url="https://www.linkedin.com/in/janesmith",
            ),
            LeadershipMember(
                full_name="John Doe",
                role="CTO",
                linkedin_url="https://www.linkedin.com/in/johndoe",
            ),
        ],
        confidence_score=0.85,
        confidence_rationale="High-quality extraction from official pages",
        source_urls=["https://acme.com", "https://acme.com/about"],
        processing_status=ProcessingStatus.COMPLETED,
    )
    
    assert intel.company_name == "Acme Corporation"
    assert len(intel.leadership) == 2
    assert intel.is_complete() is True
    assert intel.processing_status == ProcessingStatus.COMPLETED


def test_company_intelligence_serialization():
    """Test JSON serialization of company intelligence."""
    intel = CompanyIntelligence(
        domain="example.com",
        company_name="Test Corp",
        confidence_score=0.9,
    )
    
    json_data = intel.model_dump_json()
    assert "example.com" in json_data
    assert "Test Corp" in json_data
    
    # Test deserialization
    intel_copy = CompanyIntelligence.model_validate_json(json_data)
    assert intel_copy.domain == intel.domain
    assert intel_copy.company_name == intel.company_name
