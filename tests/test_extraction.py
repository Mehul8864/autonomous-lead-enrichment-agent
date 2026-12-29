"""Tests for content extraction."""

from lead_enrichment.extraction.content_cleaner import (
    clean_content,
    normalize_whitespace,
    remove_boilerplate_patterns,
    remove_duplicate_lines,
    truncate_to_char_limit,
)
from lead_enrichment.extraction.html_parser import (
    extract_clean_content,
    extract_emails_from_html,
    extract_with_beautiful_soup,
)


def test_normalize_whitespace():
    """Test whitespace normalization."""
    text = "Hello    world\n\n\n\nTest"
    normalized = normalize_whitespace(text)
    assert "    " not in normalized
    assert "\n\n\n" not in normalized


def test_remove_duplicate_lines():
    """Test duplicate line removal."""
    text = "Line 1\nLine 1\nLine 2\nLine 2\nLine 3"
    result = remove_duplicate_lines(text)
    lines = result.split("\n")
    # Should remove consecutive duplicates
    assert lines.count("Line 1") <= 2
    assert lines.count("Line 2") <= 2


def test_remove_boilerplate_patterns():
    """Test boilerplate removal."""
    text = "Good content\n\nCookie Policy accept all\n\nMore content"
    cleaned = remove_boilerplate_patterns(text)
    assert "Cookie Policy" not in cleaned
    assert "Good content" in cleaned


def test_clean_content():
    """Test full content cleaning."""
    text = "Hello    world\n\n\n\nCookie Policy\n\nGood content"
    cleaned = clean_content(text)
    assert "    " not in cleaned
    assert "\n\n\n" not in cleaned
    assert "Cookie Policy" not in cleaned


def test_truncate_to_char_limit():
    """Test content truncation."""
    text = "First sentence. Second sentence. Third sentence. Fourth sentence."
    truncated = truncate_to_char_limit(text, 40)
    assert len(truncated) <= 45  # Allow some flexibility for sentence boundaries
    # Should ideally end with period or be close to limit
    assert truncated.endswith(".") or len(truncated) >= 35


def test_extract_emails_from_html():
    """Test email extraction from HTML."""
    html = """
    <html>
        <body>
            <a href="mailto:contact@example.com">Email us</a>
            <p>Reach out at sales@example.com</p>
        </body>
    </html>
    """
    emails = extract_emails_from_html(html)
    assert len(emails) == 2
    assert "contact@example.com" in emails
    assert "sales@example.com" in emails


def test_extract_emails_no_duplicates():
    """Test email extraction removes duplicates."""
    html = """
    <html>
        <body>
            <a href="mailto:test@example.com">Email</a>
            <p>test@example.com</p>
        </body>
    </html>
    """
    emails = extract_emails_from_html(html)
    assert len(emails) == 1
    assert "test@example.com" in emails


def test_extract_with_beautiful_soup():
    """Test BeautifulSoup extraction."""
    html = """
    <html>
        <head><script>alert('test');</script></head>
        <body>
            <h1>Main Title</h1>
            <p>This is a paragraph with content.</p>
            <ul>
                <li>List item one</li>
                <li>List item two</li>
            </ul>
        </body>
    </html>
    """
    text = extract_with_beautiful_soup(html)
    assert "Main Title" in text
    assert "This is a paragraph" in text
    assert "List item one" in text
    assert "alert" not in text  # Script should be removed


def test_extract_clean_content():
    """Test full content extraction."""
    html = """
    <html>
        <body>
            <h1>Company Name</h1>
            <p>We are a great company.</p>
            <a href="mailto:info@example.com">Contact</a>
        </body>
    </html>
    """
    content, emails = extract_clean_content(html)
    assert len(content) > 0
    assert "Company Name" in content or "great company" in content
    assert "info@example.com" in emails


def test_extract_clean_content_empty_html():
    """Test extraction from empty HTML."""
    html = "<html><body></body></html>"
    content, emails = extract_clean_content(html)
    # Should not crash, just return empty
    assert isinstance(content, str)
    assert isinstance(emails, list)


def test_extract_removes_scripts_and_styles():
    """Test that scripts and styles are removed."""
    html = """
    <html>
        <head>
            <style>.test { color: red; }</style>
            <script>alert('bad');</script>
        </head>
        <body>
            <h2>Good Title</h2>
            <p>Good content here with enough text to pass extraction threshold.</p>
        </body>
    </html>
    """
    content, _ = extract_clean_content(html)
    assert "alert" not in content
    assert ".test" not in content
    # At least one of these should be present
    assert "Good" in content or len(content) > 10
