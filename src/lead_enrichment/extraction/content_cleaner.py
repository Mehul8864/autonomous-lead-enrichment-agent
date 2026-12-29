"""Content cleaning and normalization utilities."""

import re


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace in text.

    Args:
        text: Text to normalize

    Returns:
        Normalized text
    """
    # Replace multiple spaces with single space
    text = re.sub(r" +", " ", text)

    # Replace multiple newlines with max 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove whitespace at line ends
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    return text.strip()


def remove_duplicate_lines(text: str) -> str:
    """
    Remove duplicate consecutive lines.

    Args:
        text: Text to deduplicate

    Returns:
        Text with duplicates removed
    """
    lines = text.split("\n")
    deduplicated = []
    prev_line = None

    for line in lines:
        stripped = line.strip()
        if stripped != prev_line or not stripped:
            deduplicated.append(line)
            prev_line = stripped if stripped else None

    return "\n".join(deduplicated)


def remove_boilerplate_patterns(text: str) -> str:
    """
    Remove common boilerplate patterns.

    Args:
        text: Text to clean

    Returns:
        Cleaned text
    """
    # Patterns to remove
    patterns = [
        r"Cookie Policy.*?(?=\n\n|\Z)",
        r"Privacy Policy.*?(?=\n\n|\Z)",
        r"Terms of Service.*?(?=\n\n|\Z)",
        r"Copyright \d{4}.*?(?=\n\n|\Z)",
        r"All rights reserved.*?(?=\n\n|\Z)",
        r"Accept all cookies.*?(?=\n\n|\Z)",
    ]

    for pattern in patterns:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE | re.DOTALL)

    return text


def clean_content(text: str) -> str:
    """
    Apply all cleaning steps to content.

    Args:
        text: Raw extracted text

    Returns:
        Cleaned text
    """
    if not text:
        return ""

    # Apply cleaning steps
    text = normalize_whitespace(text)
    text = remove_duplicate_lines(text)
    text = remove_boilerplate_patterns(text)
    text = normalize_whitespace(text)  # Final cleanup

    return text


def truncate_to_char_limit(text: str, max_chars: int) -> str:
    """
    Truncate text to character limit while preserving complete sentences.

    Args:
        text: Text to truncate
        max_chars: Maximum character count

    Returns:
        Truncated text
    """
    if len(text) <= max_chars:
        return text

    # Truncate at sentence boundary
    truncated = text[:max_chars]
    last_period = truncated.rfind(".")
    last_newline = truncated.rfind("\n\n")

    cutoff = max(last_period, last_newline)
    if cutoff > max_chars * 0.8:  # Only if we don't lose too much
        truncated = truncated[: cutoff + 1]

    return truncated.strip()
