# Vocal Fingerprint

Create repeatable vocal fingerprints from raw recordings using signal analysis.

This tool records vocals, extracts stable acoustic signatures (JSON), and stores both recordings and signatures for comparison and analysis. All processing is done offline with no web dependencies.

## Features

- **Interactive TUI Recorder**: Terminal-based recording with microphone selection, level monitoring, and customizable settings
- **Deterministic Signature Extraction**: Same audio file always produces the same signature
- **Comprehensive Feature Set**: Pitch, tone, sibilance, dynamics, and frequency band analysis
- **Batch Processing**: Extract signatures for all recordings at once
- **Human-Readable Output**: JSON signatures with optional terminal summaries
- **Offline Operation**: No internet connection required

## Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
  - [Recording Audio](#recording-audio)
  - [Extracting Signatures](#extracting-signatures)
  - [Batch Processing](#batch-processing)
- [Signature Schema](#signature-schema)
- [Recording Best Practices](#recording-best-practices)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Troubleshooting](#troubleshooting)

## Installation

### Prerequisites

- Python 3.10 or higher
- pip package manager

### System Dependencies

**Windows:**
No additional dependencies needed.

**macOS:**
```bash
brew install portaudio
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install portaudio19-dev python3-dev
```

### Python Packages

Install all required Python packages:

```bash
pip install -r requirements.txt
```

This installs:
- `numpy` - Numerical computations
- `librosa` - Audio analysis and feature extraction
- `soundfile` - Audio file I/O
- `sounddevice` - Audio recording
- `rich` - Terminal UI and formatting

### Microphone Permissions

**macOS and Linux** may require microphone permissions:
- macOS: System Preferences → Security & Privacy → Microphone
- Linux: Ensure your user is in the `audio` group

## Quick Start

### 1. Record Audio

```bash
python recorder.py
```

Follow the interactive prompts to:
- Select your microphone
- Configure sample rate (default: 48000 Hz)
- Choose mono/stereo (default: mono)
- Set recording duration (default: 20 seconds)
- Add optional take name

Recordings are saved to `recordings/` with timestamped filenames.

### 2. Extract Signature

```bash
python extract_signature.py recordings/20231214_153022.wav --print
```

This extracts acoustic features and saves a JSON signature to `signatures/`.

### 3. View Results

Signatures are JSON files containing:
- Metadata (duration, sample rate, timestamp)
- Pitch features (F0 median, range, stability)
- Tone features (spectral centroid, rolloff, flatness, tilt)
- Dynamics (dynamic range, crest factor)
- Frequency band ratios (low boom, body, presence, sibilance)

## Usage

### Recording Audio

**Basic recording:**
```bash
python recorder.py
```

**What happens:**
1. Select audio input device from list
2. Configure sample rate (44.1kHz, 48kHz, or 96kHz)
3. Choose mono or stereo (mono recommended)
4. Set recording duration (default: 20 seconds)
5. Adjust gain if needed (default: 1.0x)
6. Add optional take name
7. Countdown (3-2-1) then recording starts
8. Audio saved to `recordings/YYYYMMDD_HHMMSS_[name].wav`

**Tips:**
- See [instructions.md](instructions.md) for detailed recording guidelines
- Target peak levels of -12dB to -6dB
- Record in a quiet room with minimal echo
- Use a pop filter and position mic 6-10 inches away
- Record "dry" (no effects, EQ, or compression)

### Extracting Signatures

**Extract from single file:**
```bash
python extract_signature.py <audio_file>
```

**With options:**
```bash
python extract_signature.py recordings/take1.wav --notes "Test recording" --print
```

**Available flags:**
- `--notes "text"`: Add notes to signature metadata
- `--name "custom"`: Custom output filename (without .json)
- `--out <dir>`: Output directory (default: `signatures/`)
- `--print`: Display human-readable summary in terminal

**Examples:**
```bash
# Basic extraction
python extract_signature.py recordings/my_voice.wav

# With notes and summary
python extract_signature.py audio.mp3 --notes "Warm-up take" --print

# Custom output location
python extract_signature.py file.wav --out custom_signatures/ --name signature_v1
```

**Supported formats:** `.wav`, `.mp3`, `.flac`, `.m4a`

### Batch Processing

Process all audio files in `recordings/` at once:

```bash
python batch_extract.py
```

**Options:**
```bash
# Force re-extraction (overwrite existing signatures)
python batch_extract.py --force

# Custom input/output directories
python batch_extract.py --recordings custom_audio/ --out custom_sigs/
```

**Behavior:**
- Scans input directory for audio files
- Skips files that already have signatures (unless `--force` used)
- Shows progress bar during processing
- Displays summary: processed, skipped, errors

## Signature Schema

Each signature is a JSON file with the following structure:

### Metadata
```json
{
  "meta": {
    "created_at": "2023-12-14T15:30:22Z",
    "source_file": "20231214_153022.wav",
    "duration_sec": 20.5,
    "sample_rate": 48000,
    "notes": "Optional user notes"
  }
}
```

### Pitch Features
```json
{
  "pitch": {
    "voicing_rate": 0.85,              // Proportion of voiced frames (0-1)
    "f0_median_hz": 180.5,             // Median fundamental frequency
    "f0_range_hz_5_95": 45.2,          // Pitch range (95th - 5th percentile)
    "pitch_stability_cents": 120.3     // Stability in cents (lower = more stable)
  }
}
```

### Tone Features
```json
{
  "tone": {
    "spectral_centroid_hz": 1850.2,    // Brightness measure
    "spectral_rolloff_hz": 3200.5,     // High-frequency rolloff point
    "spectral_flatness": 0.15,         // Tonality (0=tonal, 1=noisy)
    "spectral_tilt_proxy": -0.42       // Spectral slope (200Hz-8kHz)
  }
}
```

### Sibilance
```json
{
  "sibilance": {
    "sibilance_ratio": 0.08            // High-freq energy (5-10kHz / 0-5kHz)
  }
}
```

### Dynamics
```json
{
  "dynamics": {
    "dynamic_range_db": 18.5,          // RMS range (95th/5th percentile)
    "crest_factor_db": 12.3            // Peak-to-average ratio
  }
}
```

### Frequency Bands
```json
{
  "low_end": {
    "low_boom_ratio": 0.012,           // 20-120 Hz energy ratio
    "body_ratio": 0.085                // 120-500 Hz energy ratio
  },
  "presence_ratio": 0.15               // 2-5 kHz energy ratio
}
```

All numeric values are floats. Values may be `null` if the feature cannot be computed (e.g., no voiced frames detected).

See [src/signature_schema.py](src/signature_schema.py) for the complete schema definition and field descriptions.

## Recording Best Practices

For consistent, reliable signatures:

### Essential Guidelines
1. **Same microphone and position** for all comparison recordings
2. **Quiet environment** - turn off fans, AC, close windows
3. **6-10 inches from microphone** - consistent distance
4. **Use a pop filter** or angle mic off-axis
5. **Target -12dB to -6dB peak levels** - avoid clipping
6. **Record dry** - no effects, EQ, compression, or processing
7. **Minimum 15 seconds** of vocal content (20-25 seconds recommended)

### Recommended Content

**Spoken (15-20s):**
```
The quick brown fox jumps over the lazy dog.
Peter Piper picked a peck of pickled peppers.
She sells seashells by the seashore.
How much wood would a woodchuck chuck if a woodchuck could chuck wood?
```

**Sung (10-15s):**
```
Do - Re - Mi - Fa - Sol - La - Ti - Do - Ti - La - Sol - Fa - Mi - Re - Do
```

See [instructions.md](instructions.md) for comprehensive recording guidelines.

## Project Structure

```
vocal-fingerprint/
├── README.md                    # This file
├── instructions.md              # Recording best practices
├── requirements.txt             # Python dependencies
├── recorder.py                  # TUI audio recorder
├── extract_signature.py         # Single file signature extractor
├── batch_extract.py            # Batch signature processor
├── recordings/                 # Recorded audio files (created)
├── signatures/                 # Extracted JSON signatures (created)
└── src/
    ├── __init__.py             # Package initialization
    ├── audio_io.py             # Audio loading/saving
    ├── features.py             # Feature extraction (DSP)
    ├── signature_schema.py     # JSON schema definition
    └── utils.py                # Helper functions
```

## Requirements

- **Python:** 3.10+
- **numpy:** ≥1.24.0
- **librosa:** ≥0.10.0
- **soundfile:** ≥0.12.0
- **sounddevice:** ≥0.4.6
- **rich:** ≥13.0.0

## Troubleshooting

### Recording Issues

**"No input devices found"**
- Check microphone is connected and recognized by OS
- On Linux: ensure user is in `audio` group
- On macOS: grant microphone permissions in System Preferences

**"Permission denied" or mic access error**
- Grant microphone permissions (macOS/Linux)
- Run as user with audio device access (Linux)

**Recording is silent or very quiet**
- Check microphone is not muted
- Increase gain in recorder settings
- Move closer to microphone (6-10 inches)
- Test microphone in another app to verify it works

**Clipping (distorted audio)**
- Reduce gain in recorder settings
- Move farther from microphone
- Lower vocal volume/intensity

### Extraction Issues

**"Unsupported audio format"**
- Supported formats: `.wav`, `.mp3`, `.flac`, `.m4a`
- Convert other formats to WAV using audio software

**"Audio file is empty" or very short**
- Ensure file is not corrupted
- Minimum duration: 0.1 seconds (100ms)
- Recommended: 15+ seconds for reliable features

**Features are `null` in JSON**
- Short audio: may not have enough data for some features
- Silent audio: no pitch detected (all nulls for pitch features)
- This is normal - the tool doesn't fail, it returns `null` for unavailable features

### Installation Issues

**"Could not find PortAudio" (Linux/macOS)**
- Install PortAudio system package (see [Installation](#installation))

**Import errors**
- Ensure all packages installed: `pip install -r requirements.txt`
- Check Python version: `python --version` (must be 3.10+)

**Module not found errors**
- Run scripts from the project root directory
- Ensure `src/` directory exists with all modules

## Workflow Example

Complete workflow from recording to analysis:

```bash
# 1. Record your voice
python recorder.py
# Follow prompts, save as e.g., recordings/20231214_153022_baseline.wav

# 2. Extract signature with summary
python extract_signature.py recordings/20231214_153022_baseline.wav --print
# Signature saved to: signatures/20231214_153022_baseline.json

# 3. Record more takes
python recorder.py
# Save as recordings/20231214_154530_take2.wav

# 4. Batch extract all recordings
python batch_extract.py
# Processes all files in recordings/, saves to signatures/

# 5. Compare signatures
# Use your own tools to compare JSON files
# or write custom analysis scripts using the signature data
```

## Technical Details

### Feature Extraction Algorithms

- **Pitch:** YIN algorithm (librosa.yin) with 60-600 Hz range
- **STFT:** 4096-point FFT, 512-sample hop
- **Spectral features:** Librosa spectral functions
- **Spectral tilt:** Linear regression of log-freq vs log-mag (200Hz-8kHz)
- **Band ratios:** Mean magnitude per band / total mean magnitude

### Determinism

Signatures are deterministic - the same audio file will always produce the same signature JSON (barring librosa/numpy updates). This makes signatures suitable for:
- Comparing recordings across sessions
- Tracking vocal changes over time
- Voice verification/identification (with additional ML)

### Offline Operation

All processing is local:
- No API calls
- No internet connection required
- No data uploaded or shared
- Complete privacy

## License

This project is provided as-is for educational and personal use.

## Contributing

This is a standalone tool. For issues or suggestions, please open an issue in the repository.

## Acknowledgments

Built with:
- [librosa](https://librosa.org/) - Audio analysis
- [sounddevice](https://python-sounddevice.readthedocs.io/) - Audio I/O
- [Rich](https://rich.readthedocs.io/) - Terminal UI
