"""
Vocal Fingerprint - Extract repeatable vocal signatures from audio recordings.

This package provides tools for recording, analyzing, and extracting
stable acoustic signatures from vocal performances.
"""

__version__ = "1.0.0"

from . import audio_io
from . import features
from . import signature_schema
from . import utils

__all__ = ["audio_io", "features", "signature_schema", "utils"]
