#!/usr/bin/env python3
"""Synthesize one episode MP3 and write measurement metadata."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.audio_meta import measure_mp3
from scripts.config import load_config, resolve_voice_and_rate
from scripts.textutil import excerpt, normalize_source_url, prepare_script, slugify
from scripts.tts import synthesize


def release_tag(issue_number: int | None, title: str, now: datetime | None = None) -> str:
    if issue_number is not None:
        return f"ep-{int(issue_number)}"
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%d")
    slug = slugify(title)
    if slug == "episode":
        slug = (now or datetime.now(timezone.utc)).strftime("%H%M%S")
    return f"ep-{stamp}-{slug}"


def publish_episode(
    *,
    title: str,
    script_body: str,
    output_mp3: Path,
    issue_number: int | None = None,
    cli_voice: str | None = None,
    cli_rate: str | None = None,
    cli_source_url: str | None = None,
    config_path: Path | None = None,
) -> dict:
    config = load_config(config_path)
    metadata, cleaned = prepare_script(script_body)
    resolved_title = (metadata.get("title") or title or "").strip() or "未命名节目"
    if not cleaned:
        raise ValueError("脚本为空：请在 Issue 正文或 workflow_dispatch 的 script 中提供口播稿。")

    voice, rate = resolve_voice_and_rate(
        config,
        metadata=metadata,
        cli_voice=cli_voice,
        cli_rate=cli_rate,
    )
    source_url = normalize_source_url(cli_source_url) or normalize_source_url(metadata.get("source_url"))
    synthesize(cleaned, output_mp3, voice=voice, rate=rate)
    audio = measure_mp3(output_mp3)
    tag = release_tag(issue_number, resolved_title)
    filename = f"{tag}.mp3"
    episode_id = tag
    result = {
        "id": episode_id,
        "title": resolved_title,
        "description": cleaned,
        "summary": excerpt(cleaned),
        "script": cleaned,
        "voice": voice,
        "rate": rate,
        "issue_number": issue_number,
        "release_tag": tag,
        "filename": filename,
        "mp3_path": str(output_mp3),
        "duration": audio["duration"],
        "duration_seconds": audio["duration_seconds"],
        "file_size": audio["file_size"],
        "guid": f"commute-podcast-{episode_id}",
    }
    if source_url:
        result["source_url"] = source_url
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize a commute podcast episode")
    parser.add_argument("--title", default=os.environ.get("EPISODE_TITLE", ""))
    parser.add_argument("--script-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--result-json", type=Path, required=True)
    parser.add_argument("--issue-number", type=int, default=None)
    parser.add_argument("--voice", default=os.environ.get("EPISODE_VOICE") or None)
    parser.add_argument("--rate", default=os.environ.get("EPISODE_RATE") or None)
    parser.add_argument("--source-url", default=os.environ.get("EPISODE_SOURCE_URL") or None)
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args()

    script_body = args.script_file.read_text(encoding="utf-8")
    result = publish_episode(
        title=args.title,
        script_body=script_body,
        output_mp3=args.output,
        issue_number=args.issue_number,
        cli_voice=args.voice,
        cli_rate=args.rate,
        cli_source_url=args.source_url,
        config_path=args.config,
    )
    args.result_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    printable = {k: result[k] for k in ("title", "release_tag", "filename", "duration", "file_size", "voice", "rate")}
    if result.get("source_url"):
        printable["source_url"] = result["source_url"]
    print(json.dumps(printable, ensure_ascii=False))


if __name__ == "__main__":
    main()
