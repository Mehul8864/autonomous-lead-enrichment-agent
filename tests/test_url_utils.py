"""Tests for URL utilities."""

import pytest

from lead_enrichment.crawler.url_utils import (
    calculate_url_priority,
    get_base_domain,
    get_domain,
    is_internal_link,
    is_same_domain,
    normalize_url,
    resolve_url,
    should_exclude_url,
)


def test_normalize_url():
    """Test URL normalization."""
    assert normalize_url("https://Example.COM/path") == "https://example.com/path"
    assert normalize_url("https://example.com/path/") == "https://example.com/path"
    assert normalize_url("https://example.com#fragment") == "https://example.com/"
    assert normalize_url("https://example.com") == "https://example.com/"


def test_get_domain():
    """Test domain extraction."""
    assert get_domain("https://www.example.com/path") == "www.example.com"
    assert get_domain("https://Example.COM") == "example.com"
    assert get_domain("https://sub.example.com") == "sub.example.com"


def test_get_base_domain():
    """Test base domain extraction."""
    assert get_base_domain("https://www.example.com") == "example.com"
    assert get_base_domain("https://sub.example.com") == "example.com"
    assert get_base_domain("https://example.com") == "example.com"


def test_is_same_domain():
    """Test domain comparison."""
    assert is_same_domain("https://www.example.com", "https://example.com")
    assert is_same_domain("https://sub.example.com", "https://www.example.com")
    assert not is_same_domain("https://example.com", "https://other.com")


def test_is_internal_link():
    """Test internal link detection."""
    base = "https://example.com"

    assert is_internal_link(base, "/about")
    assert is_internal_link(base, "https://example.com/team")
    assert is_internal_link(base, "https://www.example.com/contact")
    assert not is_internal_link(base, "https://other.com/page")
    assert not is_internal_link(base, "#anchor")
    assert not is_internal_link(base, "javascript:void(0)")


def test_resolve_url():
    """Test URL resolution."""
    base = "https://example.com/path/"

    assert resolve_url(base, "/about") == "https://example.com/about"
    assert resolve_url(base, "team") == "https://example.com/path/team"
    assert resolve_url(base, "https://other.com") == "https://other.com"
    assert resolve_url(base, "#anchor") is None
    assert resolve_url(base, "javascript:void(0)") is None


def test_should_exclude_url():
    """Test URL exclusion logic."""
    assert should_exclude_url("https://example.com/style.css")
    assert should_exclude_url("https://example.com/image.jpg")
    assert should_exclude_url("https://example.com/login")
    assert should_exclude_url("https://example.com/api/users")
    assert not should_exclude_url("https://example.com/about")
    assert not should_exclude_url("https://example.com/team")


def test_calculate_url_priority():
    """Test URL priority calculation."""
    # High priority URLs
    assert calculate_url_priority("https://example.com/about") > 40
    assert calculate_url_priority("https://example.com/team") > 40
    assert calculate_url_priority("https://example.com/contact-us") > 40

    # Medium priority URLs
    assert 20 < calculate_url_priority("https://example.com/product") < 50
    assert 20 < calculate_url_priority("https://example.com/pricing") < 50

    # Low priority URLs
    assert calculate_url_priority("https://example.com/blog/post/123") < 20

    # Anchor text bonus
    assert (
        calculate_url_priority("https://example.com/page", "About Us")
        > calculate_url_priority("https://example.com/page", "Click Here")
    )


def test_calculate_url_priority_depth_penalty():
    """Test that deeper URLs get lower priority."""
    shallow = calculate_url_priority("https://example.com/about")
    deep = calculate_url_priority("https://example.com/a/b/c/d/page")

    assert shallow > deep


def test_calculate_url_priority_query_penalty():
    """Test that URLs with query params get lower priority."""
    clean = calculate_url_priority("https://example.com/about")
    with_query = calculate_url_priority("https://example.com/about?ref=123")

    assert clean > with_query
