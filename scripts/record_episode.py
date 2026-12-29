#!/usr/bin/env python3
"""Record a published episode and rebuild the RSS feed and homepage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_site import build_site
from scripts.config import load_config
from scripts.episodes import (
    backfill_episode_numbers,
    build_episode_record,
    find_episode_index,
    load_episodes,
    save_episodes,
    upsert_episode,
    utc_now_iso,
)


def record_episode(
    result: dict,
    audio_url: str,
    *,
    episodes_path: Path | None = None,
    config_path: Path | None = None,
    docs_dir: Path | None = None,
) -> dict:
    store = load_episodes(episodes_path)
    backfill_episode_numbers(store)
    record = build_episode_record(
        episode_id=str(result["id"]),
        title=str(result["title"]),
        description=str(result.get("description") or result.get("script") or result["title"]),
        audio_url=audio_url,
        file_size=int(result["file_size"]),
        duration=str(result["duration"]),
        duration_seconds=int(result["duration_seconds"]),
        guid=str(result.get("guid") or result["id"]),
        pub_date=str(result.get("pub_date") or utc_now_iso()),
        issue_number=result.get("issue_number"),
        episode_number=result.get("episode_number"),
        source_url=result.get("source_url"),
        voice=result.get("voice"),
        rate=result.get("rate"),
        release_tag=result.get("release_tag"),
    )
    upsert_episode(store, record)
    save_episodes(store, episodes_path)
    index = find_episode_index(store, str(record["id"]))
    if index is not None:
        record = store["episodes"][index]
    build_site(
        config_path=config_path,
        episodes_path=episodes_path,
        docs_dir=docs_dir,
        regenerate_cover=False,
    )
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Record episode metadata and rebuild the site")
    parser.add_argument("--result-json", type=Path, required=True)
    parser.add_argument("--audio-url", required=True)
    parser.add_argument("--episodes", type=Path, default=None)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--docs", type=Path, default=None)
    args = parser.parse_args()

    result = json.loads(args.result_json.read_text(encoding="utf-8"))
    record = record_episode(
        result,
        args.audio_url,
        episodes_path=args.episodes,
        config_path=args.config,
        docs_dir=args.docs,
    )
    config = load_config(args.config)
    print(json.dumps({"id": record["id"], "audio_url": record["audio_url"], "feed": f"{config['base_url']}/feed.xml"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
