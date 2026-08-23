"""Audio inspection and trimming helpers for single WAV files."""

from __future__ import annotations

from pathlib import Path
import wave

from settings import SILENCE_PEAK_THRESHOLD


def wav_peak(path: str | Path) -> float:
    """Return normalized peak amplitude for 16-bit PCM WAV, or 0 for unreadable/silent files."""
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getsampwidth() != 2:
                return 0.0
            raw = wav.readframes(wav.getnframes())
    except (wave.Error, OSError, EOFError):
        return 0.0
    if not raw:
        return 0.0
    import array

    samples = array.array("h")
    samples.frombytes(raw)
    if not samples:
        return 0.0
    return max(abs(sample) for sample in samples) / 32768.0


def is_unvoiced(path: str | Path) -> bool:
    """Treat very quiet or unreadable WAV files as not uttered."""
    return wav_peak(path) < SILENCE_PEAK_THRESHOLD


def write_trimmed_wav(source: str | Path, destination: str | Path, left_blank_ms: float, right_blank_ms: float) -> bool:
    """Write a WAV excluding configured left and right blank ranges.

    Returns ``True`` when a trimmed file was written. If the settings would
    remove the whole sound or the file cannot be processed, ``False`` is
    returned so callers can fall back to playing the original file.
    """
    try:
        with wave.open(str(source), "rb") as src:
            params = src.getparams()
            frame_rate = src.getframerate()
            frame_count = src.getnframes()
            start_frame = _ms_to_frame(left_blank_ms, frame_rate)
            if right_blank_ms > 0:
                end_frame = start_frame + _ms_to_frame(right_blank_ms, frame_rate)
            elif right_blank_ms < 0:
                end_frame = frame_count - _ms_to_frame(abs(right_blank_ms), frame_rate)
            else:
                end_frame = frame_count
            start_frame = min(max(start_frame, 0), frame_count)
            end_frame = min(max(end_frame, 0), frame_count)
            if end_frame <= start_frame:
                return False
            src.setpos(start_frame)
            frames = src.readframes(end_frame - start_frame)
    except (wave.Error, OSError, EOFError):
        return False

    try:
        with wave.open(str(destination), "wb") as dst:
            dst.setparams(params)
            dst.writeframes(frames)
    except (wave.Error, OSError):
        return False
    return True


def _ms_to_frame(milliseconds: float, frame_rate: int) -> int:
    return int(max(milliseconds, 0.0) * frame_rate / 1000.0)
