#!/usr/bin/env python3
"""
Interactive TUI recorder for vocal fingerprinting.

Records audio with configurable settings and saves to recordings/ directory.
"""

import os
import sys
import time
import numpy as np
import sounddevice as sd
import soundfile as sf
from rich.console import Console
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.table import Table
from rich import box
from src.utils import get_timestamp_filename, ensure_directory_exists

console = Console()

# Default settings
DEFAULT_SAMPLE_RATE = 48000
DEFAULT_DURATION = 20
DEFAULT_CHANNELS = 1  # Mono
RECORDINGS_DIR = "recordings"


def list_audio_devices():
    """List all available audio input devices."""
    devices = sd.query_devices()
    input_devices = []

    for idx, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            input_devices.append({
                'index': idx,
                'name': device['name'],
                'channels': device['max_input_channels'],
                'default_sr': device['default_samplerate']
            })

    return input_devices


def select_device() -> int:
    """
    Interactive device selection.

    Returns:
        Selected device index
    """
    console.print("\n[bold cyan]Available Audio Input Devices:[/bold cyan]")

    devices = list_audio_devices()

    if not devices:
        console.print("[red]No input devices found![/red]")
        console.print("[yellow]Please check your microphone connection.[/yellow]")
        sys.exit(1)

    # Create table
    table = Table(box=box.ROUNDED)
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Device Name", style="white")
    table.add_column("Channels", justify="right")
    table.add_column("Default SR", justify="right")

    for device in devices:
        table.add_row(
            str(device['index']),
            device['name'],
            str(device['channels']),
            f"{int(device['default_sr'])} Hz"
        )

    console.print(table)

    # Get default input device
    try:
        default_device = sd.query_devices(kind='input')['index']
    except Exception:
        default_device = devices[0]['index']

    # Prompt for selection
    while True:
        choice = Prompt.ask(
            f"\nSelect device",
            default=str(default_device)
        )

        try:
            device_idx = int(choice)
            if any(d['index'] == device_idx for d in devices):
                return device_idx
            else:
                console.print("[red]Invalid device index. Please try again.[/red]")
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


def select_sample_rate() -> int:
    """
    Select sample rate.

    Returns:
        Sample rate in Hz
    """
    common_rates = [44100, 48000, 96000]

    console.print("\n[bold cyan]Sample Rate Options:[/bold cyan]")
    for i, rate in enumerate(common_rates, 1):
        default_marker = " (default)" if rate == DEFAULT_SAMPLE_RATE else ""
        console.print(f"  {i}. {rate} Hz{default_marker}")

    while True:
        choice = Prompt.ask(
            "\nSelect sample rate",
            default="2"  # 48000 Hz
        )

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(common_rates):
                return common_rates[idx]
            else:
                console.print("[red]Invalid choice. Please try again.[/red]")
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


def select_channels() -> int:
    """
    Select mono or stereo.

    Returns:
        Number of channels (1 or 2)
    """
    console.print("\n[bold cyan]Channel Configuration:[/bold cyan]")
    console.print("  1. Mono (recommended)")
    console.print("  2. Stereo")

    while True:
        choice = Prompt.ask("\nSelect channels", default="1")

        if choice == "1":
            return 1
        elif choice == "2":
            return 2
        else:
            console.print("[red]Please enter 1 or 2.[/red]")


def get_recording_duration() -> float:
    """
    Get recording duration from user.

    Returns:
        Duration in seconds
    """
    while True:
        duration = IntPrompt.ask(
            "\n[bold cyan]Recording duration (seconds)[/bold cyan]",
            default=DEFAULT_DURATION
        )

        if duration > 0:
            return float(duration)
        else:
            console.print("[red]Duration must be positive.[/red]")


def get_gain_adjustment() -> float:
    """
    Get gain adjustment factor.

    Returns:
        Gain multiplier (0.1 to 2.0)
    """
    console.print("\n[bold cyan]Gain Adjustment:[/bold cyan]")
    console.print("  1.0 = No change (default)")
    console.print("  0.5 = Half volume")
    console.print("  2.0 = Double volume")

    while True:
        gain_str = Prompt.ask("\nGain multiplier", default="1.0")

        try:
            gain = float(gain_str)
            if 0.1 <= gain <= 2.0:
                return gain
            else:
                console.print("[red]Gain must be between 0.1 and 2.0.[/red]")
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


