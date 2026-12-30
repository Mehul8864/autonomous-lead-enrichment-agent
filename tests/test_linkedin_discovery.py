"""Tests for LinkedIn profile discovery."""

import pytest
from unittest.mock import AsyncMock
from pydantic import HttpUrl

from lead_enrichment.models import LeadershipMember
from lead_enrichment.search.linkedin_discovery import (
    calculate_match_confidence,
    discover_linkedin_profile,
)
from lead_enrichment.search.models import SearchResult, SearchResponse


def test_calculate_match_confidence_full_match():
    """Test confidence calculation with full name and company match."""
    result = SearchResult(
        title="John Doe - CEO at Acme Corp | LinkedIn",
        url=HttpUrl("https://www.linkedin.com/in/johndoe"),
        snippet="Chief Executive Officer at Acme Corp. Leading innovation...",
        score=0.95,
    )
    
    confidence = calculate_match_confidence(
        result=result,
        person_name="John Doe",
        company_name="Acme Corp",
    )
    
    # Should have high confidence
    assert confidence >= 0.7


def test_calculate_match_confidence_partial_match():
    """Test confidence with partial information."""
    result = SearchResult(
        title="John Smith - Software Engineer",
        url=HttpUrl("https://www.linkedin.com/in/jsmith"),
        snippet="Software engineer with 10 years experience",
    )
    
    confidence = calculate_match_confidence(
        result=result,
        person_name="John Doe",  # Different last name
        company_name="Acme Corp",  # Company not mentioned
    )
    
    # Should have lower confidence
    assert confidence < 0.5


def test_calculate_match_confidence_non_linkedin():
    """Test confidence score for non-LinkedIn URLs."""
    result = SearchResult(
        title="John Doe - CEO at Acme Corp",
        url=HttpUrl("https://twitter.com/johndoe"),  # Not LinkedIn
        snippet="CEO at Acme Corp",
    )
    
    confidence = calculate_match_confidence(
        result=result,
        person_name="John Doe",
        company_name="Acme Corp",
    )
    
    # Should have reduced confidence without LinkedIn URL (name + company = 0.8, no LinkedIn bonus)
    assert confidence <= 0.8


@pytest.mark.asyncio
async def test_discover_linkedin_profile_success():
    """Test successful LinkedIn profile discovery."""
    leadership = LeadershipMember(
        full_name="Jane Smith",
        role="CTO",
    )
    
    mock_search_client = AsyncMock()
    mock_search_client.is_available.return_value = True
    mock_search_client.search.return_value = SearchResponse(
        query="Jane Smith CTO Acme Corp linkedin",
        results=[
            SearchResult(
                title="Jane Smith - CTO at Acme Corp | LinkedIn",
                url=HttpUrl("https://www.linkedin.com/in/janesmith"),
                snippet="Chief Technology Officer at Acme Corp",
                score=0.95,
            )
        ],
        total_results=1,
    )
    
    url, confidence, query = await discover_linkedin_profile(
        leadership_member=leadership,
        company_name="Acme Corp",
        search_client=mock_search_client,
        min_confidence=0.7,
    )
    
    assert url == "https://www.linkedin.com/in/janesmith"
    assert confidence >= 0.7
    assert "Jane Smith" in query
    assert "Acme Corp" in query


@pytest.mark.asyncio
async def test_discover_linkedin_profile_low_confidence():
    """Test that low confidence matches are rejected."""
    leadership = LeadershipMember(
        full_name="John Doe",
        role="Engineer",
    )
    
    mock_search_client = AsyncMock()
    mock_search_client.is_available.return_value = True
    mock_search_client.search.return_value = SearchResponse(
        query="John Doe Engineer Company linkedin",
        results=[
            SearchResult(
                title="John Smith - Different Company",  # Wrong person
                url=HttpUrl("https://www.linkedin.com/in/johnsmith"),
                snippet="Engineer at Different Company",
            )
        ],
        total_results=1,
    )
    
    url, confidence, query = await discover_linkedin_profile(
        leadership_member=leadership,
        company_name="Acme Corp",
        search_client=mock_search_client,
        min_confidence=0.7,
    )
    
    # Should not return URL due to low confidence
    assert url is None
    assert confidence < 0.7


@pytest.mark.asyncio
async def test_discover_linkedin_profile_search_unavailable():
    """Test graceful handling when search is unavailable."""
    from unittest.mock import MagicMock
    
    leadership = LeadershipMember(
        full_name="Jane Doe",
        role="CEO",
    )
    
    # Use MagicMock for synchronous is_available method
    mock_search_client = MagicMock()
    mock_search_client.is_available.return_value = False
    
    url, confidence, query = await discover_linkedin_profile(
        leadership_member=leadership,
        company_name="Acme Corp",
        search_client=mock_search_client,
    )
    
    assert url is None
    assert confidence == 0.0
    assert query is None


@pytest.mark.asyncio
async def test_discover_linkedin_profile_no_results():
    """Test handling when search returns no results."""
    leadership = LeadershipMember(
        full_name="Unknown Person",
        role="Manager",
    )
    
    mock_search_client = AsyncMock()
    mock_search_client.is_available.return_value = True
    mock_search_client.search.return_value = SearchResponse(
        query="Unknown Person Manager Company linkedin",
        results=[],
        total_results=0,
    )
    
    url, confidence, query = await discover_linkedin_profile(
        leadership_member=leadership,
        company_name="Acme Corp",
        search_client=mock_search_client,
    )
    
    assert url is None
    assert confidence == 0.0
    assert query is not None


@pytest.mark.asyncio
async def test_discover_linkedin_profile_filters_non_linkedin():
    """Test that non-LinkedIn URLs are filtered out."""
    leadership = LeadershipMember(
        full_name="John Doe",
        role="CEO",
    )
    
    mock_search_client = AsyncMock()
    mock_search_client.is_available.return_value = True
    mock_search_client.search.return_value = SearchResponse(
        query="John Doe CEO Company linkedin",
        results=[
            SearchResult(
                title="John Doe CEO",
                url=HttpUrl("https://twitter.com/johndoe"),  # Not LinkedIn
                snippet="CEO profile",
            ),
            SearchResult(
                title="John Doe - LinkedIn",
                url=HttpUrl("https://www.linkedin.com/in/johndoe"),  # LinkedIn
                snippet="CEO at Company",
            ),
        ],
        total_results=2,
    )
    
    url, confidence, query = await discover_linkedin_profile(
        leadership_member=leadership,
        company_name="Company",
        search_client=mock_search_client,
        min_confidence=0.5,
    )
    
    # Should only consider LinkedIn URL
    assert url == "https://www.linkedin.com/in/johndoe"
