"""
Feature extraction for vocal signatures.

Implements DSP algorithms for extracting stable acoustic features
from vocal recordings.
"""

import numpy as np
import librosa
from typing import Dict, Any, Optional, Tuple
from .utils import console


# Constants for feature extraction
N_FFT = 4096
HOP_LENGTH = 512
FMIN_PITCH = 60  # Hz
FMAX_PITCH = 600  # Hz


def extract_pitch_features(y: np.ndarray, sr: int) -> Dict[str, Optional[float]]:
    """
    Extract pitch-related features using YIN algorithm.

    Args:
        y: Audio signal (mono, normalized)
        sr: Sample rate

    Returns:
        Dictionary with pitch features:
        - voicing_rate: proportion of voiced frames
        - f0_median_hz: median fundamental frequency
        - f0_range_hz_5_95: pitch range (95th - 5th percentile)
        - pitch_stability_cents: pitch stability in cents
    """
    try:
        # Extract f0 using YIN
        f0 = librosa.yin(
            y,
            fmin=FMIN_PITCH,
            fmax=FMAX_PITCH,
            sr=sr,
            frame_length=N_FFT,
            hop_length=HOP_LENGTH
        )

        # Identify voiced frames (valid f0 values)
        voiced_mask = np.isfinite(f0) & (f0 > 0)

        # Calculate voicing rate
        voicing_rate = float(np.mean(voiced_mask)) if len(voiced_mask) > 0 else None

        if not np.any(voiced_mask):
            # No voiced frames detected
            return {
                'voicing_rate': 0.0,
                'f0_median_hz': None,
                'f0_range_hz_5_95': None,
                'pitch_stability_cents': None
            }

        # Extract valid f0 values
        f0_valid = f0[voiced_mask]

        # Calculate median f0
        f0_median = float(np.median(f0_valid))

        # Calculate f0 range (5th to 95th percentile)
        f0_5th = float(np.percentile(f0_valid, 5))
        f0_95th = float(np.percentile(f0_valid, 95))
        f0_range = f0_95th - f0_5th

        # Calculate pitch stability in cents
        # Formula: 1200 * log2(std / median)
        f0_std = float(np.std(f0_valid))
        if f0_median > 0 and f0_std > 0:
            pitch_stability_cents = float(1200 * np.log2(f0_std / f0_median))
        else:
            pitch_stability_cents = None

        return {
            'voicing_rate': voicing_rate,
            'f0_median_hz': f0_median,
            'f0_range_hz_5_95': f0_range,
            'pitch_stability_cents': pitch_stability_cents
        }

    except Exception as e:
        console.print(f"[yellow]Warning: Error extracting pitch features: {e}[/yellow]")
        return {
            'voicing_rate': None,
            'f0_median_hz': None,
            'f0_range_hz_5_95': None,
            'pitch_stability_cents': None
        }


def extract_tone_features(y: np.ndarray, sr: int) -> Dict[str, Optional[float]]:
    """
    Extract spectral/tonal features.

    Args:
        y: Audio signal (mono, normalized)
        sr: Sample rate

    Returns:
        Dictionary with tone features:
        - spectral_centroid_hz: mean spectral centroid
        - spectral_rolloff_hz: mean spectral rolloff
        - spectral_flatness: mean spectral flatness
        - spectral_tilt_proxy: spectral tilt (200Hz-8kHz)
    """
    try:
        # Compute STFT
        stft = librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)
        mag_spec = np.abs(stft)

        # Spectral centroid
        centroid = librosa.feature.spectral_centroid(
            S=mag_spec,
            sr=sr,
            n_fft=N_FFT,
            hop_length=HOP_LENGTH
        )[0]
        spectral_centroid_hz = float(np.mean(centroid))

        # Spectral rolloff
        rolloff = librosa.feature.spectral_rolloff(
            S=mag_spec,
            sr=sr,
            n_fft=N_FFT,
            hop_length=HOP_LENGTH,
            roll_percent=0.85
        )[0]
        spectral_rolloff_hz = float(np.mean(rolloff))

        # Spectral flatness
        flatness = librosa.feature.spectral_flatness(
            S=mag_spec,
            n_fft=N_FFT,
            hop_length=HOP_LENGTH
        )[0]
        spectral_flatness = float(np.mean(flatness))

        # Spectral tilt proxy (linear regression of log-freq vs log-mag)
        spectral_tilt = calculate_spectral_tilt(mag_spec, sr)

        return {
            'spectral_centroid_hz': spectral_centroid_hz,
            'spectral_rolloff_hz': spectral_rolloff_hz,
            'spectral_flatness': spectral_flatness,
            'spectral_tilt_proxy': spectral_tilt
        }

    except Exception as e:
        console.print(f"[yellow]Warning: Error extracting tone features: {e}[/yellow]")
        return {
            'spectral_centroid_hz': None,
            'spectral_rolloff_hz': None,
            'spectral_flatness': None,
            'spectral_tilt_proxy': None
        }


