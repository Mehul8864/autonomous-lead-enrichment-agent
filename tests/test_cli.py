"""Tests for CLI functionality."""

from pathlib import Path

import pytest

from lead_enrichment.cli import parse_args, load_domains_from_file


def test_parse_args_help():
    """Test that --help flag is recognized."""
    with pytest.raises(SystemExit) as exc_info:
        parse_args(["--help"])
    
    assert exc_info.value.code == 0


def test_parse_args_version():
    """Test that --version flag is recognized."""
    with pytest.raises(SystemExit) as exc_info:
        parse_args(["--version"])
    
    assert exc_info.value.code == 0


def test_parse_args_domains():
    """Test parsing domain arguments."""
    args = parse_args(["--domains", "example.com", "test.com"])
    
    assert args.domains == ["example.com", "test.com"]


def test_parse_args_output():
    """Test parsing output path."""
    args = parse_args(["--domains", "example.com", "--output", "results"])
    
    assert args.output == Path("results")


def test_parse_args_verbose():
    """Test verbose flag."""
    args = parse_args(["--domains", "example.com", "--verbose"])
    
    assert args.verbose is True


def test_parse_args_defaults():
    """Test default argument values."""
    args = parse_args(["--domains", "example.com"])
    
    assert args.output == Path("output")
    assert args.verbose is False


def test_load_domains_from_file(tmp_path):
    """Test loading domains from a file."""
    # Create test file
    test_file = tmp_path / "domains.txt"
    test_file.write_text("example.com\ntest.com\n# comment line\n\nacme.com\n")
    
    domains = load_domains_from_file(test_file)
    
    assert len(domains) == 3
    assert "example.com" in domains
    assert "test.com" in domains
    assert "acme.com" in domains
    assert "# comment line" not in domains


def test_load_domains_from_nonexistent_file():
    """Test that nonexistent file returns empty list."""
    domains = load_domains_from_file(Path("nonexistent.txt"))
    
    assert domains == []
