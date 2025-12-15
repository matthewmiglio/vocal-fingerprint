"""
Vocal signature JSON schema definition.

This module defines the structure of the vocal signature JSON output.
All numeric values are floats unless otherwise specified, and may be null
if the feature cannot be computed.
"""

from typing import Dict, Any, Optional
from datetime import datetime


def create_empty_signature() -> Dict[str, Any]:
    """
    Create an empty signature template with all fields set to null.

    Returns:
        Dictionary with signature structure and null values
    """
    return {
        "meta": {
            "created_at": None,
            "source_file": None,
            "duration_sec": None,
            "sample_rate": None,
            "notes": None
        },
        "pitch": {
            "voicing_rate": None,
            "f0_median_hz": None,
            "f0_range_hz_5_95": None,
            "pitch_stability_cents": None
        },
        "tone": {
            "spectral_centroid_hz": None,
            "spectral_rolloff_hz": None,
            "spectral_flatness": None,
            "spectral_tilt_proxy": None
        },
        "sibilance": {
            "sibilance_ratio": None
        },
        "dynamics": {
            "dynamic_range_db": None,
            "crest_factor_db": None
        },
        "low_end": {
            "low_boom_ratio": None,
            "body_ratio": None
        },
        "presence_ratio": None
    }


def create_signature(
    source_file: str,
    duration_sec: float,
    sample_rate: int,
    features: Dict[str, Any],
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a complete signature with metadata and features.

    Args:
        source_file: Path to the source audio file
        duration_sec: Duration of the audio in seconds
        sample_rate: Sample rate of the audio
        features: Dictionary of extracted features
        notes: Optional notes about the recording

    Returns:
        Complete signature dictionary
    """
    signature = create_empty_signature()

    # Fill in metadata
    signature["meta"]["created_at"] = datetime.utcnow().isoformat() + "Z"
    signature["meta"]["source_file"] = source_file
    signature["meta"]["duration_sec"] = duration_sec
    signature["meta"]["sample_rate"] = sample_rate
    signature["meta"]["notes"] = notes

    # Fill in features
    if "pitch" in features:
        signature["pitch"].update(features["pitch"])
    if "tone" in features:
        signature["tone"].update(features["tone"])
    if "sibilance" in features:
        signature["sibilance"].update(features["sibilance"])
    if "dynamics" in features:
        signature["dynamics"].update(features["dynamics"])
    if "low_end" in features:
        signature["low_end"].update(features["low_end"])
    if "presence_ratio" in features:
        signature["presence_ratio"] = features["presence_ratio"]

    return signature


# Field descriptions for documentation
FIELD_DESCRIPTIONS = {
    "meta.created_at": "ISO 8601 timestamp when signature was created",
    "meta.source_file": "Path to the source audio file",
    "meta.duration_sec": "Duration of audio in seconds",
    "meta.sample_rate": "Sample rate in Hz",
    "meta.notes": "Optional user notes",

    "pitch.voicing_rate": "Proportion of frames with detected pitch (0-1)",
    "pitch.f0_median_hz": "Median fundamental frequency in Hz",
    "pitch.f0_range_hz_5_95": "Pitch range between 5th and 95th percentiles (Hz)",
    "pitch.pitch_stability_cents": "Pitch stability measure in cents (lower = more stable)",

    "tone.spectral_centroid_hz": "Mean spectral centroid in Hz (brightness)",
    "tone.spectral_rolloff_hz": "Mean spectral rolloff frequency in Hz",
    "tone.spectral_flatness": "Mean spectral flatness (0=tonal, 1=noisy)",
    "tone.spectral_tilt_proxy": "Spectral tilt (slope of log-freq vs log-mag, 200Hz-8kHz)",

    "sibilance.sibilance_ratio": "Energy ratio of 5-10kHz vs 0-5kHz",

    "dynamics.dynamic_range_db": "Dynamic range in dB (95th/5th percentile RMS)",
    "dynamics.crest_factor_db": "Crest factor in dB (peak/mean RMS)",

    "low_end.low_boom_ratio": "Energy ratio of 20-120Hz vs total",
    "low_end.body_ratio": "Energy ratio of 120-500Hz vs total",

    "presence_ratio": "Energy ratio of 2-5kHz vs total"
}