def calculate_spectral_tilt(mag_spec: np.ndarray, sr: int) -> Optional[float]:
    """
    Calculate spectral tilt as linear regression slope.

    Computes slope of log-frequency vs log-magnitude over 200Hz-8kHz range.

    Args:
        mag_spec: Magnitude spectrogram
        sr: Sample rate

    Returns:
        Spectral tilt slope value
    """
    try:
        # Get frequency bins
        freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)

        # Focus on 200Hz - 8kHz range
        freq_mask = (freqs >= 200) & (freqs <= 8000)

        if not np.any(freq_mask):
            return None

        # Average magnitude across time for each frequency bin
        mean_mag = np.mean(mag_spec[freq_mask, :], axis=1)

        # Convert to log scale (add small epsilon to avoid log(0))
        log_freqs = np.log10(freqs[freq_mask])
        log_mags = np.log10(mean_mag + 1e-10)

        # Linear regression to get slope
        slope, _ = np.polyfit(log_freqs, log_mags, 1)

        return float(slope)

    except Exception as e:
        console.print(f"[yellow]Warning: Error calculating spectral tilt: {e}[/yellow]")
        return None


def extract_sibilance_features(y: np.ndarray, sr: int) -> Dict[str, Optional[float]]:
    """
    Extract sibilance ratio.

    Args:
        y: Audio signal (mono, normalized)
        sr: Sample rate

    Returns:
        Dictionary with sibilance_ratio (5-10kHz / 0-5kHz energy)
    """
    try:
        # Compute STFT
        stft = librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)
        mag_spec = np.abs(stft)

        # Get frequency bins
        freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)

        # Define bands
        low_band_mask = (freqs >= 0) & (freqs < 5000)
        high_band_mask = (freqs >= 5000) & (freqs < 10000)

        # Calculate energy in each band
        low_energy = np.mean(mag_spec[low_band_mask, :])
        high_energy = np.mean(mag_spec[high_band_mask, :])

        # Calculate ratio
        if low_energy > 0:
            sibilance_ratio = float(high_energy / low_energy)
        else:
            sibilance_ratio = None

        return {
            'sibilance_ratio': sibilance_ratio
        }

    except Exception as e:
        console.print(f"[yellow]Warning: Error extracting sibilance features: {e}[/yellow]")
        return {
            'sibilance_ratio': None
        }


def extract_dynamics_features(y: np.ndarray, sr: int) -> Dict[str, Optional[float]]:
    """
    Extract dynamic range and crest factor.

    Args:
        y: Audio signal (mono, normalized)
        sr: Sample rate

    Returns:
        Dictionary with:
        - dynamic_range_db: RMS dynamic range (95th/5th percentile)
        - crest_factor_db: Crest factor (peak/RMS)
    """
    try:
        # Calculate frame-wise RMS
        rms = librosa.feature.rms(y=y, frame_length=N_FFT, hop_length=HOP_LENGTH)[0]

        # Remove zero/very low values to avoid log issues
        rms_valid = rms[rms > 1e-10]

        if len(rms_valid) == 0:
            return {
                'dynamic_range_db': None,
                'crest_factor_db': None
            }

        # Dynamic range: 95th / 5th percentile in dB
        rms_95th = np.percentile(rms_valid, 95)
        rms_5th = np.percentile(rms_valid, 5)

        if rms_5th > 0:
            dynamic_range_db = float(20 * np.log10(rms_95th / rms_5th))
        else:
            dynamic_range_db = None

        # Crest factor: peak / mean RMS in dB
        peak = np.max(np.abs(y))
        mean_rms = np.mean(rms_valid)

        if mean_rms > 0:
            crest_factor_db = float(20 * np.log10(peak / mean_rms))
        else:
            crest_factor_db = None

        return {
            'dynamic_range_db': dynamic_range_db,
            'crest_factor_db': crest_factor_db
        }

    except Exception as e:
        console.print(f"[yellow]Warning: Error extracting dynamics features: {e}[/yellow]")
        return {
            'dynamic_range_db': None,
            'crest_factor_db': None
        }


