"""Custom exceptions for lead enrichment system."""


class LeadEnrichmentError(Exception):
    """Base exception for all lead enrichment errors."""

    pass


class ConfigurationError(LeadEnrichmentError):
    """Raised when configuration is missing or invalid."""

    pass


class CrawlingError(LeadEnrichmentError):
    """Base exception for crawling-related errors."""

    pass


class PageRetrievalError(CrawlingError):
    """Raised when a page cannot be retrieved."""

    pass


class ContentExtractionError(LeadEnrichmentError):
    """Raised when content cannot be extracted from a page."""

    pass


class LLMExtractionError(LeadEnrichmentError):
    """Raised when LLM extraction fails."""

    pass


class StructuredOutputError(LLMExtractionError):
    """Raised when LLM output cannot be parsed into structured format."""

    pass
