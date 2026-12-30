"""Tests for LLM client."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel

from lead_enrichment.config import Settings
from lead_enrichment.exceptions import LLMExtractionError
from lead_enrichment.llm.client import LLMClient, normalize_extraction_response


class SimpleModel(BaseModel):
    """Simple test model."""

    text: str


def test_normalize_extraction_response():
    """Test response normalization for common type mismatches."""
    # Test target_audience list to string conversion
    data = {
        "domain": "test.com",
        "customer_profile": {"target_audience": ["Developers", "Engineers"]},
    }
    normalized = normalize_extraction_response(data, "test.com")
    assert normalized["customer_profile"]["target_audience"] == "Developers; Engineers"

    # Test leadership confidence string to float
    data = {
        "domain": "test.com",
        "leadership": [
            {
                "full_name": "John Doe",
                "job_title": "CEO",
                "confidence": "0.95",
            }
        ],
    }
    normalized = normalize_extraction_response(data, "test.com")
    assert normalized["leadership"][0]["confidence"] == 0.95

    # Test missing domain filled in
    data = {"confidence_score": "0.8"}
    normalized = normalize_extraction_response(data, "example.com")
    assert normalized["domain"] == "example.com"
    assert normalized["confidence_score"] == 0.8


def test_normalize_extraction_response_filters_incomplete_data():
    """Test that normalization filters out incomplete entries."""
    # Leadership without required fields should be filtered
    data = {
        "domain": "test.com",
        "leadership": [
            {"full_name": "John Doe"},  # Missing job_title
            {"job_title": "CTO"},  # Missing full_name
            {
                "full_name": "Jane Smith",
                "job_title": "CEO",
                "confidence": 0.9,
            },  # Valid
        ],
    }
    normalized = normalize_extraction_response(data, "test.com")
    assert len(normalized["leadership"]) == 1
    assert normalized["leadership"][0]["full_name"] == "Jane Smith"

    # Evidence without required fields should be filtered
    data = {
        "domain": "test.com",
        "evidence": [
            {
                "field_name": "industry",
                "source_url": "http://test.com",
            },  # Missing extracted_value and supporting_excerpt
            {
                "field_name": "industry",
                "extracted_value": "Software",
                "source_url": "http://test.com",
                "supporting_excerpt": "We are a software company",
            },  # Valid
        ],
    }
    normalized = normalize_extraction_response(data, "test.com")
    assert len(normalized["evidence"]) == 1
    assert normalized["evidence"][0]["field_name"] == "industry"


@pytest.fixture
def test_settings_openai(monkeypatch, tmp_path):
    """Create test settings with valid OpenAI API key."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key-12345")
    monkeypatch.chdir(tmp_path)
    return Settings()


@pytest.fixture
def test_settings_groq(monkeypatch, tmp_path):
    """Create test settings with valid Groq API key."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key-12345")
    monkeypatch.chdir(tmp_path)
    return Settings()


def test_llm_client_creation_openai(test_settings_openai):
    """Test creating LLM client with OpenAI."""
    client = LLMClient(test_settings_openai)
    assert client.settings == test_settings_openai
    assert client.settings.llm_provider == "openai"
    assert client._client is None


def test_llm_client_creation_groq(test_settings_groq):
    """Test creating LLM client with Groq."""
    client = LLMClient(test_settings_groq)
    assert client.settings == test_settings_groq
    assert client.settings.llm_provider == "groq"
    assert client._client is None


def test_llm_client_empty_openai_api_key(monkeypatch, tmp_path):
    """Test that empty OpenAI API key is caught by validate_required_config."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.chdir(tmp_path)
    settings = Settings()

    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        settings.validate_required_config()


def test_llm_client_empty_groq_api_key(monkeypatch, tmp_path):
    """Test that empty Groq API key is caught by validate_required_config."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.chdir(tmp_path)
    settings = Settings()

    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        settings.validate_required_config()


def test_llm_client_placeholder_openai_api_key(monkeypatch, tmp_path):
    """Test that placeholder OpenAI API key raises error on use."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "your-api-key-here")
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    client = LLMClient(settings)

    with pytest.raises(LLMExtractionError, match="placeholder"):
        client._ensure_client()


def test_llm_client_placeholder_groq_api_key(monkeypatch, tmp_path):
    """Test that placeholder Groq API key raises error on use."""
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "your-groq-api-key-here")
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    client = LLMClient(settings)

    with pytest.raises(LLMExtractionError, match="placeholder"):
        client._ensure_client()


def test_llm_provider_validation(monkeypatch, tmp_path):
    """Test that invalid LLM provider is rejected."""
    monkeypatch.setenv("LLM_PROVIDER", "invalid-provider")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match="llm_provider"):
        Settings()


def test_groq_base_url(test_settings_groq):
    """Test that Groq client uses correct base URL."""
    client = LLMClient(test_settings_groq)

    with patch("lead_enrichment.llm.client.AsyncOpenAI") as mock_openai:
        client._ensure_client()

        # Verify AsyncOpenAI was called with Groq endpoint
        mock_openai.assert_called_once()
        call_kwargs = mock_openai.call_args[1]
        assert call_kwargs["base_url"] == "https://api.groq.com/openai/v1"
        assert call_kwargs["api_key"] == "test-groq-key-12345"


@pytest.mark.asyncio
async def test_groq_extraction_with_json_mode(test_settings_groq):
    """Test Groq extraction uses JSON mode instead of parse API."""
    client = LLMClient(test_settings_groq)

    # Mock the completion response
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = '{"text": "test response"}'

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    client._client = mock_client

    result = await client.extract_structured(
        prompt="Test prompt", response_model=SimpleModel, temperature=0.1
    )

    assert result.text == "test response"

    # Verify JSON mode was used
    mock_client.chat.completions.create.assert_called_once()
    call_kwargs = mock_client.chat.completions.create.call_args[1]
    assert call_kwargs["response_format"] == {"type": "json_object"}
    assert call_kwargs["model"] == "openai/gpt-oss-120b"


