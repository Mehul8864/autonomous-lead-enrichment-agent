"""Accurate token counting using tiktoken for OpenAI models."""

from functools import lru_cache

from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)

# Try to import tiktoken
try:
    import tiktoken

    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False
    logger.warning(
        "tiktoken not available, using fallback token estimation. "
        "Install with: pip install tiktoken"
    )


@lru_cache(maxsize=4)
def get_tokenizer(model: str):
    """
    Get cached tokenizer for a model.

    Args:
        model: OpenAI model name

    Returns:
        Tokenizer encoding or None if tiktoken unavailable
    """
    if not TIKTOKEN_AVAILABLE:
        return None

    try:
        # Try to get encoding for specific model
        encoding = tiktoken.encoding_for_model(model)
        logger.debug(f"Loaded tiktoken encoding for model: {model}")
        return encoding
    except KeyError:
        # Fallback to cl100k_base for newer models
        logger.debug(f"Model {model} not recognized, using cl100k_base encoding")
        return tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """
    Count tokens in text using tiktoken if available, otherwise use estimate.

    Args:
        text: Text to count tokens for
        model: OpenAI model name for tokenizer selection

    Returns:
        Token count
    """
    if not text:
        return 0

    # Try accurate counting with tiktoken
    if TIKTOKEN_AVAILABLE:
        try:
            encoding = get_tokenizer(model)
            if encoding:
                return len(encoding.encode(text))
        except Exception as e:
            logger.warning(f"tiktoken encoding failed: {e}, using fallback")

    # Fallback to heuristic (conservative estimate ~4 chars per token)
    return len(text) // 4


def estimate_tokens_fallback(text: str) -> int:
    """
    Fallback token estimation using character count heuristic.

    Args:
        text: Text to estimate tokens for

    Returns:
        Estimated token count
    """
    return len(text) // 4


def truncate_to_token_limit(
    text: str,
    max_tokens: int,
    model: str = "gpt-4o-mini",
) -> str:
    """
    Truncate text to fit within token limit.

    Args:
        text: Text to truncate
        max_tokens: Maximum token count
        model: OpenAI model name

    Returns:
        Truncated text
    """
    if not text:
        return text

    current_tokens = count_tokens(text, model)

    if current_tokens <= max_tokens:
        return text

    # Binary search to find right truncation point
    if TIKTOKEN_AVAILABLE:
        encoding = get_tokenizer(model)
        if encoding:
            try:
                tokens = encoding.encode(text)
                truncated_tokens = tokens[:max_tokens]
                return encoding.decode(truncated_tokens)
            except Exception:
                pass

    # Fallback: estimate character position
    ratio = max_tokens / current_tokens
    char_limit = int(len(text) * ratio * 0.95)  # 95% to be safe
    return text[:char_limit]
