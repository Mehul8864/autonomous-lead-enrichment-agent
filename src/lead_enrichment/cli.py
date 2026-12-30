"""Command-line interface for lead enrichment system."""

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, TaskID
from rich.table import Table

from lead_enrichment import __version__
from lead_enrichment.agent import ResearchOrchestrator
from lead_enrichment.config import get_settings
from lead_enrichment.extraction.parallel_processor import ParallelProcessor
from lead_enrichment.logging_config import get_logger, setup_logging
from lead_enrichment.models import CompanyIntelligence
from lead_enrichment.output import write_json_output

console = Console()
logger = get_logger(__name__)


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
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
        default=Path("output/output.json"),
        metavar="PATH",
        help="Output file path (default: output/output.json)",
    )

    parser.add_argument(
        "--parallel",
        action="store_true",
        default=True,
        help="Enable parallel processing (default: enabled)",
    )

    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Force sequential processing (disables parallel)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging (DEBUG level)",
    )

    return parser.parse_args(args)


def load_domains_from_file(file_path: Path) -> list[str]:
    """
    Load domains from a text file (one per line).

    Args:
        file_path: Path to file containing domains

    Returns:
        List of domain strings
    """
    try:
        with open(file_path) as f:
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
    domains: list[str] = []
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

    # Display configuration
    console.print("[bold]📋 Configuration:[/bold]")
    console.print(f"  • Domains: {len(domains)}")
    console.print(f"  • Output: {args.output}")
    console.print(f"  • Processing: {'Sequential' if args.sequential else 'Parallel'}")
    console.print(f"  • Verbose: {args.verbose}\n")

    try:
        # Load settings
        settings = get_settings()

        # Run research workflow
        return asyncio.run(run_research_workflow(domains, settings, args))

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠[/yellow] Interrupted by user")
        return 130
    except Exception as e:
        console.print(f"\n[red]✗[/red] Error: {e}")
        logger.exception("Fatal error")
        return 1


async def run_research_workflow(domains: list[str], settings, args) -> int:
    """
    Run the autonomous research workflow.

    Args:
        domains: Domains to research
        settings: Application settings
        args: CLI arguments

    Returns:
        Exit code
    """
    console.print("[bold]🚀 Starting Autonomous Research[/bold]\n")

    # Create orchestrator
    orchestrator = ResearchOrchestrator(settings)

    try:
        if args.sequential:
            # Sequential processing
            results = {}
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Processing domains...", total=len(domains))

                for i, domain in enumerate(domains, 1):
                    progress.update(
                        task, description=f"Researching {domain} ({i}/{len(domains)})..."
                    )
                    intelligence = await orchestrator.research_company(domain)
                    results[domain] = intelligence
                    progress.advance(task)

        else:
            # Parallel processing
            processor = ParallelProcessor(settings)

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("Processing domains in parallel...", total=None)

                results = await processor.process_domains(
                    domains=domains,
                    process_func=orchestrator.research_company,
                )

        # Display summary
        display_results_summary(results)

        # Write output
        try:
            write_json_output(
                intelligence_results=results,
                output_path=args.output,
                model=settings.openai_model,
                version=__version__,
            )
            console.print(f"\n[green]✓[/green] Output written to: {args.output}\n")
        except Exception as e:
            console.print(f"\n[red]✗[/red] Failed to write output: {e}\n")
            logger.error(f"Output write failed: {e}")
            return 1

        return 0

    finally:
        await orchestrator.close()


def display_results_summary(results: dict[str, CompanyIntelligence]) -> None:
    """
    Display summary of research results.

    Args:
        results: Dictionary of domain to intelligence
    """
    console.print("\n[bold]📊 Research Summary[/bold]\n")

    summary_table = Table()
    summary_table.add_column("Domain", style="cyan")
    summary_table.add_column("Status", style="green")
    summary_table.add_column("Confidence", justify="right")
    summary_table.add_column("Leadership", justify="right")
    summary_table.add_column("Contacts", justify="right")

    for domain, intelligence in results.items():
        status = intelligence.processing_status.value
        status_color = (
            "green"
            if status == "completed"
            else "yellow"
            if status == "partial"
            else "red"
        )

        summary_table.add_row(
            domain,
            f"[{status_color}]{status}[/{status_color}]",
            f"{intelligence.confidence_score:.2f}",
            str(len(intelligence.leadership)),
            str(len(intelligence.contact_emails)),
        )

    console.print(summary_table)

    # Overall stats
    successful = sum(
        1 for r in results.values() if r.processing_status.value == "completed"
    )
    console.print(
        f"\n[bold]Total:[/bold] {len(results)} domains processed, {successful} successful\n"
    )


if __name__ == "__main__":
    sys.exit(main())
