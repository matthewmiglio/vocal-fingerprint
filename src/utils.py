"""
Utility functions for vocal fingerprint system.

Provides helpers for file operations, timestamping, and console output.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from rich.console import Console

# Global console for rich output
console = Console()


def get_timestamp_filename(extension: str = "wav", name: Optional[str] = None) -> str:
    """
    Generate a timestamped filename.

    Args:
        extension: File extension without dot (e.g., 'wav', 'json')
        name: Optional name to append to timestamp

    Returns:
        Filename in format YYYYMMDD_HHMMSS[_name].extension
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if name:
        # Sanitize name - remove problematic characters
        safe_name = "".join(c for c in name if c.isalnum() or c in (' ', '-', '_'))
        safe_name = safe_name.strip().replace(' ', '_')
        return f"{timestamp}_{safe_name}.{extension}"
    return f"{timestamp}.{extension}"


def ensure_directory_exists(path: str) -> None:
    """
    Create directory if it doesn't exist.

    Args:
        path: Directory path to create

    Raises:
        OSError: If directory cannot be created
    """
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
    except OSError as e:
        console.print(f"[red]Error creating directory {path}: {e}[/red]")
        raise


def save_json(data: Dict[str, Any], filepath: str, indent: int = 2) -> None:
    """
    Save dictionary to JSON file with pretty formatting.

    Args:
        data: Dictionary to save
        filepath: Output file path
        indent: JSON indentation level

    Raises:
        IOError: If file cannot be written
    """
    try:
        # Ensure parent directory exists
        parent_dir = os.path.dirname(filepath)
        if parent_dir:
            ensure_directory_exists(parent_dir)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
    except IOError as e:
        console.print(f"[red]Error saving JSON to {filepath}: {e}[/red]")
        raise


def load_json(filepath: str) -> Dict[str, Any]:
    """
    Load JSON file into dictionary.

    Args:
        filepath: Path to JSON file

    Returns:
        Parsed JSON as dictionary

    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If file is not valid JSON
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        console.print(f"[red]File not found: {filepath}[/red]")
        raise
    except json.JSONDecodeError as e:
        console.print(f"[red]Invalid JSON in {filepath}: {e}[/red]")
        raise


def get_audio_files(directory: str) -> list[str]:
    """
    Get all audio files in a directory.

    Args:
        directory: Directory to scan

    Returns:
        List of audio file paths
    """
    audio_extensions = {'.wav', '.mp3', '.flac', '.m4a'}
    audio_files = []

    if not os.path.exists(directory):
        return audio_files

    for filename in os.listdir(directory):
        ext = os.path.splitext(filename)[1].lower()
        if ext in audio_extensions:
            audio_files.append(os.path.join(directory, filename))

    return sorted(audio_files)


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted string (e.g., "1m 23s" or "45s")
    """
    if seconds >= 60:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        return f"{int(seconds)}s"


def safe_float_format(value: Optional[float], decimals: int = 2) -> str:
    """
    Format float value safely, handling None.

    Args:
        value: Float value or None
        decimals: Number of decimal places

    Returns:
        Formatted string or "N/A" if None
    """
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"
