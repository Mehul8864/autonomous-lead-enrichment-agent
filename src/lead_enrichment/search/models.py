"""Data models for search integration."""

from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class SearchResult(BaseModel):
    """Individual search result."""

    title: str = Field(
        ...,
        description="Title of the search result",
    )
    url: HttpUrl = Field(
        ...,
        description="URL of the search result",
    )
    snippet: str | None = Field(
        default=None,
        description="Text excerpt/snippet from the result",
    )
    score: float | None = Field(
        default=None,
        description="Relevance score if provided by search engine",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "John Doe - CEO at Acme Corp",
                    "url": "https://www.linkedin.com/in/johndoe",
                    "snippet": "Chief Executive Officer at Acme Corporation. Leading innovation in...",
                    "score": 0.95,
                }
            ]
        }
    }


class SearchResponse(BaseModel):
    """Response from search API."""

    query: str = Field(
        ...,
        description="Original search query",
    )
    results: list[SearchResult] = Field(
        default_factory=list,
        description="List of search results",
    )
    total_results: int = Field(
        default=0,
        description="Total number of results available",
    )
    search_time: float | None = Field(
        default=None,
        description="Time taken for search in seconds",
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the search was performed",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "query": "John Doe CEO Acme linkedin",
                    "results": [],
                    "total_results": 10,
                    "search_time": 0.42,
                }
            ]
        }
    }
