"""Agent workflow state management."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from lead_enrichment.crawler.models import CrawlResult, ProcessedContent
from lead_enrichment.llm.models import CompanyIntelligenceExtraction
from lead_enrichment.models import CompanyIntelligence


class WorkflowStage(StrEnum):
    """Workflow execution stage."""

    INITIALIZED = "initialized"
    CRAWLING = "crawling"
    CONTENT_PROCESSING = "content_processing"
    LLM_EXTRACTION = "llm_extraction"
    SEARCH_DISCOVERY = "search_discovery"
    LINKEDIN_ENRICHMENT = "linkedin_enrichment"
    FINAL_ASSEMBLY = "final_assembly"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ResearchState:
    """State tracker for autonomous company research workflow."""

    # Input
    domain: str
    company_name: str | None = None

    # Workflow tracking
    current_stage: WorkflowStage = WorkflowStage.INITIALIZED
    iteration_count: int = 0
    max_iterations: int = 5
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None

    # Intermediate results
    crawl_result: CrawlResult | None = None
    processed_content: ProcessedContent | None = None
    llm_extraction: CompanyIntelligenceExtraction | None = None
    final_intelligence: CompanyIntelligence | None = None

    # Decision tracking
    needs_search: bool = False
    search_available: bool = False
    missing_fields: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    # Metrics
    tokens_used: int = 0
    api_cost: float = 0.0
    search_queries_made: int = 0
    linkedin_profiles_discovered: int = 0

    def advance_stage(self, next_stage: WorkflowStage) -> None:
        """
        Advance to the next workflow stage.

        Args:
            next_stage: Next stage to transition to
        """
        self.current_stage = next_stage
        self.iteration_count += 1

    def add_warning(self, message: str) -> None:
        """Add a warning message."""
        if message not in self.warnings:
            self.warnings.append(message)

    def add_error(self, message: str) -> None:
        """Add an error message."""
        if message not in self.errors:
            self.errors.append(message)

    def mark_completed(self) -> None:
        """Mark workflow as completed."""
        self.current_stage = WorkflowStage.COMPLETED
        self.completed_at = datetime.utcnow()

    def mark_failed(self, error: str) -> None:
        """Mark workflow as failed."""
        self.current_stage = WorkflowStage.FAILED
        self.completed_at = datetime.utcnow()
        self.add_error(error)

    def is_complete(self) -> bool:
        """Check if workflow is complete."""
        return self.current_stage in [WorkflowStage.COMPLETED, WorkflowStage.FAILED]

    def has_reached_max_iterations(self) -> bool:
        """Check if maximum iterations reached."""
        return self.iteration_count >= self.max_iterations

    def get_duration_seconds(self) -> float:
        """Get workflow duration in seconds."""
        end_time = self.completed_at or datetime.utcnow()
        return (end_time - self.started_at).total_seconds()

    def to_dict(self) -> dict:
        """Convert state to dictionary for serialization."""
        return {
            "domain": self.domain,
            "company_name": self.company_name,
            "current_stage": self.current_stage.value,
            "iteration_count": self.iteration_count,
            "duration_seconds": self.get_duration_seconds(),
            "tokens_used": self.tokens_used,
            "api_cost": self.api_cost,
            "search_queries_made": self.search_queries_made,
            "linkedin_profiles_discovered": self.linkedin_profiles_discovered,
            "warnings": self.warnings,
            "errors": self.errors,
        }
