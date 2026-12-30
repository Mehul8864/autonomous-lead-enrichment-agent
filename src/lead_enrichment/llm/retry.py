"""Retry logic for LLM API calls."""

import asyncio
from collections.abc import Callable
from typing import Any, TypeVar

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

            # Don't retry authentication, validation, or request too large errors
            if any(
                keyword in error_msg
                for keyword in [
                    "authentication",
                    "api_key",
                    "invalid",
                    "validation",
                    "request too large",
                    "too large",
                ]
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
                for keyword in ["rate_limit", "rate limit", "timeout", "connection", "server"]
            ):
                # Extract retry-after from rate limit errors
                retry_after = None
                if "rate_limit" in error_msg or "rate limit" in error_msg:
                    # Try to parse "retry after Xs" or "retry after X seconds"
                    import re

                    match = re.search(r"retry after (\d+)", error_msg)
                    if match:
                        retry_after = float(match.group(1))
                        logger.info(f"Extracted retry-after: {retry_after}s from error message")

                # Use retry-after if available, otherwise use exponential backoff
                actual_delay = retry_after if retry_after is not None else delay

                logger.warning(
                    f"Transient error on attempt {attempt + 1}/{max_retries + 1}: {e}. "
                    f"Retrying in {actual_delay:.1f}s..."
                )
                await asyncio.sleep(actual_delay)

                # Only increase delay for exponential backoff (not when using retry-after)
                if retry_after is None:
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
