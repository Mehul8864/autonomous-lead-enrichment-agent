"""Pydantic models for structured company intelligence data."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator


class ProcessingStatus(str, Enum):
    """Processing status for company intelligence extraction."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class LeadershipMember(BaseModel):
    """Leadership team member information."""

    full_name: str = Field(
        ...,
        description="Full name of the leadership member",
        min_length=2,
    )
    role: str = Field(
        ...,
        description="Job title or role within the company",
        min_length=2,
    )
    linkedin_url: Optional[HttpUrl] = Field(
        default=None,
        description="LinkedIn profile URL if available",
    )
    source_url: Optional[HttpUrl] = Field(
        default=None,
        description="Source page where this information was found",
    )

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin_url(cls, v: Optional[HttpUrl]) -> Optional[HttpUrl]:
        """Validate that LinkedIn URLs point to linkedin.com domain."""
        if v is not None:
            url_str = str(v)
            if "linkedin.com" not in url_str.lower():
                raise ValueError("LinkedIn URL must be from linkedin.com domain")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "full_name": "Jane Smith",
                    "role": "Chief Technology Officer",
                    "linkedin_url": "https://www.linkedin.com/in/janesmith",
                    "source_url": "https://example.com/about/team",
                }
            ]
        }
    }


class Evidence(BaseModel):
    """Evidence supporting extracted information."""

    field_name: str = Field(
        ...,
        description="Name of the field this evidence supports",
    )
    source_url: HttpUrl = Field(
        ...,
        description="URL where the evidence was found",
    )
    excerpt: str = Field(
        ...,
        description="Relevant text excerpt supporting the extracted information",
        max_length=500,
    )


class CompanyIntelligence(BaseModel):
    """Structured company intelligence data."""

    # Company Identification
    company_name: Optional[str] = Field(
        default=None,
        description="Official company name",
    )
    domain: str = Field(
        ...,
        description="Company website domain",
    )

    # Company Information
    company_overview: Optional[str] = Field(
        default=None,
        description="Two-sentence company overview",
        max_length=500,
    )
    target_audience: Optional[str] = Field(
        default=None,
        description="Ideal Customer Profile (ICP) or target audience description",
        max_length=1000,
    )

    # Contact Information
    contact_emails: List[EmailStr] = Field(
        default_factory=list,
        description="Public business contact email addresses",
    )

    # Leadership Team
    leadership: List[LeadershipMember] = Field(
        default_factory=list,
        description="Leadership team members with roles and LinkedIn profiles",
    )

    # Confidence and Quality
    confidence_score: float = Field(
        default=0.0,
        description="Overall confidence in extracted data (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
    confidence_rationale: Optional[str] = Field(
        default=None,
        description="Explanation for the confidence score",
    )

    # Metadata
    source_urls: List[HttpUrl] = Field(
        default_factory=list,
        description="URLs of pages used for extraction",
    )
    extraction_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the data was extracted",
    )
    processing_status: ProcessingStatus = Field(
        default=ProcessingStatus.PENDING,
        description="Current processing status",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Warnings or issues encountered during extraction",
    )
    evidence: List[Evidence] = Field(
        default_factory=list,
        description="Supporting evidence for extracted information",
    )

    @field_validator("company_overview")
    @classmethod
    def validate_overview_sentences(cls, v: Optional[str]) -> Optional[str]:
        """Validate that company overview is concise."""
        if v is not None and v.strip():
            # Count sentences (simple heuristic)
            sentence_endings = v.count(".") + v.count("!") + v.count("?")
            if sentence_endings > 3:
                raise ValueError("Company overview should be approximately two sentences")
        return v

    @field_validator("contact_emails")
    @classmethod
    def validate_unique_emails(cls, v: List[EmailStr]) -> List[EmailStr]:
        """Ensure email list contains unique addresses."""
        return list(dict.fromkeys(v))  # Preserves order while removing duplicates

    @field_validator("confidence_score")
    @classmethod
    def round_confidence(cls, v: float) -> float:
        """Round confidence score to 2 decimal places."""
        return round(v, 2)

    def add_warning(self, warning: str) -> None:
        """Add a warning message to the intelligence record."""
        if warning not in self.warnings:
            self.warnings.append(warning)

    def is_complete(self) -> bool:
        """Check if the intelligence extraction is reasonably complete."""
        return bool(
            self.company_name
            and self.company_overview
            and (self.contact_emails or self.leadership)
            and self.confidence_score >= 0.5
        )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "company_name": "Acme Corporation",
                    "domain": "acme.com",
                    "company_overview": "Acme Corporation provides innovative B2B SaaS solutions. We help enterprises automate their workflows.",
                    "target_audience": "Enterprise companies with 500+ employees looking to improve operational efficiency",
                    "contact_emails": ["contact@acme.com", "sales@acme.com"],
                    "leadership": [
                        {
                            "full_name": "John Doe",
                            "role": "CEO",
                            "linkedin_url": "https://www.linkedin.com/in/johndoe",
                        }
                    ],
                    "confidence_score": 0.85,
                    "confidence_rationale": "High-quality data extracted from official company pages",
                    "source_urls": ["https://acme.com", "https://acme.com/about"],
                    "processing_status": "completed",
                }
            ]
        }
    }
