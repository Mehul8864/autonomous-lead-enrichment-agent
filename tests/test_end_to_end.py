"""End-to-end integration tests for the complete pipeline."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import HttpUrl

from lead_enrichment.agent import ResearchOrchestrator
from lead_enrichment.config import Settings
from lead_enrichment.extraction.parallel_processor import ParallelProcessor
from lead_enrichment.models import CompanyIntelligence, ProcessingStatus
from lead_enrichment.output import write_json_output


@pytest.fixture
def mock_settings():
    """Create mock settings."""
    return Settings(
        openai_api_key="test-key",
        max_pages_per_domain=5,
        max_concurrent_domains=2,
    )


@pytest.mark.asyncio
async def test_three_domain_processing_workflow(mock_settings, tmp_path):
    """Test complete workflow for three target domains."""
    domains = ["postman.com", "supabase.com", "vapi.ai"]

    # Mock the orchestrator's research_company method
    async def mock_research_company(domain):
        return CompanyIntelligence(
            domain=domain,
            company_name=f"{domain.split('.')[0].title()} Inc",
            company_overview=f"Mock company for {domain}. It does interesting things.",
            target_audience="Developers and businesses",
            contact_emails=[f"contact@{domain}"],
            confidence_score=0.75,
            processing_status=ProcessingStatus.COMPLETED,
        )

    orchestrator = ResearchOrchestrator(mock_settings)

    with patch.object(
        orchestrator, "research_company", side_effect=mock_research_company
    ):
        processor = ParallelProcessor(mock_settings)
        results = await processor.process_domains(
            domains=domains, process_func=orchestrator.research_company
        )

    # Verify all three domains processed
    assert len(results) == 3
    assert "postman.com" in results
    assert "supabase.com" in results
    assert "vapi.ai" in results

    # Verify each result
    for domain, intelligence in results.items():
        assert intelligence.processing_status == ProcessingStatus.COMPLETED
        assert intelligence.confidence_score > 0.0
        assert domain in intelligence.domain

    # Test JSON output generation
    output_file = tmp_path / "test_output.json"
    write_json_output(results, output_file, model="gpt-4o-mini", version="1.0.0")

    assert output_file.exists()

    # Verify JSON structure
    with open(output_file) as f:
        data = json.load(f)

    assert "metadata" in data
    assert "companies" in data
    assert data["metadata"]["total_domains"] == 3
    assert len(data["companies"]) == 3


@pytest.mark.asyncio
async def test_domain_failure_isolation(mock_settings):
    """Test that one failed domain doesn't crash others."""

    async def mock_research_with_failure(domain):
        if domain == "fail.com":
            raise ValueError("Intentional failure")
        return CompanyIntelligence(
            domain=domain,
            company_name=f"{domain} Corp",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    orchestrator = ResearchOrchestrator(mock_settings)

    with patch.object(
        orchestrator, "research_company", side_effect=mock_research_with_failure
    ):
        processor = ParallelProcessor(mock_settings)
        results = await processor.process_domains(
            domains=["good1.com", "fail.com", "good2.com"],
            process_func=orchestrator.research_company,
        )

    # All three domains should have results
    assert len(results) == 3

    # Failed domain should be marked as failed
    assert results["fail.com"].processing_status == ProcessingStatus.FAILED

    # Successful domains should be completed
    assert results["good1.com"].processing_status == ProcessingStatus.COMPLETED
    assert results["good2.com"].processing_status == ProcessingStatus.COMPLETED


@pytest.mark.asyncio
async def test_company_overview_validation():
    """Test that company overviews are properly validated."""
    from lead_enrichment.models import CompanyIntelligence

    # Valid 2-sentence overview
    intelligence = CompanyIntelligence(
        domain="example.com",
        company_overview="This is sentence one. This is sentence two.",
        processing_status=ProcessingStatus.COMPLETED,
        confidence_score=0.8,
    )
    assert intelligence.company_overview is not None

    # None is acceptable
    intelligence2 = CompanyIntelligence(
        domain="example.com",
        company_overview=None,
        processing_status=ProcessingStatus.COMPLETED,
        confidence_score=0.5,
    )
    assert intelligence2.company_overview is None


def test_email_extraction_validation():
    """Test that email extraction validates properly."""
    from pydantic import ValidationError

    from lead_enrichment.models import CompanyIntelligence

    # Valid emails
    intelligence = CompanyIntelligence(
        domain="example.com",
        contact_emails=["contact@example.com", "support@example.com"],
        processing_status=ProcessingStatus.COMPLETED,
        confidence_score=0.8,
    )
    assert len(intelligence.contact_emails) == 2

    # Invalid email should raise validation error
    with pytest.raises(ValidationError):
        CompanyIntelligence(
            domain="example.com",
            contact_emails=["not-an-email"],
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )


def test_linkedin_url_validation():
    """Test LinkedIn URL validation."""
    from lead_enrichment.models import LeadershipMember

    # Valid LinkedIn URL - should work
    member = LeadershipMember(
        full_name="John Doe",
        role="CEO",
        linkedin_url=HttpUrl("https://www.linkedin.com/in/johndoe"),
    )
    # URLs are normalized by Pydantic, may add trailing slash
    assert "linkedin.com" in str(member.linkedin_url)
    assert member.full_name == "John Doe"

    # None is acceptable
    member2 = LeadershipMember(
        full_name="Jane Doe", role="CTO", linkedin_url=None
    )
    assert member2.linkedin_url is None


def test_confidence_score_range():
    """Test that confidence scores are within valid range."""
    from lead_enrichment.models import CompanyIntelligence

    # Valid scores
    for score in [0.0, 0.5, 1.0]:
        intelligence = CompanyIntelligence(
            domain="example.com",
            confidence_score=score,
            processing_status=ProcessingStatus.COMPLETED,
        )
        assert 0.0 <= intelligence.confidence_score <= 1.0

    # Invalid scores should be caught by validation
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        CompanyIntelligence(
            domain="example.com",
            confidence_score=1.5,  # > 1.0
            processing_status=ProcessingStatus.COMPLETED,
        )


@pytest.mark.asyncio
async def test_resource_cleanup():
    """Test that browser and client resources are properly closed."""
    mock_settings = Settings(openai_api_key="test-key")

    orchestrator = ResearchOrchestrator(mock_settings)

    # Mock the close methods
    orchestrator.crawler_tool.close = AsyncMock()
    orchestrator.llm_tool.close = AsyncMock()
    orchestrator.linkedin_tool.close = AsyncMock()

    await orchestrator.close()

    # Verify all resources were closed
    orchestrator.crawler_tool.close.assert_called_once()
    orchestrator.llm_tool.close.assert_called_once()
    orchestrator.linkedin_tool.close.assert_called_once()


def test_output_json_structure_validation(tmp_path):
    """Test that output JSON has correct structure."""
    results = {
        "example.com": CompanyIntelligence(
            domain="example.com",
            company_name="Example Corp",
            confidence_score=0.75,
            processing_status=ProcessingStatus.COMPLETED,
        )
    }

    output_file = tmp_path / "test.json"
    write_json_output(results, output_file, model="gpt-4o-mini", version="1.0.0")

    with open(output_file) as f:
        data = json.load(f)

    # Verify required top-level keys
    assert "metadata" in data
    assert "companies" in data

    # Verify metadata structure
    metadata = data["metadata"]
    assert "generated_at" in metadata
    assert "total_domains" in metadata
    assert "successful_domains" in metadata
    assert "failed_domains" in metadata
    assert "model" in metadata
    assert "version" in metadata

    # Verify companies structure
    companies = data["companies"]
    assert len(companies) == 1

    company = companies[0]
    assert "domain" in company
    assert "company_name" in company
    assert "confidence_score" in company
    assert "processing_status" in company
