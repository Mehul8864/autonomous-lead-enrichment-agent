"""Tests for parallel domain processing."""

import asyncio

import pytest

from lead_enrichment.config import Settings
from lead_enrichment.extraction.parallel_processor import ParallelProcessor
from lead_enrichment.models import CompanyIntelligence, ProcessingStatus


@pytest.fixture
def settings():
    """Test settings."""
    return Settings(
        openai_api_key="test-key",
        max_concurrent_domains=2,
    )


@pytest.fixture
def processor(settings):
    """Create parallel processor."""
    return ParallelProcessor(settings)


@pytest.mark.asyncio
async def test_process_domains_parallel(processor):
    """Test parallel domain processing."""
    processed_domains = []

    async def mock_process(domain: str) -> CompanyIntelligence:
        """Mock processing function."""
        processed_domains.append(domain)
        await asyncio.sleep(0.1)  # Simulate work
        return CompanyIntelligence(
            domain=domain,
            company_name=f"{domain} Corp",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    domains = ["example1.com", "example2.com", "example3.com"]
    results = await processor.process_domains(domains, mock_process)

    assert len(results) == 3
    assert all(d in results for d in domains)
    assert all(isinstance(r, CompanyIntelligence) for r in results.values())
    assert len(processed_domains) == 3


@pytest.mark.asyncio
async def test_process_domains_with_error(processor):
    """Test that one failed domain doesn't stop others."""

    async def mock_process_with_error(domain: str) -> CompanyIntelligence:
        """Mock processing that fails for specific domain."""
        if domain == "fail.com":
            raise ValueError("Intentional test error")

        return CompanyIntelligence(
            domain=domain,
            company_name=f"{domain} Corp",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    domains = ["good1.com", "fail.com", "good2.com"]
    results = await processor.process_domains(domains, mock_process_with_error)

    assert len(results) == 3
    # Failed domain should have failed status
    assert results["fail.com"].processing_status == ProcessingStatus.FAILED
    # Successful domains should be completed
    assert results["good1.com"].processing_status == ProcessingStatus.COMPLETED
    assert results["good2.com"].processing_status == ProcessingStatus.COMPLETED


@pytest.mark.asyncio
async def test_process_domains_sequentially(processor):
    """Test sequential processing."""
    call_order = []

    async def mock_process(domain: str) -> CompanyIntelligence:
        """Mock processing that tracks order."""
        call_order.append(domain)
        await asyncio.sleep(0.05)
        return CompanyIntelligence(
            domain=domain,
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    domains = ["first.com", "second.com", "third.com"]
    results = await processor.process_domains_sequentially(domains, mock_process)

    assert len(results) == 3
    # Should be called in order
    assert call_order == domains


@pytest.mark.asyncio
async def test_concurrency_limit(settings):
    """Test that concurrency limit is respected."""
    processor = ParallelProcessor(settings)
    concurrent_count = []
    max_concurrent = 0

    async def mock_process(domain: str) -> CompanyIntelligence:
        """Mock processing that tracks concurrency."""
        nonlocal max_concurrent
        concurrent_count.append(1)
        max_concurrent = max(max_concurrent, len(concurrent_count))
        await asyncio.sleep(0.1)
        concurrent_count.pop()

        return CompanyIntelligence(
            domain=domain,
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    # Process more domains than concurrency limit
    domains = [f"domain{i}.com" for i in range(5)]
    await processor.process_domains(domains, mock_process)

    # Max concurrent should not exceed limit
    assert max_concurrent <= settings.max_concurrent_domains


@pytest.mark.asyncio
async def test_groq_concurrency_limit():
    """Test that Groq uses lower concurrency limit."""
    groq_settings = Settings(
        llm_provider="groq",
        groq_api_key="test-key",
        max_concurrent_domains=3,
        groq_max_concurrent_domains=1,
    )

    processor = ParallelProcessor(groq_settings)

    # Should use Groq-specific concurrency
    assert processor.max_concurrent == 1

    concurrent_count = []
    max_concurrent = 0

    async def mock_process(domain: str) -> CompanyIntelligence:
        """Mock processing that tracks concurrency."""
        nonlocal max_concurrent
        concurrent_count.append(1)
        max_concurrent = max(max_concurrent, len(concurrent_count))
        await asyncio.sleep(0.05)
        concurrent_count.pop()

        return CompanyIntelligence(
            domain=domain,
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )

    # Process multiple domains
    domains = [f"domain{i}.com" for i in range(3)]
    await processor.process_domains(domains, mock_process)

    # Max concurrent should be 1 for Groq
    assert max_concurrent == 1


@pytest.mark.asyncio
async def test_openai_uses_standard_concurrency():
    """Test that OpenAI uses standard concurrency limit."""
    openai_settings = Settings(
        llm_provider="openai",
        openai_api_key="test-key",
        max_concurrent_domains=3,
        groq_max_concurrent_domains=1,
    )

    processor = ParallelProcessor(openai_settings)

    # Should use standard concurrency for OpenAI
    assert processor.max_concurrent == 3
