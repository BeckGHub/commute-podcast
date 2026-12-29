"""Maintain the structured episode metadata store."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.textutil import normalize_source_url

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


def coerce_episode_number(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 1 else None


def max_episode_number(store: dict[str, Any]) -> int:
    numbers = [
        number
        for number in (coerce_episode_number(episode.get("episode_number")) for episode in store.get("episodes", []))
        if number is not None
    ]
    return max(numbers, default=0)


def next_episode_number(store: dict[str, Any]) -> int:
    return max_episode_number(store) + 1


def backfill_episode_numbers(store: dict[str, Any]) -> bool:
    """Assign sequential episode_number values to legacy records that lack them.

    When every episode is missing a number, records are numbered 1..N by pub_date.
    When only some records are missing a number, existing numbers are kept and the
    remaining records receive the next unused integers in pub_date order.
    """
    episodes = list(store.get("episodes", []))
    changed = False
    for episode in episodes:
        number = coerce_episode_number(episode.get("episode_number"))
        if number is not None and episode.get("episode_number") != number:
            episode["episode_number"] = number
            changed = True

    missing = [episode for episode in episodes if coerce_episode_number(episode.get("episode_number")) is None]
    if not missing:
        return changed

    if len(missing) == len(episodes):
        for index, episode in enumerate(sorted(episodes, key=episode_sort_key), start=1):
            episode["episode_number"] = index
        return True

    next_number = max_episode_number(store) + 1
    for episode in sorted(missing, key=episode_sort_key):
        episode["episode_number"] = next_number
        next_number += 1
    return True


def chronological_episode_index(store: dict[str, Any], episode: dict[str, Any]) -> int:
    ordered = sorted_episodes(store, newest_first=False)
    target_id = str(episode.get("id") or "")
    target_guid = str(episode.get("guid") or "")
    for index, item in enumerate(ordered, start=1):
        if item is episode:
            return index
        if target_id and str(item.get("id") or "") == target_id:
            return index
        if target_guid and str(item.get("guid") or "") == target_guid:
            return index
    return max(len(ordered), 1)


def resolve_episode_number(episode: dict[str, Any], store: dict[str, Any] | None = None) -> int:
    number = coerce_episode_number(episode.get("episode_number"))
    if number is not None:
        return number
    if store is not None:
        return chronological_episode_index(store, episode)
    return 1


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

    backfill_episode_numbers(store)

    normalized = dict(episode)
    normalized["file_size"] = int(normalized["file_size"])
    if "duration_seconds" in normalized and normalized["duration_seconds"] is not None:
        normalized["duration_seconds"] = int(normalized["duration_seconds"])
    if "issue_number" in normalized and normalized["issue_number"] is not None:
        normalized["issue_number"] = int(normalized["issue_number"])

    incoming_source_url = normalize_source_url(normalized.get("source_url"))
    if incoming_source_url:
        normalized["source_url"] = incoming_source_url
    else:
        normalized.pop("source_url", None)

    incoming_number = coerce_episode_number(normalized.get("episode_number"))
    index = find_episode_index(store, str(normalized["id"]))
    episodes = list(store.get("episodes", []))
    if index is None:
        normalized["episode_number"] = incoming_number if incoming_number is not None else next_episode_number(store)
        episodes.append(normalized)
    else:
        existing = episodes[index]
        existing_number = coerce_episode_number(existing.get("episode_number"))
        if existing_number is not None:
            normalized["episode_number"] = existing_number
        elif incoming_number is not None:
            normalized["episode_number"] = incoming_number
        else:
            normalized["episode_number"] = next_episode_number(store)
        if "source_url" not in normalized:
            existing_source_url = normalize_source_url(existing.get("source_url"))
            if existing_source_url:
                normalized["source_url"] = existing_source_url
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
    episode_number: int | None = None,
    source_url: str | None = None,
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
    if episode_number is not None:
        record["episode_number"] = int(episode_number)
    normalized_source_url = normalize_source_url(source_url)
    if normalized_source_url:
        record["source_url"] = normalized_source_url
    if voice:
        record["voice"] = voice
    if rate:
        record["rate"] = rate
    return record
