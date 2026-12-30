"""Tests for tokenizer module."""

import pytest

from lead_enrichment.extraction.tokenizer import (
    count_tokens,
    estimate_tokens_fallback,
    truncate_to_token_limit,
)


def test_count_tokens_basic():
    """Test basic token counting."""
    text = "Hello, world! This is a test."
    tokens = count_tokens(text)
    
    # Should return a positive integer
    assert isinstance(tokens, int)
    assert tokens > 0
    # Rough validation: should be more than words, less than characters
    assert tokens < len(text)


def test_count_tokens_empty():
    """Test token counting with empty string."""
    assert count_tokens("") == 0


def test_fallback_estimation():
    """Test fallback token estimation."""
    text = "This is a test of the fallback estimation."
    tokens = estimate_tokens_fallback(text)
    
    assert isinstance(tokens, int)
    assert tokens > 0
    # Fallback uses ~4 chars per token
    assert tokens == len(text) // 4


def test_truncate_to_token_limit():
    """Test text truncation to token limit."""
    text = "word " * 1000  # Create long text
    max_tokens = 50
    
    truncated = truncate_to_token_limit(text, max_tokens)
    
    # Truncated should be shorter
    assert len(truncated) < len(text)
    
    # Truncated should fit within limit (with some tolerance)
    truncated_tokens = count_tokens(truncated)
    assert truncated_tokens <= max_tokens + 5  # Allow small overhead


def test_truncate_already_short_text():
    """Test that short text isn't modified."""
    text = "Short text"
    max_tokens = 1000
    
    truncated = truncate_to_token_limit(text, max_tokens)
    assert truncated == text


def test_count_tokens_with_model():
    """Test token counting with specific model."""
    text = "Test text for tokenization"
    
    tokens_mini = count_tokens(text, model="gpt-4o-mini")
    tokens_turbo = count_tokens(text, model="gpt-4-turbo")
    
    # Both should return reasonable values
    assert tokens_mini > 0
    assert tokens_turbo > 0
    # Counts should be similar (same text)
    assert abs(tokens_mini - tokens_turbo) <= 2
