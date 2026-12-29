"""Command-line interface for lead enrichment system."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from rich.console import Console

from lead_enrichment import __version__
from lead_enrichment.logging_config import setup_logging, get_logger


console = Console()
logger = get_logger(__name__)


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """
    Parse command-line arguments.
    
    Args:
        args: Argument list to parse (defaults to sys.argv)
        
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        prog="lead-enrichment",
        description="Autonomous company intelligence enrichment system",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --domains postman.com supabase.com vapi.ai
  %(prog)s --domains companies.txt --output results.json
  %(prog)s --domains acme.com --verbose

For more information, visit: https://github.com/Mehul8864/autonomous-lead-enrichment-agent
        """,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "--domains",
        nargs="+",
        required=False,
        metavar="DOMAIN",
        help="Company domains to enrich (e.g., postman.com supabase.com) or path to file with domains",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output"),
        metavar="PATH",
        help="Output directory or file path (default: output/)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging (DEBUG level)",
    )

    return parser.parse_args(args)


def load_domains_from_file(file_path: Path) -> List[str]:
    """
    Load domains from a text file (one per line).
    
    Args:
        file_path: Path to file containing domains
        
    Returns:
        List of domain strings
    """
    try:
        with open(file_path, "r") as f:
            domains = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        logger.info(f"Loaded {len(domains)} domains from {file_path}")
        return domains
    except Exception as e:
        logger.error(f"Failed to load domains from {file_path}: {e}")
        return []


def main() -> int:
    """
    Main CLI entry point.
    
    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    args = parse_args()

    # Setup logging
    log_level = "DEBUG" if args.verbose else "INFO"
    setup_logging(level=log_level)

    # Display banner
    console.print("\n[bold cyan]Autonomous Lead Enrichment Agent[/bold cyan]")
    console.print(f"[dim]Version {__version__}[/dim]\n")

    # Validate domains
    if not args.domains:
        console.print("[yellow]⚠[/yellow] No domains specified. Use --domains to provide company domains.")
        console.print("\n[dim]Example:[/dim] lead-enrichment --domains postman.com supabase.com vapi.ai\n")
        return 1

    # Process domains input
    domains: List[str] = []
    for domain_input in args.domains:
        input_path = Path(domain_input)
        if input_path.exists() and input_path.is_file():
            # Load from file
            domains.extend(load_domains_from_file(input_path))
        else:
            # Treat as domain
            domains.append(domain_input)

    if not domains:
        console.print("[red]✗[/red] No valid domains to process.\n")
        return 1

    logger.info(f"Processing {len(domains)} domain(s): {', '.join(domains)}")

    # Display current status
    console.print("[bold]📋 Configuration:[/bold]")
    console.print(f"  • Domains: {len(domains)}")
    console.print(f"  • Output: {args.output}")
    console.print(f"  • Verbose: {args.verbose}\n")

    # Placeholder for future implementation
    console.print("[yellow]ℹ[/yellow] [bold]Foundation Ready[/bold]")
    console.print("  The project foundation is initialized and ready.")
    console.print("  Full enrichment pipeline will be implemented in future milestones.\n")

    console.print("[dim]Current milestone: Project foundation and configuration[/dim]")
    console.print("[dim]Next milestone: Web crawler and content extraction implementation[/dim]\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
