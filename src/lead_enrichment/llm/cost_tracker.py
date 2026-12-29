"""API cost tracking for LLM extraction."""

from dataclasses import dataclass

from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class UsageMetrics:
    """LLM usage metrics."""

    model_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    api_calls: int
    retry_count: int
    extraction_duration: float
    estimated_cost: float | None = None


# Model pricing (per 1M tokens)
MODEL_PRICING = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
}


def estimate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float | None:
    """
    Estimate API cost based on model and token usage.

    Args:
        model_name: Name of the model used
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens

    Returns:
        Estimated cost in USD, or None if pricing unknown
    """
    # Normalize model name
    for key in MODEL_PRICING:
        if key in model_name.lower():
            pricing = MODEL_PRICING[key]
            input_cost = (input_tokens / 1_000_000) * pricing["input"]
            output_cost = (output_tokens / 1_000_000) * pricing["output"]
            total = input_cost + output_cost
            logger.debug(f"Estimated cost for {model_name}: ${total:.6f}")
            return round(total, 6)

    logger.warning(f"No pricing data for model: {model_name}")
    return None
