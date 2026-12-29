"""Load podcast configuration and resolve voice/rate overrides."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = ROOT / "podcast_config.json"

FALLBACK_CONFIG: dict[str, Any] = {
    "title": "Commute Podcast",
    "subtitle": "把通勤时间变成输入时间",
    "description": "Beck 的个人中文通勤播客。",
    "author": "Beck",
    "email": "",
    "language": "zh-cn",
    "category": "Technology",
    "explicit": False,
    "base_url": "https://beckghub.github.io/commute-podcast",
    "default_voice": "zh-CN-YunxiNeural",
    "default_rate": "+5%",
    "cover_filename": "cover.png",
    "feed_filename": "feed.xml",
}


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    data = dict(FALLBACK_CONFIG)
    if config_path.exists():
        with config_path.open(encoding="utf-8") as fh:
            loaded = json.load(fh)
        if not isinstance(loaded, dict):
            raise ValueError(f"Config file must contain a JSON object: {config_path}")
        data.update(loaded)
    data["base_url"] = str(data["base_url"]).rstrip("/")
    return data


def resolve_voice_and_rate(
    config: dict[str, Any],
    *,
    metadata: dict[str, str] | None = None,
    cli_voice: str | None = None,
    cli_rate: str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Resolve voice and rate.

    Priority (highest first):
    1. CLI / workflow_dispatch inputs
    2. Leading metadata lines in the script
    3. Repository variables PODCAST_VOICE / PODCAST_RATE
    4. podcast_config.json defaults
    """
    env = env if env is not None else os.environ
    metadata = metadata or {}

    voice = str(config.get("default_voice") or FALLBACK_CONFIG["default_voice"])
    rate = str(config.get("default_rate") or FALLBACK_CONFIG["default_rate"])

    env_voice = (env.get("PODCAST_VOICE") or "").strip()
    env_rate = (env.get("PODCAST_RATE") or "").strip()
    if env_voice:
        voice = env_voice
    if env_rate:
        rate = env_rate

    meta_voice = (metadata.get("voice") or "").strip()
    meta_rate = (metadata.get("rate") or "").strip()
    if meta_voice:
        voice = meta_voice
    if meta_rate:
        rate = meta_rate

    if cli_voice and cli_voice.strip():
        voice = cli_voice.strip()
    if cli_rate and cli_rate.strip():
        rate = cli_rate.strip()

    return voice, rate


def feed_url(config: dict[str, Any]) -> str:
    return f"{config['base_url']}/{config.get('feed_filename', 'feed.xml')}"


def default_cover_path(config: dict[str, Any]) -> Path:
    filename = str(config.get("cover_filename") or "cover.png")
    return ROOT / "docs" / filename


def cover_content_hash(cover_path: Path | str | None) -> str | None:
    """Return the first 8 hex chars of the cover file's SHA-256, or None if missing."""
    if cover_path is None:
        return None
    path = Path(cover_path)
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def _resolved_cover_path(config: dict[str, Any], cover_path: Path | str | None) -> Path:
    if cover_path is not None:
        return Path(cover_path)
    return default_cover_path(config)


def cover_url(config: dict[str, Any], cover_path: Path | str | None = None) -> str:
    filename = str(config.get("cover_filename") or "cover.png")
    url = f"{config['base_url']}/{filename}"
    digest = cover_content_hash(_resolved_cover_path(config, cover_path))
    if digest:
        return f"{url}?v={digest}"
    return url


def cover_src(config: dict[str, Any], cover_path: Path | str | None = None) -> str:
    """Relative cover path for the homepage, with ?v=<hash8> when the file exists."""
    filename = str(config.get("cover_filename") or "cover.png")
    digest = cover_content_hash(_resolved_cover_path(config, cover_path))
    if digest:
        return f"{filename}?v={digest}"
    return filename


def site_url(config: dict[str, Any]) -> str:
    return f"{config['base_url']}/"
