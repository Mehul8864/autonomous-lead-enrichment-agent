"""Tests for agent state management."""

from datetime import datetime, timedelta

import pytest

from lead_enrichment.agent.state import ResearchState, WorkflowStage


def test_research_state_initialization():
    """Test research state initialization."""
    state = ResearchState(domain="example.com")
    
    assert state.domain == "example.com"
    assert state.current_stage == WorkflowStage.INITIALIZED
    assert state.iteration_count == 0
    assert state.completed_at is None
    assert not state.is_complete()


def test_advance_stage():
    """Test stage advancement."""
    state = ResearchState(domain="example.com")
    
    state.advance_stage(WorkflowStage.CRAWLING)
    assert state.current_stage == WorkflowStage.CRAWLING
    assert state.iteration_count == 1
    
    state.advance_stage(WorkflowStage.LLM_EXTRACTION)
    assert state.current_stage == WorkflowStage.LLM_EXTRACTION
    assert state.iteration_count == 2


def test_add_warning():
    """Test warning addition."""
    state = ResearchState(domain="example.com")
    
    state.add_warning("Test warning")
    assert "Test warning" in state.warnings
    
    # Should not add duplicates
    state.add_warning("Test warning")
    assert state.warnings.count("Test warning") == 1


def test_add_error():
    """Test error addition."""
    state = ResearchState(domain="example.com")
    
    state.add_error("Test error")
    assert "Test error" in state.errors
    
    # Should not add duplicates
    state.add_error("Test error")
    assert state.errors.count("Test error") == 1


def test_mark_completed():
    """Test marking workflow as completed."""
    state = ResearchState(domain="example.com")
    
    state.mark_completed()
    
    assert state.current_stage == WorkflowStage.COMPLETED
    assert state.completed_at is not None
    assert state.is_complete()


def test_mark_failed():
    """Test marking workflow as failed."""
    state = ResearchState(domain="example.com")
    
    state.mark_failed("Critical error")
    
    assert state.current_stage == WorkflowStage.FAILED
    assert state.completed_at is not None
    assert state.is_complete()
    assert "Critical error" in state.errors


def test_has_reached_max_iterations():
    """Test max iterations check."""
    state = ResearchState(domain="example.com", max_iterations=3)
    
    assert not state.has_reached_max_iterations()
    
    state.iteration_count = 3
    assert state.has_reached_max_iterations()
    
    state.iteration_count = 4
    assert state.has_reached_max_iterations()


def test_get_duration_seconds():
    """Test duration calculation."""
    state = ResearchState(domain="example.com")
    
    # Simulate some time passing
    state.started_at = datetime.utcnow() - timedelta(seconds=5)
    
    duration = state.get_duration_seconds()
    assert duration >= 4.9  # Allow small tolerance


def test_to_dict():
    """Test dictionary serialization."""
    state = ResearchState(
        domain="example.com",
        company_name="Example Corp",
        max_iterations=5,
    )
    
    state.advance_stage(WorkflowStage.CRAWLING)
    state.add_warning("Test warning")
    state.tokens_used = 1000
    state.api_cost = 0.05
    
    result = state.to_dict()
    
    assert result["domain"] == "example.com"
    assert result["company_name"] == "Example Corp"
    assert result["current_stage"] == "crawling"
    assert result["iteration_count"] == 1
    assert result["tokens_used"] == 1000
    assert result["api_cost"] == 0.05
    assert "Test warning" in result["warnings"]
