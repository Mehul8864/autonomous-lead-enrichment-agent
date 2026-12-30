"""Extended Pydantic models for LLM-based intelligence extraction."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator


class ExtractionEvidence(BaseModel):
    """Evidence supporting an extracted claim."""

    field_name: str = Field(
        ...,
        description="Name of the field this evidence supports",
    )
    extracted_value: str = Field(
        ...,
        description="The extracted value",
    )
    source_url: HttpUrl = Field(
        ...,
        description="URL where this evidence was found",
    )
    supporting_excerpt: str = Field(
        ...,
        description="Text excerpt supporting this extraction",
        max_length=500,
    )


class LeadershipExtraction(BaseModel):
    """Extracted leadership member with evidence."""

    full_name: str = Field(
        ...,
        description="Full name of the leadership member",
        min_length=2,
    )
    job_title: str = Field(
        ...,
        description="Job title or role",
        min_length=2,
    )
    linkedin_url: HttpUrl | None = Field(
        default=None,
        description="LinkedIn profile URL if explicitly found",
    )
    supporting_source_url: HttpUrl | None = Field(
        default=None,
        description="Source page where this person was mentioned",
    )
    confidence: float = Field(
        default=0.5,
        description="Confidence in this extraction",
        ge=0.0,
        le=1.0,
    )

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin_url(cls, v: HttpUrl | None) -> HttpUrl | None:
        """Validate that LinkedIn URLs point to linkedin.com domain."""
        if v is not None:
            url_str = str(v)
            if "linkedin.com" not in url_str.lower():
                raise ValueError("LinkedIn URL must be from linkedin.com domain")
        return v


class CustomerProfile(BaseModel):
    """Ideal Customer Profile information."""

    target_audience: str | None = Field(
        default=None,
        description="Primary target audience description",
    )
    customer_segments: list[str] = Field(
        default_factory=list,
        description="Identified customer segments",
    )
    ideal_company_types: list[str] = Field(
        default_factory=list,
        description="Types of companies that are ideal customers",
    )
    buyer_personas: list[str] = Field(
        default_factory=list,
        description="Buyer persona descriptions",
    )
    use_cases: list[str] = Field(
        default_factory=list,
        description="Common product use cases",
    )
    target_industries: list[str] = Field(
        default_factory=list,
        description="Target industries served",
    )


class PublicContacts(BaseModel):
    """Public contact information."""

    contact_emails: list[EmailStr] = Field(
        default_factory=list,
        description="Public business contact emails",
    )
    contact_page_url: HttpUrl | None = Field(
        default=None,
        description="URL of the contact page",
    )
    support_page_url: HttpUrl | None = Field(
        default=None,
        description="URL of the support page",
    )
    sales_page_url: HttpUrl | None = Field(
        default=None,
        description="URL of the sales page",
    )

    @field_validator("contact_emails")
    @classmethod
    def validate_unique_emails(cls, v: list[EmailStr]) -> list[EmailStr]:
        """Ensure email list contains unique addresses."""
        return list(dict.fromkeys(v))


class CompanyIntelligenceExtraction(BaseModel):
    """Complete structured company intelligence extraction result."""

    # Company Information
    company_name: str | None = Field(
        default=None,
        description="Official company name",
    )
    domain: str = Field(
        ...,
        description="Company website domain",
    )
    company_overview: str | None = Field(
        default=None,
        description="Two-sentence company overview",
        max_length=500,
    )

    @field_validator("company_overview")
    @classmethod
    def validate_overview_sentences(cls, v: str | None) -> str | None:
        """Ensure company overview is exactly 2 sentences or warn."""
        if v is None:
            return v

        # Count sentences (simple heuristic: split by . ! ?)
        import re

        sentences = [s.strip() for s in re.split(r'[.!?]+', v) if s.strip()]

        if len(sentences) > 2:
            # Truncate to 2 sentences and reconstruct
            truncated = '. '.join(sentences[:2])
            if not truncated.endswith('.'):
                truncated += '.'
            return truncated

        return v

    industry: str | None = Field(
        default=None,
        description="Primary industry or sector",
    )
    products_or_services: list[str] = Field(
        default_factory=list,
        description="Main products or services offered",
    )
    headquarters: str | None = Field(
        default=None,
        description="Headquarters location if explicitly stated",
    )
    company_website: HttpUrl | None = Field(
        default=None,
        description="Official company website",
    )

    # Customer Profile
    customer_profile: CustomerProfile = Field(
        default_factory=CustomerProfile,
        description="Ideal Customer Profile information",
    )

    # Public Contacts
    public_contacts: PublicContacts = Field(
        default_factory=PublicContacts,
        description="Public contact information",
    )

    # Leadership
    leadership: list[LeadershipExtraction] = Field(
        default_factory=list,
        description="Extracted leadership team members",
    )

    # Evidence
    evidence: list[ExtractionEvidence] = Field(
        default_factory=list,
        description="Supporting evidence for extracted claims",
    )

    # Quality Metrics
    confidence_score: float = Field(
        default=0.0,
        description="Overall extraction confidence (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
    confidence_rationale: str | None = Field(
        default=None,
        description="Explanation for the confidence score",
    )
    missing_fields: list[str] = Field(
        default_factory=list,
        description="Important fields that could not be extracted",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Warnings encountered during extraction",
    )
    extraction_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this extraction was performed",
    )
    extraction_status: str = Field(
        default="pending",
        description="Status of extraction process",
    )

    @field_validator("confidence_score")
    @classmethod
    def round_confidence(cls, v: float) -> float:
        """Round confidence score to 2 decimal places."""
        return round(v, 2)

    def add_warning(self, warning: str) -> None:
        """Add a warning message."""
        if warning not in self.warnings:
            self.warnings.append(warning)

    def add_evidence(self, evidence: ExtractionEvidence) -> None:
        """Add supporting evidence."""
        self.evidence.append(evidence)

    def is_complete(self) -> bool:
        """Check if extraction has minimum required information."""
        return bool(
            self.company_name
            and self.company_overview
            and (self.public_contacts.contact_emails or self.leadership)
            and self.confidence_score >= 0.3
        )
