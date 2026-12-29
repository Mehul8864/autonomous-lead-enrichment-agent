"""Tests for page discovery."""

from lead_enrichment.crawler.page_discovery import PageDiscovery


def test_page_discovery_initialization():
    """Test page discovery initialization."""
    discovery = PageDiscovery("https://example.com", max_pages=10)

    assert discovery.homepage_url == "https://example.com"
    assert discovery.max_pages == 10
    assert len(discovery.discovered_urls) == 0
    assert len(discovery.visited_urls) == 0


def test_discover_links_from_html():
    """Test discovering links from HTML."""
    html = """
    <html>
        <body>
            <a href="/about">About Us</a>
            <a href="/team">Our Team</a>
            <a href="https://external.com">External</a>
            <a href="#anchor">Anchor</a>
            <a href="/style.css">CSS</a>
        </body>
    </html>
    """

    discovery = PageDiscovery("https://example.com", max_pages=10)
    links = discovery.discover_links_from_html(html, "https://example.com")

    # Should discover /about and /team, but not external, anchor, or CSS
    assert len(links) >= 2
    assert any("/about" in link for link in links)
    assert any("/team" in link for link in links)
    assert not any("external.com" in link for link in links)


def test_url_priority_ordering():
    """Test that URLs are prioritized correctly."""
    html = """
    <html>
        <body>
            <a href="/blog/post">Blog Post</a>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </body>
    </html>
    """

    discovery = PageDiscovery("https://example.com", max_pages=10)
    discovery.discover_links_from_html(html, "https://example.com")

    next_urls = discovery.get_next_urls_to_crawl()

    # /about and /contact should be prioritized over /blog
    assert any("/about" in url or "/contact" in url for url in next_urls[:2])


def test_mark_visited():
    """Test marking URLs as visited."""
    discovery = PageDiscovery("https://example.com", max_pages=10)
    discovery.discovered_urls.add("https://example.com/about")

    discovery.mark_visited("https://example.com/about")

    assert "https://example.com/about" in discovery.visited_urls
    assert "https://example.com/about" not in discovery.discovered_urls


def test_should_continue_crawling():
    """Test crawling continuation logic."""
    discovery = PageDiscovery("https://example.com", max_pages=3)

    # Should continue when under limit and has URLs
    discovery.discovered_urls.add("https://example.com/page1")
    assert discovery.should_continue_crawling() is True

    # Should not continue when at limit
    discovery.visited_urls.add("https://example.com/page1")
    discovery.visited_urls.add("https://example.com/page2")
    discovery.visited_urls.add("https://example.com/page3")
    discovery.discovered_urls.clear()
    assert discovery.should_continue_crawling() is False


def test_get_statistics():
    """Test getting discovery statistics."""
    discovery = PageDiscovery("https://example.com", max_pages=10)

    discovery.discovered_urls.add("https://example.com/page1")
    discovery.discovered_urls.add("https://example.com/page2")
    discovery.visited_urls.add("https://example.com/page3")

    stats = discovery.get_statistics()

    assert stats["discovered"] == 3
    assert stats["visited"] == 1
    assert stats["pending"] == 2


def test_duplicate_url_handling():
    """Test that duplicate URLs are not added."""
    html = """
    <html>
        <body>
            <a href="/about">About</a>
            <a href="/about">About Again</a>
            <a href="/about/">About Slash</a>
        </body>
    </html>
    """

    discovery = PageDiscovery("https://example.com", max_pages=10)
    links = discovery.discover_links_from_html(html, "https://example.com")

    # Should only discover unique normalized URLs
    assert len(discovery.discovered_urls) == 1
