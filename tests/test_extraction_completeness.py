"""Tests for extraction completeness validation."""

from lead_enrichment.llm.models import (
    CompanyIntelligenceExtraction,
    PublicContacts,
)


def test_is_complete_with_full_data():
    """Test that is_complete returns True with all required data."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        leadership=[],
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.8,
    )

    assert extraction.is_complete() is True


def test_is_complete_with_leadership_no_emails():
    """Test that is_complete returns True with leadership but no emails."""
    from lead_enrichment.llm.models import LeadershipExtraction

    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        leadership=[LeadershipExtraction(full_name="John Doe", job_title="CEO", confidence=0.9)],
        public_contacts=PublicContacts(contact_emails=[]),
        confidence_score=0.8,
    )

    assert extraction.is_complete() is True


def test_is_complete_missing_company_name():
    """Test that is_complete returns False when company_name is missing."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name=None,
        company_overview="A company that builds software. They serve developers.",
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.8,
    )

    assert extraction.is_complete() is False


def test_is_complete_missing_overview():
    """Test that is_complete returns False when overview is missing."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview=None,
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.8,
    )

    assert extraction.is_complete() is False


def test_is_complete_no_contacts_or_leadership():
    """Test that is_complete returns False with no emails or leadership."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        leadership=[],
        public_contacts=PublicContacts(contact_emails=[]),
        confidence_score=0.8,
    )

    assert extraction.is_complete() is False


def test_is_complete_low_confidence():
    """Test that is_complete returns False when confidence is too low."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.2,  # Below threshold
    )

    assert extraction.is_complete() is False


def test_is_complete_exact_confidence_threshold():
    """Test that is_complete returns True at exact confidence threshold."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.3,  # Exact threshold
    )

    assert extraction.is_complete() is True


def test_empty_leadership_list_valid():
    """Test that empty leadership list is valid (but needs emails)."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        leadership=[],
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.8,
    )

    # Empty leadership is valid if we have emails
    assert extraction.is_complete() is True
    assert len(extraction.leadership) == 0


def test_empty_evidence_list_valid():
    """Test that empty evidence list is valid."""
    extraction = CompanyIntelligenceExtraction(
        domain="example.com",
        company_name="Example Corp",
        company_overview="Example Corp builds software. They serve developers.",
        evidence=[],
        public_contacts=PublicContacts(contact_emails=["hello@example.com"]),
        confidence_score=0.8,
    )

    # Empty evidence is valid (evidence is optional)
    assert extraction.is_complete() is True
    assert len(extraction.evidence) == 0
