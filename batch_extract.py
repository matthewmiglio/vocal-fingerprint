#!/usr/bin/env python3
"""
Batch extract vocal signatures from all audio files in recordings/ directory.

Processes multiple files and saves signatures to signatures/ directory.
"""

import os
import sys
import argparse
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.panel import Panel
from rich.table import Table
from rich import box

from src.audio_io import load_audio, check_for_clipping
from src.features import extract_all_features
from src.signature_schema import create_signature
from src.utils import save_json, get_audio_files, ensure_directory_exists

console = Console()

RECORDINGS_DIR = "recordings"
SIGNATURES_DIR = "signatures"


def get_signature_path(audio_filename: str, output_dir: str) -> str:
    """
    Get the expected signature path for an audio file.

    Args:
        audio_filename: Name of audio file
        output_dir: Output directory for signatures

    Returns:
        Path to signature JSON file
    """
    base_name = os.path.splitext(audio_filename)[0]
    return os.path.join(output_dir, f"{base_name}.json")


def process_file(audio_path: str, output_dir: str, force: bool = False) -> tuple[bool, str]:
    """
    Process a single audio file.

    Args:
        audio_path: Path to audio file
        output_dir: Output directory for signature
        force: Force re-extraction even if signature exists

    Returns:
        Tuple of (success, message)
    """
    audio_filename = os.path.basename(audio_path)
    signature_path = get_signature_path(audio_filename, output_dir)

    # Check if signature already exists
    if os.path.exists(signature_path) and not force:
        return True, "skipped (already exists)"

    try:
        # Load audio
        y, sr = load_audio(audio_path, sr=None, mono=True)
        duration = len(y) / sr

        # Extract features
        features = extract_all_features(y, sr)

        # Create signature
        signature = create_signature(
            source_file=audio_filename,
            duration_sec=duration,
            sample_rate=sr,
            features=features
        )

        # Save signature
        save_json(signature, signature_path, indent=2)

        return True, "processed"

    except Exception as e:
        return False, f"error: {str(e)}"


def main():
    """Main batch processing function."""
    parser = argparse.ArgumentParser(
        description="Batch extract vocal signatures from recordings/ directory",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python batch_extract.py
  python batch_extract.py --force
  python batch_extract.py --recordings custom_audio/ --out custom_sigs/
        """
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help="Force re-extraction even if signature exists"
    )
    parser.add_argument(
        '--recordings',
        default=RECORDINGS_DIR,
        help=f"Input directory with audio files (default: {RECORDINGS_DIR}/)"
    )
    parser.add_argument(
        '--out',
        default=SIGNATURES_DIR,
        help=f"Output directory for signatures (default: {SIGNATURES_DIR}/)"
    )

    args = parser.parse_args()

    console.print(Panel.fit(
        "[bold cyan]Batch Vocal Signature Extractor[/bold cyan]\n"
        f"Processing files from: {args.recordings}/",
        border_style="cyan"
    ))

    # Ensure output directory exists
    ensure_directory_exists(args.out)

    # Get all audio files
    audio_files = get_audio_files(args.recordings)

    if not audio_files:
        console.print(f"\n[yellow]No audio files found in {args.recordings}/[/yellow]")
        console.print("[cyan]Supported formats: .wav, .mp3, .flac, .m4a[/cyan]")
        sys.exit(0)

    console.print(f"\n[cyan]Found {len(audio_files)} audio file(s)[/cyan]")

    # Process files with progress bar
    results = {
        'processed': 0,
        'skipped': 0,
        'errors': 0
    }

    error_details = []

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console
    ) as progress:

        task = progress.add_task("[cyan]Processing files...", total=len(audio_files))

        for audio_path in audio_files:
            filename = os.path.basename(audio_path)

            # Update progress description
            progress.update(task, description=f"[cyan]Processing {filename}...")

            # Process file
            success, message = process_file(audio_path, args.out, args.force)

            # Update results
            if not success:
                results['errors'] += 1
                error_details.append((filename, message))
            elif "skipped" in message:
                results['skipped'] += 1
            else:
                results['processed'] += 1

            # Advance progress
            progress.advance(task)

    # Print summary
    console.print("\n[bold]Processing Summary:[/bold]")

    summary_table = Table(box=box.ROUNDED, show_header=False)
    summary_table.add_column("Status", style="cyan")
    summary_table.add_column("Count", justify="right", style="white")

    summary_table.add_row("Processed", f"[green]{results['processed']}[/green]")
    summary_table.add_row("Skipped", f"[yellow]{results['skipped']}[/yellow]")
    summary_table.add_row("Errors", f"[red]{results['errors']}[/red]")
    summary_table.add_row("Total", str(len(audio_files)))

    console.print(summary_table)

    # Print error details if any
    if error_details:
        console.print("\n[bold red]Errors:[/bold red]")
        error_table = Table(box=box.ROUNDED)
        error_table.add_column("File", style="yellow")
        error_table.add_column("Error", style="red")

        for filename, error in error_details:
            error_table.add_row(filename, error)

        console.print(error_table)

    # Exit with appropriate code
    if results['errors'] > 0:
        sys.exit(1)
    else:
        console.print(f"\n[bold green]All signatures saved to: {args.out}/[/bold green]")
        if results['skipped'] > 0 and not args.force:
            console.print("[cyan]Tip: Use --force to re-extract existing signatures[/cyan]")


if __name__ == "__main__":
    main()
