#!/usr/bin/env python3
"""Regenerate docs/feed.xml, docs/index.html, and docs/cover.png from stored metadata."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.config import load_config
from scripts.cover import generate_cover
from scripts.episodes import backfill_episode_numbers, load_episodes, save_episodes
from scripts.feed import write_feed
from scripts.site import write_index


def build_site(
    *,
    config_path: Path | None = None,
    episodes_path: Path | None = None,
    docs_dir: Path | None = None,
    regenerate_cover: bool = False,
) -> None:
    config = load_config(config_path)
    store = load_episodes(episodes_path)
    docs = docs_dir or (ROOT / "docs")
    docs.mkdir(parents=True, exist_ok=True)

    episodes_file = episodes_path or (ROOT / "data" / "episodes.json")
    numbered = backfill_episode_numbers(store)
    if numbered or not episodes_file.exists():
        save_episodes(store, episodes_file)

    cover_path = docs / str(config.get("cover_filename") or "cover.png")
    if regenerate_cover or not cover_path.exists():
        generate_cover(
            cover_path,
            title=str(config.get("title") or "Commute Podcast"),
            subtitle=str(config.get("subtitle") or "把通勤时间变成输入时间"),
            author=str(config.get("author") or "Beck"),
        )

    write_feed(
        config,
        store,
        docs / str(config.get("feed_filename") or "feed.xml"),
        cover_path=cover_path,
    )
    write_index(config, store, docs / "index.html", cover_path=cover_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild the podcast site and RSS feed")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--episodes", type=Path, default=None)
    parser.add_argument("--docs", type=Path, default=None)
    parser.add_argument("--cover", action="store_true", help="Regenerate cover.png")
    args = parser.parse_args()
    build_site(
        config_path=args.config,
        episodes_path=args.episodes,
        docs_dir=args.docs,
        regenerate_cover=args.cover,
    )


if __name__ == "__main__":
    main()
