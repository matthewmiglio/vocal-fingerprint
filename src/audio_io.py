"""
Audio I/O utilities for loading and saving audio files.

Provides wrappers around librosa and soundfile for consistent
audio handling across the application.
"""

import os
import numpy as np
import librosa
import soundfile as sf
from typing import Tuple, Optional
from .utils import console


SUPPORTED_FORMATS = {'.wav', '.mp3', '.flac', '.m4a'}


def load_audio(filepath: str, sr: Optional[int] = None, mono: bool = True) -> Tuple[np.ndarray, int]:
    """
    Load audio file and return normalized audio data.

    The audio is normalized to float32 in range [-1, 1].

    Args:
        filepath: Path to audio file
        sr: Target sample rate (None preserves original)
        mono: Convert to mono if True

    Returns:
        Tuple of (audio_data, sample_rate)
        audio_data is normalized to [-1, 1]

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file format is unsupported
        Exception: If file is corrupted or unreadable
    """
    # Check file exists
    if not os.path.exists(filepath):
        console.print(f"[red]Audio file not found: {filepath}[/red]")
        raise FileNotFoundError(f"Audio file not found: {filepath}")

    # Check file extension
    ext = os.path.splitext(filepath)[1].lower()
    if ext not in SUPPORTED_FORMATS:
        console.print(f"[red]Unsupported audio format: {ext}[/red]")
        console.print(f"[yellow]Supported formats: {', '.join(SUPPORTED_FORMATS)}[/yellow]")
        raise ValueError(f"Unsupported audio format: {ext}")

    try:
        # Load audio with librosa (automatically normalizes to [-1, 1])
        y, sample_rate = librosa.load(filepath, sr=sr, mono=mono)

        # Ensure it's float32 and normalized
        y = y.astype(np.float32)

        # Check for zero-length audio
        if len(y) == 0:
            console.print(f"[red]Audio file is empty: {filepath}[/red]")
            raise ValueError("Audio file contains no data")

        # Check duration
        duration = len(y) / sample_rate
        if duration < 0.1:  # Less than 100ms
            console.print(f"[yellow]Warning: Audio is very short ({duration:.2f}s)[/yellow]")

        return y, sample_rate

    except Exception as e:
        if isinstance(e, (FileNotFoundError, ValueError)):
            raise
        console.print(f"[red]Error loading audio file {filepath}: {e}[/red]")
        console.print("[yellow]The file may be corrupted or in an unsupported format.[/yellow]")
        raise


def save_audio(filepath: str, audio_data: np.ndarray, sample_rate: int) -> None:
    """
    Save audio data to WAV file.

    Args:
        filepath: Output file path
        audio_data: Audio data to save (will be clipped to [-1, 1])
        sample_rate: Sample rate in Hz

    Raises:
        IOError: If file cannot be written
    """
    try:
        # Ensure audio is in valid range
        audio_data = np.clip(audio_data, -1.0, 1.0)

        # Create parent directory if needed
        parent_dir = os.path.dirname(filepath)
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)

        # Save using soundfile
        sf.write(filepath, audio_data, sample_rate)

    except Exception as e:
        console.print(f"[red]Error saving audio to {filepath}: {e}[/red]")
        raise IOError(f"Failed to save audio: {e}")


def get_audio_info(filepath: str) -> dict:
    """
    Get information about an audio file without loading it entirely.

    Args:
        filepath: Path to audio file

    Returns:
        Dictionary with 'duration', 'sample_rate', 'channels'

    Raises:
        FileNotFoundError: If file doesn't exist
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Audio file not found: {filepath}")

    try:
        info = sf.info(filepath)
        return {
            'duration': info.duration,
            'sample_rate': info.samplerate,
            'channels': info.channels
        }
    except Exception as e:
        # Fallback to librosa for formats soundfile doesn't support
        try:
            y, sr = librosa.load(filepath, sr=None, mono=False)
            channels = 1 if y.ndim == 1 else y.shape[0]
            duration = y.shape[-1] / sr
            return {
                'duration': duration,
                'sample_rate': sr,
                'channels': channels
            }
        except Exception:
            console.print(f"[red]Error reading audio info from {filepath}: {e}[/red]")
            raise


def check_for_clipping(audio_data: np.ndarray, threshold: float = 0.99) -> bool:
    """
    Check if audio contains clipping (peaks near ±1.0).

    Args:
        audio_data: Audio data to check
        threshold: Peak threshold to consider clipping (default 0.99)

    Returns:
        True if clipping detected
    """
    peak = np.max(np.abs(audio_data))
    return peak >= threshold


def analyze_signal_level(audio_data: np.ndarray) -> dict:
    """
    Analyze signal levels in audio data.

    Args:
        audio_data: Audio data to analyze

    Returns:
        Dictionary with 'peak', 'rms', 'peak_db', 'rms_db'
    """
    peak = np.max(np.abs(audio_data))
    rms = np.sqrt(np.mean(audio_data ** 2))

    # Convert to dB
    peak_db = 20 * np.log10(peak) if peak > 0 else -np.inf
    rms_db = 20 * np.log10(rms) if rms > 0 else -np.inf

    return {
        'peak': peak,
        'rms': rms,
        'peak_db': peak_db,
        'rms_db': rms_db
    }
