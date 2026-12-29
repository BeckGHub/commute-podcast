"""Synthesize MP3 audio with edge-tts."""

from __future__ import annotations

import asyncio
from pathlib import Path

import edge_tts


async def synthesize_async(text: str, output_path: Path | str, voice: str, rate: str) -> Path:
    if not text or not text.strip():
        raise ValueError("Cannot synthesize an empty script")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text.strip(), voice=voice, rate=rate)
    await communicate.save(str(destination))
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"edge-tts did not write audio to {destination}")
    return destination


def synthesize(text: str, output_path: Path | str, voice: str, rate: str) -> Path:
    return asyncio.run(synthesize_async(text, output_path, voice, rate))
