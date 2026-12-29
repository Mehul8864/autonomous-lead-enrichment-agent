"""OpenAI client for structured company intelligence extraction."""

import asyncio
from typing import Any

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel

from lead_enrichment.config import Settings
from lead_enrichment.exceptions import LLMExtractionError
from lead_enrichment.logging_config import get_logger

logger = get_logger(__name__)


class LLMClient:
    """Async OpenAI client for structured extraction."""

    def __init__(self, settings: Settings):
        """
        Initialize LLM client.

        Args:
            settings: Application settings with OpenAI configuration
        """
        self.settings = settings
        self._client: AsyncOpenAI | None = None

    def _ensure_client(self) -> AsyncOpenAI:
        """
        Ensure OpenAI client is initialized.

        Returns:
            AsyncOpenAI client instance

        Raises:
            LLMExtractionError: If API key is missing or invalid
        """
        if self._client is None:
            if not self.settings.openai_api_key:
                raise LLMExtractionError("OpenAI API key is not configured")

            if self.settings.openai_api_key == "your-api-key-here":
                raise LLMExtractionError(
                    "OpenAI API key must be set to a valid key (found placeholder value)"
                )

            try:
                self._client = AsyncOpenAI(
                    api_key=self.settings.openai_api_key,
                    base_url=self.settings.openai_base_url,
                    timeout=self.settings.llm_timeout,
                    max_retries=0,  # We handle retries manually
                )
                logger.debug("Initialized OpenAI client")
            except Exception as e:
                raise LLMExtractionError(f"Failed to initialize OpenAI client: {e}") from e

        return self._client

    async def extract_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        temperature: float | None = None,
    ) -> BaseModel:
        """
        Extract structured information using OpenAI with Pydantic schema.

        Args:
            prompt: Extraction prompt
            response_model: Pydantic model class for structured output
            temperature: Optional temperature override

        Returns:
            Validated Pydantic model instance

        Raises:
            LLMExtractionError: If extraction fails
        """
        client = self._ensure_client()

        temp = temperature if temperature is not None else self.settings.llm_temperature

        try:
            logger.debug(
                f"Calling OpenAI API with model={self.settings.openai_model}, "
                f"temperature={temp}"
            )

            # Use OpenAI's beta parse feature for structured outputs
            completion = await client.beta.chat.completions.parse(
                model=self.settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise business intelligence analyst. Extract only factual information explicitly supported by the provided website content. Never fabricate or guess information.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format=response_model,
                temperature=temp,
            )

            # Extract parsed response
            if not completion.choices:
                raise LLMExtractionError("No completion choices returned from API")

            parsed = completion.choices[0].message.parsed

            if parsed is None:
                # Check for refusal
                if completion.choices[0].message.refusal:
                    raise LLMExtractionError(
                        f"Model refused: {completion.choices[0].message.refusal}"
                    )
                raise LLMExtractionError("Failed to parse structured output from API")

            logger.debug("Successfully parsed structured output from OpenAI")
            return parsed

        except OpenAIError as e:
            # Handle specific OpenAI errors
            error_msg = str(e)
            if "authentication" in error_msg.lower() or "api_key" in error_msg.lower():
                raise LLMExtractionError(f"OpenAI authentication error: {error_msg}") from e
            elif "rate_limit" in error_msg.lower():
                raise LLMExtractionError(f"OpenAI rate limit exceeded: {error_msg}") from e
            elif "timeout" in error_msg.lower():
                raise LLMExtractionError(f"OpenAI request timeout: {error_msg}") from e
            else:
                raise LLMExtractionError(f"OpenAI API error: {error_msg}") from e

        except Exception as e:
            raise LLMExtractionError(f"Unexpected error during extraction: {e}") from e

    async def close(self) -> None:
        """Close the OpenAI client."""
        if self._client:
            await self._client.close()
            self._client = None
            logger.debug("Closed OpenAI client")
