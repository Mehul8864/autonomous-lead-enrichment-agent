"""Retry logic for LLM API calls."""

import asyncio
from typing import Any, Callable, TypeVar

from lead_enrichment.exceptions import LLMExtractionError
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


async def retry_with_backoff(
    func: Callable[..., Any],
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    *args: Any,
    **kwargs: Any,
) -> Any:
    """
    Retry an async function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay in seconds
        backoff_factor: Multiplier for delay after each retry
        *args: Positional arguments for func
        **kwargs: Keyword arguments for func

    Returns:
        Result from successful function call

    Raises:
        LLMExtractionError: If all retries are exhausted
    """
    delay = initial_delay

    for attempt in range(max_retries + 1):
        try:
            result = await func(*args, **kwargs)
            if attempt > 0:
                logger.info(f"Retry succeeded on attempt {attempt + 1}")
            return result

        except LLMExtractionError as e:
            error_msg = str(e).lower()

            # Don't retry authentication or validation errors
            if any(
                keyword in error_msg
                for keyword in ["authentication", "api_key", "invalid", "validation"]
            ):
                logger.error(f"Non-retryable error: {e}")
                raise

            # Don't retry if max retries reached
            if attempt >= max_retries:
                logger.error(f"Max retries ({max_retries}) exhausted: {e}")
                raise

            # Retry for transient errors
            if any(
                keyword in error_msg
                for keyword in ["rate_limit", "timeout", "connection", "server"]
            ):
                logger.warning(
                    f"Transient error on attempt {attempt + 1}/{max_retries + 1}: {e}. "
                    f"Retrying in {delay:.1f}s..."
                )
                await asyncio.sleep(delay)
                delay *= backoff_factor
                continue

            # Unknown error - don't retry
            logger.error(f"Unknown error (not retrying): {e}")
            raise

        except Exception as e:
            # Unexpected error - wrap and don't retry
            logger.error(f"Unexpected error: {e}")
            raise LLMExtractionError(f"Unexpected error: {e}") from e

    # Should never reach here
    raise LLMExtractionError("Retry logic error")