@pytest.mark.asyncio
async def test_groq_extraction_invalid_json(test_settings_groq):
    """Test Groq extraction handles invalid JSON."""
    client = LLMClient(test_settings_groq)

    # Mock invalid JSON response
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "not valid json"

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    client._client = mock_client

    with pytest.raises(LLMExtractionError, match="Invalid JSON"):
        await client.extract_structured(
            prompt="Test prompt", response_model=SimpleModel, temperature=0.1
        )


@pytest.mark.asyncio
async def test_groq_extraction_validation_error(test_settings_groq):
    """Test Groq extraction handles validation errors."""
    client = LLMClient(test_settings_groq)

    # Mock JSON that doesn't match schema
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = '{"wrong_field": "value"}'

    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    client._client = mock_client

    with pytest.raises(LLMExtractionError, match="Response validation failed"):
        await client.extract_structured(
            prompt="Test prompt", response_model=SimpleModel, temperature=0.1
        )


@pytest.mark.asyncio
async def test_groq_rate_limit_error(test_settings_groq):
    """Test that rate limit errors (429) are handled properly."""
    from openai import RateLimitError

    client = LLMClient(test_settings_groq)

    mock_client = AsyncMock()
    mock_error = RateLimitError(
        "Rate limit exceeded", response=MagicMock(status_code=429), body=None
    )
    mock_error.status_code = 429
    mock_client.chat.completions.create = AsyncMock(side_effect=mock_error)

    client._client = mock_client

    with pytest.raises(LLMExtractionError, match="rate limit exceeded"):
        await client.extract_structured(
            prompt="Test prompt", response_model=SimpleModel, temperature=0.1
        )


@pytest.mark.asyncio
async def test_groq_request_too_large_error(test_settings_groq):
    """Test that 413 request too large errors are handled properly."""
    from openai import APIStatusError

    client = LLMClient(test_settings_groq)

    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.status_code = 413
    mock_error = APIStatusError(
        "Request too large", response=mock_response, body={"error": "Request too large"}
    )
    mock_error.status_code = 413
    mock_client.chat.completions.create = AsyncMock(side_effect=mock_error)

    client._client = mock_client

    with pytest.raises(LLMExtractionError, match="request too large"):
        await client.extract_structured(
            prompt="Test prompt", response_model=SimpleModel, temperature=0.1
        )


@pytest.mark.asyncio
async def test_retry_after_parsing():
    """Test that retry-after is parsed from rate limit errors."""
    from lead_enrichment.llm.retry import retry_with_backoff

    call_count = 0
    retry_delays = []

    async def mock_func_with_retry_after():
        nonlocal call_count
        call_count += 1
        if call_count < 2:
            # First call fails with retry-after
            raise LLMExtractionError("GROQ rate limit exceeded (retry after 5s)")
        return "success"

    # Capture sleep calls to verify retry-after is used
    async def mock_sleep(delay):
        retry_delays.append(delay)
        # Don't actually sleep in tests
        return

    with patch("asyncio.sleep", mock_sleep):
        result = await retry_with_backoff(
            mock_func_with_retry_after, max_retries=3, initial_delay=1.0, backoff_factor=2.0
        )

    assert result == "success"
    assert call_count == 2
    assert len(retry_delays) == 1
    assert retry_delays[0] == 5.0  # Should use retry-after value, not exponential backoff


@pytest.mark.asyncio
async def test_retry_after_fallback_to_exponential():
    """Test that exponential backoff is used when retry-after not available."""
    from lead_enrichment.llm.retry import retry_with_backoff

    call_count = 0
    retry_delays = []

    async def mock_func_without_retry_after():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            # Fails without retry-after information
            raise LLMExtractionError("Rate limit exceeded")
        return "success"

    async def mock_sleep(delay):
        retry_delays.append(delay)
        return

    with patch("asyncio.sleep", mock_sleep):
        result = await retry_with_backoff(
            mock_func_without_retry_after, max_retries=3, initial_delay=1.0, backoff_factor=2.0
        )

    assert result == "success"
    assert call_count == 3
    assert len(retry_delays) == 2
    # Should use exponential backoff: 1.0, 2.0
    assert retry_delays[0] == 1.0
    assert retry_delays[1] == 2.0


@pytest.mark.asyncio
async def test_http_413_not_retried():
    """Test that HTTP 413 errors are not retried."""
    from lead_enrichment.llm.retry import retry_with_backoff

    call_count = 0

    async def mock_func_413():
        nonlocal call_count
        call_count += 1
        raise LLMExtractionError("GROQ request too large: request exceeds token limit")

    with pytest.raises(LLMExtractionError, match="request too large"):
        await retry_with_backoff(mock_func_413, max_retries=3)

    # Should fail immediately without retrying
    assert call_count == 1


# Note: Actual API calls are tested with mocking or in live integration tests
# to avoid requiring real API credentials in unit tests


def test_retry_logic_basic():
    """Test retry logic module imports."""
    from lead_enrichment.llm.retry import retry_with_backoff

    assert retry_with_backoff is not None


def test_prompts_build():
    """Test prompt building."""
    from lead_enrichment.llm.prompts import build_extraction_prompt

    prompt = build_extraction_prompt(
        domain="example.com",
        content="Test content",
        source_urls=["https://example.com"],
    )

    assert "example.com" in prompt
    assert "Test content" in prompt
    assert "https://example.com" in prompt
