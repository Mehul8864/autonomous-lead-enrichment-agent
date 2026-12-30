"""Tests for output module."""

import json
from pathlib import Path

import pytest
from pydantic import HttpUrl

from lead_enrichment.models import CompanyIntelligence, Evidence, LeadershipMember, ProcessingStatus
from lead_enrichment.output import write_json_output, write_json_string
from lead_enrichment.output.metadata import create_metadata
from lead_enrichment.output.serializers import intelligence_to_dict


def test_intelligence_to_dict():
    """Test converting intelligence to dictionary."""
    intelligence = CompanyIntelligence(
        domain="example.com",
        company_name="Example Corp",
        company_overview="A test company. It does interesting work.",
        contact_emails=["contact@example.com"],
        leadership=[
            LeadershipMember(
                full_name="John Doe",
                role="CEO",
                linkedin_url=HttpUrl("https://www.linkedin.com/in/johndoe"),
            )
        ],
        confidence_score=0.85,
        processing_status=ProcessingStatus.COMPLETED,
    )

    result = intelligence_to_dict(intelligence)

    assert result["domain"] == "example.com"
    assert result["company_name"] == "Example Corp"
    assert len(result["leadership"]) == 1
    assert result["leadership"][0]["full_name"] == "John Doe"
    assert result["processing_status"] == "completed"


def test_create_metadata():
    """Test metadata creation."""
    results = {
        "example1.com": CompanyIntelligence(
            domain="example1.com",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.9,
        ),
        "example2.com": CompanyIntelligence(
            domain="example2.com",
            processing_status=ProcessingStatus.FAILED,
            confidence_score=0.0,
        ),
    }

    metadata = create_metadata(results, model="gpt-4o-mini", version="1.0.0")

    assert metadata["total_domains"] == 2
    assert metadata["successful_domains"] == 1
    assert metadata["failed_domains"] == 1
    assert metadata["model"] == "gpt-4o-mini"
    assert metadata["version"] == "1.0.0"
    assert "generated_at" in metadata


def test_write_json_string():
    """Test JSON string generation."""
    results = {
        "example.com": CompanyIntelligence(
            domain="example.com",
            company_name="Example Corp",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )
    }

    json_str = write_json_string(results, model="gpt-4o-mini", version="1.0.0")

    # Should be valid JSON
    data = json.loads(json_str)

    assert "metadata" in data
    assert "companies" in data
    assert len(data["companies"]) == 1
    assert data["companies"][0]["domain"] == "example.com"


def test_write_json_output(tmp_path):
    """Test writing JSON to file."""
    output_file = tmp_path / "output.json"

    results = {
        "example.com": CompanyIntelligence(
            domain="example.com",
            company_name="Example Corp",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.75,
        )
    }

    write_json_output(
        results,
        output_path=output_file,
        model="gpt-4o-mini",
        version="1.0.0",
    )

    # File should exist
    assert output_file.exists()

    # Content should be valid JSON
    with open(output_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["metadata"]["total_domains"] == 1
    assert len(data["companies"]) == 1


def test_write_json_output_creates_directory(tmp_path):
    """Test that output directory is created if it doesn't exist."""
    output_file = tmp_path / "nested" / "dir" / "output.json"

    results = {
        "example.com": CompanyIntelligence(
            domain="example.com",
            processing_status=ProcessingStatus.COMPLETED,
            confidence_score=0.8,
        )
    }

    write_json_output(results, output_file, model="gpt-4o-mini", version="1.0.0")

    assert output_file.exists()
    assert output_file.parent.exists()
