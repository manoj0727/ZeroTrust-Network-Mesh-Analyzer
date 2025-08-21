"""Command-line interface for Zero-Trust Network Mesh Analyzer."""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import click
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from zero_trust_analyzer import __version__
from zero_trust_analyzer.core.analyzer import NetworkAnalyzer, AnalysisConfig

app = typer.Typer(help="Zero-Trust Network Mesh Analyzer CLI")
console = Console()


@app.command()
def analyze(
    network: str = typer.Option("192.168.1.0/24", "--network", "-n", help="Network to analyze"),
    interface: str = typer.Option("eth0", "--interface", "-i", help="Network interface"),
    mode: str = typer.Option("real-time", "--mode", "-m", help="Analysis mode"),
    timeout: Optional[int] = typer.Option(None, "--timeout", "-t", help="Capture timeout"),
):
    """Start network analysis."""
    console.print(f"[bold green]Starting Zero-Trust Network Analysis[/bold green]")
    console.print(f"Network: {network}")
    console.print(f"Interface: {interface}")
    console.print(f"Mode: {mode}")
    
    config = AnalysisConfig(
        interface=interface,
        timeout=timeout,
        enable_ml=mode == "ml-enhanced"
    )
    
    analyzer = NetworkAnalyzer(config)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Analyzing network...", total=None)
        
        try:
            asyncio.run(analyzer.start_analysis())
        except KeyboardInterrupt:
            console.print("\n[yellow]Analysis interrupted[/yellow]")
        
        progress.update(task, completed=True)
    
    # Display results
    metrics = analyzer.get_metrics()
    
    table = Table(title="Analysis Results")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    
    table.add_row("Packets Captured", str(metrics.packets_captured))
    table.add_row("Bytes Processed", f"{metrics.bytes_processed:,}")
    table.add_row("Threat Score", f"{metrics.threat_score:.2f}")
    table.add_row("Anomalies Detected", str(metrics.anomalies_detected))
    
    console.print(table)


@app.command()
def report(
    format: str = typer.Option("json", "--format", "-f", help="Output format"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file"),
):
    """Generate security report."""
    console.print(f"[bold blue]Generating {format.upper()} report[/bold blue]")
    
    if output:
        console.print(f"Report saved to: {output}")
    else:
        console.print("Report output to console")


@app.command()
def policy(
    action: str = typer.Argument(..., help="Policy action (apply/validate/list)"),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Policy config file"),
):
    """Manage zero-trust policies."""
    console.print(f"[bold yellow]Policy action: {action}[/bold yellow]")
    
    if action == "apply" and config:
        console.print(f"Applying policies from: {config}")
    elif action == "validate":
        console.print("Validating current policies")
    elif action == "list":
        console.print("Listing active policies")


@app.command()
def version():
    """Show version information."""
    console.print(f"Zero-Trust Network Mesh Analyzer v{__version__}")


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()