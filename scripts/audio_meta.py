"""Measure MP3 duration and file size with mutagen."""

from __future__ import annotations

from pathlib import Path

from mutagen.mp3 import MP3


def format_duration(seconds: float) -> str:
    total = max(0, int(round(float(seconds))))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def measure_mp3(path: Path | str) -> dict[str, int | float | str]:
    mp3_path = Path(path)
    if not mp3_path.is_file():
        raise FileNotFoundError(f"MP3 file not found: {mp3_path}")

    audio = MP3(mp3_path)
    duration_seconds = float(audio.info.length)
    size_bytes = mp3_path.stat().st_size
    rounded_seconds = int(round(duration_seconds))
    return {
        "duration_seconds": rounded_seconds,
        "duration_seconds_exact": duration_seconds,
        "duration": format_duration(duration_seconds),
        "file_size": size_bytes,
    }