def extract_frequency_band_features(y: np.ndarray, sr: int) -> Dict[str, Optional[float]]:
    """
    Extract frequency band energy ratios.

    Args:
        y: Audio signal (mono, normalized)
        sr: Sample rate

    Returns:
        Dictionary with:
        - low_boom_ratio: 20-120Hz / total
        - body_ratio: 120-500Hz / total
        - presence_ratio: 2k-5kHz / total
    """
    try:
        # Compute STFT
        stft = librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)
        mag_spec = np.abs(stft)

        # Get frequency bins
        freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)

        # Calculate total energy
        total_energy = np.mean(mag_spec)

        if total_energy == 0:
            return {
                'low_boom_ratio': None,
                'body_ratio': None,
                'presence_ratio': None
            }

        # Define band masks
        low_boom_mask = (freqs >= 20) & (freqs < 120)
        body_mask = (freqs >= 120) & (freqs < 500)
        presence_mask = (freqs >= 2000) & (freqs < 5000)

        # Calculate band energies
        low_boom_energy = np.mean(mag_spec[low_boom_mask, :]) if np.any(low_boom_mask) else 0
        body_energy = np.mean(mag_spec[body_mask, :]) if np.any(body_mask) else 0
        presence_energy = np.mean(mag_spec[presence_mask, :]) if np.any(presence_mask) else 0

        # Calculate ratios
        low_boom_ratio = float(low_boom_energy / total_energy)
        body_ratio = float(body_energy / total_energy)
        presence_ratio = float(presence_energy / total_energy)

        return {
            'low_boom_ratio': low_boom_ratio,
            'body_ratio': body_ratio,
            'presence_ratio': presence_ratio
        }

    except Exception as e:
        console.print(f"[yellow]Warning: Error extracting frequency band features: {e}[/yellow]")
        return {
            'low_boom_ratio': None,
            'body_ratio': None,
            'presence_ratio': None
        }


def extract_all_features(y: np.ndarray, sr: int) -> Dict[str, Any]:
    """
    Extract all vocal signature features.

    Args:
        y: Audio signal (mono, normalized to [-1, 1])
        sr: Sample rate

    Returns:
        Dictionary containing all feature categories
    """
    # Check for sufficient audio length
    min_duration = 0.1  # 100ms minimum
    duration = len(y) / sr

    if duration < min_duration:
        console.print(f"[yellow]Warning: Audio is very short ({duration:.2f}s). Features may be unreliable.[/yellow]")

    # Check for silence
    rms = np.sqrt(np.mean(y ** 2))
    if rms < 1e-6:
        console.print("[yellow]Warning: Audio appears to be silent. Features may be unreliable.[/yellow]")

    # Extract all feature categories
    pitch_features = extract_pitch_features(y, sr)
    tone_features = extract_tone_features(y, sr)
    sibilance_features = extract_sibilance_features(y, sr)
    dynamics_features = extract_dynamics_features(y, sr)
    band_features = extract_frequency_band_features(y, sr)

    # Combine all features
    features = {
        'pitch': pitch_features,
        'tone': tone_features,
        'sibilance': sibilance_features,
        'dynamics': dynamics_features,
        'low_end': {
            'low_boom_ratio': band_features['low_boom_ratio'],
            'body_ratio': band_features['body_ratio']
        },
        'presence_ratio': band_features['presence_ratio']
    }

    return features
