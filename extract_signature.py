#!/usr/bin/env python3
"""
Extract vocal signature from an audio file.

Analyzes audio and outputs a JSON signature file with acoustic features.
"""

import os
import sys
import argparse
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel

from src.audio_io import load_audio, check_for_clipping
from src.features import extract_all_features
from src.signature_schema import create_signature
from src.utils import save_json, safe_float_format, format_duration, ensure_directory_exists

console = Console()

SIGNATURES_DIR = "signatures"


def print_signature_summary(signature: dict):
    """
    Print human-readable summary of signature.

    Args:
        signature: Signature dictionary
    """
    console.print("\n[bold cyan]Vocal Signature Summary[/bold cyan]")

    # Metadata
    meta_table = Table(title="Metadata", box=box.ROUNDED, show_header=False)
    meta_table.add_column("Field", style="cyan")
    meta_table.add_column("Value", style="white")

    meta = signature['meta']
    meta_table.add_row("Source File", meta['source_file'])
    meta_table.add_row("Duration", format_duration(meta['duration_sec']))
    meta_table.add_row("Sample Rate", f"{meta['sample_rate']} Hz")
    meta_table.add_row("Created", meta['created_at'])
    if meta.get('notes'):
        meta_table.add_row("Notes", meta['notes'])

    console.print(meta_table)

    # Pitch Features
    pitch_table = Table(title="Pitch Features", box=box.ROUNDED, show_header=False)
    pitch_table.add_column("Feature", style="cyan")
    pitch_table.add_column("Value", style="white")

    pitch = signature['pitch']
    pitch_table.add_row("Voicing Rate", safe_float_format(pitch['voicing_rate'], 3))
    pitch_table.add_row("Median F0", f"{safe_float_format(pitch['f0_median_hz'], 1)} Hz")
    pitch_table.add_row("F0 Range (5-95%)", f"{safe_float_format(pitch['f0_range_hz_5_95'], 1)} Hz")
    pitch_table.add_row("Pitch Stability", f"{safe_float_format(pitch['pitch_stability_cents'], 1)} cents")

    console.print(pitch_table)

    # Tone Features
    tone_table = Table(title="Tone Features", box=box.ROUNDED, show_header=False)
    tone_table.add_column("Feature", style="cyan")
    tone_table.add_column("Value", style="white")

    tone = signature['tone']
    tone_table.add_row("Spectral Centroid", f"{safe_float_format(tone['spectral_centroid_hz'], 1)} Hz")
    tone_table.add_row("Spectral Rolloff", f"{safe_float_format(tone['spectral_rolloff_hz'], 1)} Hz")
    tone_table.add_row("Spectral Flatness", safe_float_format(tone['spectral_flatness'], 3))
    tone_table.add_row("Spectral Tilt", safe_float_format(tone['spectral_tilt_proxy'], 3))

    console.print(tone_table)

    # Dynamics & Bands
    other_table = Table(title="Dynamics & Frequency Bands", box=box.ROUNDED, show_header=False)
    other_table.add_column("Feature", style="cyan")
    other_table.add_column("Value", style="white")

    dynamics = signature['dynamics']
    other_table.add_row("Dynamic Range", f"{safe_float_format(dynamics['dynamic_range_db'], 1)} dB")
    other_table.add_row("Crest Factor", f"{safe_float_format(dynamics['crest_factor_db'], 1)} dB")

    sibilance = signature['sibilance']
    other_table.add_row("Sibilance Ratio", safe_float_format(sibilance['sibilance_ratio'], 3))

    low_end = signature['low_end']
    other_table.add_row("Low Boom (20-120Hz)", safe_float_format(low_end['low_boom_ratio'], 4))
    other_table.add_row("Body (120-500Hz)", safe_float_format(low_end['body_ratio'], 4))
    other_table.add_row("Presence (2-5kHz)", safe_float_format(signature['presence_ratio'], 4))

    console.print(other_table)


def main():
    """Main extraction function."""
    parser = argparse.ArgumentParser(
        description="Extract vocal signature from audio file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python extract_signature.py recordings/take1.wav
  python extract_signature.py audio.mp3 --notes "Test recording" --print
  python extract_signature.py file.wav --name custom_sig --out custom_dir/
        """
    )

    parser.add_argument(
        'audio_file',
        help="Path to audio file (.wav, .mp3, .flac, .m4a)"
    )
    parser.add_argument(
        '--notes',
        default=None,
        help="Optional notes to include in signature"
    )
    parser.add_argument(
        '--name',
        default=None,
        help="Custom name for output signature file (without extension)"
    )
    parser.add_argument(
        '--out',
        default=SIGNATURES_DIR,
        help=f"Output directory (default: {SIGNATURES_DIR}/)"
    )
    parser.add_argument(
        '--print',
        action='store_true',
        dest='print_summary',
        help="Print human-readable summary to console"
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.audio_file):
        console.print(f"[red]Error: File not found: {args.audio_file}[/red]")
        sys.exit(1)

    console.print(Panel.fit(
        "[bold cyan]Vocal Signature Extractor[/bold cyan]\n"
        f"Processing: {args.audio_file}",
        border_style="cyan"
    ))

    try:
        # Load audio
        console.print("\n[cyan]Loading audio...[/cyan]")
        y, sr = load_audio(args.audio_file, sr=None, mono=True)

        duration = len(y) / sr
        console.print(f"[green]Loaded {format_duration(duration)} at {sr} Hz[/green]")

        # Check for clipping
        if check_for_clipping(y):
            console.print("[yellow]Warning: Audio may contain clipping[/yellow]")

        # Extract features
        console.print("\n[cyan]Extracting features...[/cyan]")
        features = extract_all_features(y, sr)

        # Create signature
        source_file = os.path.basename(args.audio_file)
        signature = create_signature(
            source_file=source_file,
            duration_sec=duration,
            sample_rate=sr,
            features=features,
            notes=args.notes
        )

        # Determine output filename
        if args.name:
            output_filename = f"{args.name}.json"
        else:
            # Use input filename, replace extension with .json
            base_name = os.path.splitext(source_file)[0]
            output_filename = f"{base_name}.json"

        # Ensure output directory exists
        ensure_directory_exists(args.out)

        # Save signature
        output_path = os.path.join(args.out, output_filename)
        save_json(signature, output_path, indent=2)

        console.print(f"\n[bold green]Signature saved to: {output_path}[/bold green]")

        # Print summary if requested
        if args.print_summary:
            print_signature_summary(signature)

    except KeyboardInterrupt:
        console.print("\n[yellow]Extraction cancelled by user.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
