"""Maintain the structured episode metadata store."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EPISODES_PATH = ROOT / "data" / "episodes.json"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def empty_store() -> dict[str, Any]:
    return {"episodes": []}


def load_episodes(path: Path | str | None = None) -> dict[str, Any]:
    episodes_path = Path(path) if path else DEFAULT_EPISODES_PATH
    if not episodes_path.exists():
        return empty_store()
    with episodes_path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        data = {"episodes": data}
    if not isinstance(data, dict):
        raise ValueError(f"episodes.json must be an object or list: {episodes_path}")
    episodes = data.get("episodes", [])
    if not isinstance(episodes, list):
        raise ValueError("episodes.json field 'episodes' must be a list")
    data["episodes"] = episodes
    return data


def save_episodes(store: dict[str, Any], path: Path | str | None = None) -> Path:
    episodes_path = Path(path) if path else DEFAULT_EPISODES_PATH
    episodes_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"episodes": list(store.get("episodes", []))}
    with episodes_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return episodes_path


def episode_sort_key(episode: dict[str, Any]) -> str:
    return str(episode.get("pub_date") or "")


def sorted_episodes(store: dict[str, Any], newest_first: bool = True) -> list[dict[str, Any]]:
    episodes = list(store.get("episodes", []))
    episodes.sort(key=episode_sort_key, reverse=newest_first)
    return episodes


def find_episode_index(store: dict[str, Any], episode_id: str) -> int | None:
    for index, episode in enumerate(store.get("episodes", [])):
        if str(episode.get("id")) == str(episode_id) or str(episode.get("guid")) == str(episode_id):
            return index
    return None


def upsert_episode(store: dict[str, Any], episode: dict[str, Any]) -> dict[str, Any]:
    required = ("id", "title", "audio_url", "file_size", "duration", "guid", "pub_date")
    missing = [field for field in required if episode.get(field) in (None, "")]
    if missing:
        raise ValueError(f"Episode is missing required fields: {', '.join(missing)}")

    normalized = dict(episode)
    normalized["file_size"] = int(normalized["file_size"])
    if "duration_seconds" in normalized and normalized["duration_seconds"] is not None:
        normalized["duration_seconds"] = int(normalized["duration_seconds"])

    index = find_episode_index(store, str(normalized["id"]))
    episodes = list(store.get("episodes", []))
    if index is None:
        episodes.append(normalized)
    else:
        episodes[index] = normalized
    store["episodes"] = episodes
    return store


def build_episode_record(
    *,
    episode_id: str,
    title: str,
    description: str,
    audio_url: str,
    file_size: int,
    duration: str,
    duration_seconds: int,
    guid: str | None = None,
    pub_date: str | None = None,
    issue_number: int | None = None,
    voice: str | None = None,
    rate: str | None = None,
    release_tag: str | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": episode_id,
        "title": title,
        "description": description,
        "audio_url": audio_url,
        "file_size": int(file_size),
        "duration": duration,
        "duration_seconds": int(duration_seconds),
        "guid": guid or episode_id,
        "pub_date": pub_date or utc_now_iso(),
        "release_tag": release_tag or episode_id,
    }
    if issue_number is not None:
        record["issue_number"] = int(issue_number)
    if voice:
        record["voice"] = voice
    if rate:
        record["rate"] = rate
    return record