def countdown(seconds: int = 3):
    """Display countdown before recording."""
    console.print()
    for i in range(seconds, 0, -1):
        console.print(f"[bold yellow]Recording in {i}...[/bold yellow]", end="\r")
        time.sleep(1)
    console.print("[bold green]Recording NOW!     [/bold green]")


def record_audio(
    device: int,
    sample_rate: int,
    channels: int,
    duration: float,
    gain: float = 1.0
) -> np.ndarray:
    """
    Record audio from selected device.

    Args:
        device: Device index
        sample_rate: Sample rate in Hz
        channels: Number of channels
        duration: Recording duration in seconds
        gain: Gain multiplier

    Returns:
        Recorded audio data
    """
    # Countdown
    countdown(3)

    # Record with progress indicator
    recording = None

    def callback(indata, frames, time_info, status):
        """Callback for audio recording."""
        if status:
            console.print(f"[yellow]Status: {status}[/yellow]")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold green]Recording..."),
            console=console
        ) as progress:
            task = progress.add_task("", total=None)

            # Record audio
            recording = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=channels,
                device=device,
                dtype='float32'
            )

            # Wait for recording to complete
            sd.wait()

        console.print("[bold green]Recording complete![/bold green]")

        # Apply gain
        if gain != 1.0:
            recording = recording * gain

        # Clip to valid range
        recording = np.clip(recording, -1.0, 1.0)

        # Check for clipping
        peak = np.max(np.abs(recording))
        if peak >= 0.99:
            console.print("[yellow]Warning: Signal may be clipping (peaks near ±1.0)[/yellow]")
        elif peak < 0.1:
            console.print("[yellow]Warning: Signal is very quiet (low levels)[/yellow]")

        # Display level info
        rms = np.sqrt(np.mean(recording ** 2))
        peak_db = 20 * np.log10(peak) if peak > 0 else -np.inf
        rms_db = 20 * np.log10(rms) if rms > 0 else -np.inf

        console.print(f"\n[cyan]Peak level: {peak_db:.1f} dB[/cyan]")
        console.print(f"[cyan]RMS level: {rms_db:.1f} dB[/cyan]")

        return recording

    except Exception as e:
        console.print(f"[red]Recording error: {e}[/red]")
        raise


def save_recording(audio_data: np.ndarray, sample_rate: int, take_name: str = None) -> str:
    """
    Save recording to file.

    Args:
        audio_data: Audio data to save
        sample_rate: Sample rate
        take_name: Optional take name

    Returns:
        Path to saved file
    """
    # Ensure recordings directory exists
    ensure_directory_exists(RECORDINGS_DIR)

    # Generate filename
    filename = get_timestamp_filename(extension="wav", name=take_name)
    filepath = os.path.join(RECORDINGS_DIR, filename)

    # Save file
    sf.write(filepath, audio_data, sample_rate)

    return filepath


def main():
    """Main recording interface."""
    console.print(Panel.fit(
        "[bold cyan]Vocal Fingerprint Recorder[/bold cyan]\n"
        "Record audio for vocal signature extraction",
        border_style="cyan"
    ))

    try:
        # Configuration
        device = select_device()
        sample_rate = select_sample_rate()
        channels = select_channels()
        duration = get_recording_duration()
        gain = get_gain_adjustment()

        # Optional take name
        console.print()
        take_name = Prompt.ask(
            "[bold cyan]Take name (optional)[/bold cyan]",
            default=""
        ).strip()

        if not take_name:
            take_name = None

        # Confirm settings
        console.print("\n[bold]Recording Settings:[/bold]")
        console.print(f"  Device: {device}")
        console.print(f"  Sample Rate: {sample_rate} Hz")
        console.print(f"  Channels: {'Mono' if channels == 1 else 'Stereo'}")
        console.print(f"  Duration: {duration}s")
        console.print(f"  Gain: {gain}x")
        if take_name:
            console.print(f"  Take Name: {take_name}")

        # Confirm
        if not Confirm.ask("\nProceed with recording?", default=True):
            console.print("[yellow]Recording cancelled.[/yellow]")
            return

        # Record
        audio_data = record_audio(device, sample_rate, channels, duration, gain)

        # Save
        filepath = save_recording(audio_data, sample_rate, take_name)

        console.print(f"\n[bold green]Saved to: {filepath}[/bold green]")

        # Ask if user wants to record another
        if Confirm.ask("\nRecord another take?", default=False):
            console.print("\n" + "="*50 + "\n")
            main()

    except KeyboardInterrupt:
        console.print("\n[yellow]Recording cancelled by user.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
