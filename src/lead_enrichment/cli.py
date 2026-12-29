"""Command-line interface for lead enrichment system."""

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from lead_enrichment import __version__
from lead_enrichment.config import get_settings
from lead_enrichment.crawler import WebCrawler
from lead_enrichment.extraction.token_optimizer import optimize_content_for_tokens
from lead_enrichment.logging_config import get_logger, setup_logging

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
    console.print(f"  • Verbose: {args.verbose}\n")

    try:
        # Load settings
        settings = get_settings()

        # Run crawler
        return asyncio.run(run_crawler(domains, settings, args.output))

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠[/yellow] Interrupted by user")
        return 130
    except Exception as e:
        console.print(f"\n[red]✗[/red] Error: {e}")
        logger.exception("Fatal error")
        return 1


async def run_crawler(domains: list[str], settings, output_path: Path) -> int:
    """
    Run the crawler asynchronously.

    Args:
        domains: Domains to crawl
        settings: Application settings
        output_path: Output directory

    Returns:
        Exit code
    """
    console.print("[bold]🚀 Starting Crawler[/bold]\n")

    crawler = WebCrawler(settings)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Crawling domains...", total=len(domains))

        all_results = []

        for i, domain in enumerate(domains, 1):
            progress.update(task, description=f"Crawling {domain} ({i}/{len(domains)})...")

            try:
                # Start browser if not already started
                if not crawler.browser_manager._browser:
                    await crawler.browser_manager.start()

                result = await crawler.crawl_domain(domain)
                all_results.append((domain, result))

                # Show brief result
                status_icon = "✓" if result.status.value in ["completed", "partial"] else "✗"
                console.print(
                    f"  {status_icon} {domain}: "
                    f"{len(result.successfully_crawled_pages)} pages crawled "
                    f"({result.crawl_duration:.1f}s)"
                )

            except Exception as e:
                console.print(f"  ✗ {domain}: Failed ({e})")
                logger.error(f"Error crawling {domain}: {e}")

            progress.advance(task)

        # Close browser
        await crawler.browser_manager.close()

    # Display summary
    console.print("\n[bold]📊 Crawl Summary[/bold]\n")

    summary_table = Table()
    summary_table.add_column("Domain", style="cyan")
    summary_table.add_column("Status", style="green")
    summary_table.add_column("Pages", justify="right")
    summary_table.add_column("Failed", justify="right")
    summary_table.add_column("Duration", justify="right")

    total_pages = 0
    total_failed = 0

    for domain, result in all_results:
        status_color = "green" if result.status.value == "completed" else "yellow" if result.status.value == "partial" else "red"
        summary_table.add_row(
            domain,
            f"[{status_color}]{result.status.value}[/{status_color}]",
            str(len(result.successfully_crawled_pages)),
            str(len(result.failed_pages)),
            f"{result.crawl_duration:.1f}s",
        )
        total_pages += len(result.successfully_crawled_pages)
        total_failed += len(result.failed_pages)

    console.print(summary_table)

    console.print(f"\n[bold]Total:[/bold] {total_pages} pages crawled, {total_failed} failed\n")

    # Show token optimization stats for first domain as example
    if all_results and all_results[0][1].successfully_crawled_pages:
        domain, result = all_results[0]
        if result.successfully_crawled_pages:
            console.print(f"[bold]🔧 Token Optimization Example ({domain}):[/bold]")
            processed = optimize_content_for_tokens(
                result.successfully_crawled_pages,
                settings.max_context_tokens,
                domain,
            )
            console.print(f"  • Original: {processed.estimated_original_tokens:,} tokens")
            console.print(f"  • Optimized: {processed.final_context_tokens:,} tokens")
            console.print(f"  • Reduction: {processed.reduction_percentage:.1f}%")
            console.print(f"  • Pages included: {len(processed.source_urls)}\n")

    console.print("[dim]Note: LLM extraction will be implemented in future milestones[/dim]\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
