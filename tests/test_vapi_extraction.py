"""Regression test for Vapi extraction quality."""
import pytest

from lead_enrichment.crawler.models import CrawledPage
from lead_enrichment.extraction.token_optimizer import (
    calculate_page_relevance_score,
    optimize_content_for_tokens,
)


def test_homepage_gets_high_priority():
    """Test that homepage URLs receive highest priority in content optimization."""
    # Create a homepage
    homepage = CrawledPage(
        original_url="https://vapi.ai/",
        final_url="https://vapi.ai/",
        title="Vapi - Build Advanced Voice AI Agents",
        status_code=200,
        clean_content="Vapi provides a unified platform for building voice AI agents.",
        content_length=100,
    )

    # Create a documentation page
    docs_page = CrawledPage(
        original_url="https://docs.vapi.ai/api/endpoints",
        final_url="https://docs.vapi.ai/api/endpoints",
        title="API Endpoints | Vapi",
        status_code=200,
        clean_content="API endpoint documentation for Vapi.",
        content_length=100,
    )

    homepage_score = calculate_page_relevance_score(homepage)
    docs_score = calculate_page_relevance_score(docs_page)

    # Homepage should have significantly higher score
    assert homepage_score > docs_score, "Homepage should be prioritized over docs pages"
    assert homepage_score >= 50, "Homepage should get base priority of 50+"


def test_introduction_pages_get_priority():
    """Test that documentation introduction pages receive elevated priority."""
    intro_page = CrawledPage(
        original_url="https://docs.vapi.ai/quickstart/introduction",
        final_url="https://docs.vapi.ai/quickstart/introduction",
        title="Introduction | Vapi",
        status_code=200,
        clean_content="Welcome to Vapi. This introduction explains what Vapi does.",
        content_length=100,
    )

    generic_page = CrawledPage(
        original_url="https://docs.vapi.ai/api/advanced",
        final_url="https://docs.vapi.ai/api/advanced",
        title="Advanced API Usage | Vapi",
        status_code=200,
        clean_content="Advanced API usage patterns.",
        content_length=100,
    )

    intro_score = calculate_page_relevance_score(intro_page)
    generic_score = calculate_page_relevance_score(generic_page)

    # Introduction page should have higher score
    assert intro_score > generic_score, "Introduction pages should be prioritized"


def test_vapi_homepage_included_in_optimization():
    """Test that Vapi homepage is included when optimizing content for token budget."""
    homepage = CrawledPage(
        original_url="https://vapi.ai/",
        final_url="https://vapi.ai/",
        title="Vapi - Build Advanced Voice AI Agents",
        status_code=200,
        clean_content="Vapi is a unified platform for building, testing, and deploying voice AI agents at enterprise scale.",
        content_length=100,
    )

    other_page = CrawledPage(
        original_url="https://vapi.ai/pricing",
        final_url="https://vapi.ai/pricing",
        title="Pricing | Vapi",
        status_code=200,
        clean_content="Pricing information for Vapi platform.",
        content_length=50,
    )

    pages = [homepage, other_page]

    # Optimize with reasonable token budget
    result = optimize_content_for_tokens(
        pages=pages,
        max_tokens=5000,
        domain="vapi.ai",
        model="gpt-4o-mini",
    )

    # Homepage should be in source URLs
    homepage_url = str(homepage.final_url)
    source_urls_str = [str(url) for url in result.source_urls]
    
    assert homepage_url in source_urls_str, "Homepage should be included in optimized content"
    # Homepage should be first (highest priority)
    assert source_urls_str[0] == homepage_url, "Homepage should be first in priority order"


def test_company_overview_extractable_from_homepage_content():
    """Test that realistic homepage content is sufficient for company overview extraction.
    
    This is a regression test to prevent the issue where Vapi.ai homepage content
    was being dropped during token optimization, resulting in null company_overview.
    """
    # Simulate realistic homepage content
    homepage = CrawledPage(
        original_url="https://vapi.ai/",
        final_url="https://vapi.ai/",
        title="Vapi - Build Advanced Voice AI Agents",
        status_code=200,
        clean_content="""
        Vapi - Build Advanced Voice AI Agents
        
        One platform for all your voice agents.
        Orchestration, real-time monitoring, and enterprise-grade configurability built for scale.
        
        Build, test, and deploy in minutes.
        
        Trusted at enterprise scale.
        Built for Enterprises.
        Everything a Fortune 100 needs to deploy at scale.
        
        SOC 2, HIPAA, and PCI compliant.
        """,
        content_length=400,
    )

    # Optimize content
    result = optimize_content_for_tokens(
        pages=[homepage],
        max_tokens=5000,
        domain="vapi.ai",
        model="gpt-4o-mini",
    )

    # Verify homepage is included
    assert len(result.source_urls) > 0, "Should include homepage"
    assert str(result.source_urls[0]) == "https://vapi.ai/", "Homepage should be first"
    
    # Verify content is present
    assert "Build Advanced Voice AI Agents" in result.combined_content
    assert "platform for all your voice agents" in result.combined_content
    
    # This content should be sufficient for LLM to extract:
    # - Company overview: mentions "platform", "voice agents", "enterprise scale"
    # - Target audience: mentions "Enterprises", "Fortune 100"
