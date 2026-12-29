"""Generate a Podcast RSS 2.0 feed."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from scripts.config import cover_url, feed_url, site_url
from scripts.episodes import resolve_episode_number, sorted_episodes
from scripts.textutil import normalize_source_url

ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
ATOM_NS = "http://www.w3.org/2005/Atom"
CONTENT_NS = "http://purl.org/rss/1.0/modules/content/"

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FEED_PATH = ROOT / "docs" / "feed.xml"


def parse_pub_date(value: str) -> datetime:
    text = (value or "").strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        parsed = datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def rfc822(value: str | datetime) -> str:
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return format_datetime(dt.astimezone(timezone.utc))
    return format_datetime(parse_pub_date(value))


def _itunes(tag: str) -> str:
    return f"{{{ITUNES_NS}}}{tag}"


def with_source_link(description: str, source_url: str | None) -> str:
    text = description or ""
    if not source_url:
        return text
    marker = f"原文链接：{source_url}"
    if marker in text or source_url in text:
        return text
    if text.strip():
        return f"{text.rstrip()}\n\n{marker}"
    return marker


def _atom(tag: str) -> str:
    return f"{{{ATOM_NS}}}{tag}"


def build_feed_xml(
    config: dict[str, Any],
    store: dict[str, Any],
    cover_path: Path | str | None = None,
) -> str:
    ET.register_namespace("itunes", ITUNES_NS)
    ET.register_namespace("atom", ATOM_NS)
    ET.register_namespace("content", CONTENT_NS)

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")

    title = str(config.get("title") or "Commute Podcast")
    description = str(config.get("description") or "").strip() or title
    author = str(config.get("author") or "Beck")
    language = str(config.get("language") or "zh-cn")
    category = str(config.get("category") or "Technology")
    explicit = "true" if config.get("explicit") else "false"
    homepage = site_url(config)
    rss_url = feed_url(config)
    image_url = cover_url(config, cover_path=cover_path)

    ET.SubElement(channel, "title").text = title
    ET.SubElement(channel, "link").text = homepage
    ET.SubElement(channel, "description").text = description
    ET.SubElement(channel, "language").text = language
    ET.SubElement(channel, "copyright").text = f"© {author}"
    ET.SubElement(channel, "lastBuildDate").text = rfc822(datetime.now(timezone.utc))
    ET.SubElement(channel, "generator").text = "commute-podcast"
    ET.SubElement(
        channel,
        _atom("link"),
        {"href": rss_url, "rel": "self", "type": "application/rss+xml"},
    )

    ET.SubElement(channel, _itunes("author")).text = author
    ET.SubElement(channel, _itunes("summary")).text = description
    ET.SubElement(channel, _itunes("subtitle")).text = str(config.get("subtitle") or description)
    ET.SubElement(channel, _itunes("explicit")).text = explicit
    ET.SubElement(channel, _itunes("type")).text = "episodic"
    ET.SubElement(channel, _itunes("category"), {"text": category})
    ET.SubElement(channel, _itunes("image"), {"href": image_url})

    owner = ET.SubElement(channel, _itunes("owner"))
    ET.SubElement(owner, _itunes("name")).text = author
    email = str(config.get("email") or "").strip()
    if email:
        ET.SubElement(owner, _itunes("email")).text = email

    image = ET.SubElement(channel, "image")
    ET.SubElement(image, "url").text = image_url
    ET.SubElement(image, "title").text = title
    ET.SubElement(image, "link").text = homepage

    for episode in sorted_episodes(store, newest_first=True):
        item = ET.SubElement(channel, "item")
        episode_title = str(episode.get("title") or "未命名节目")
        source_url = normalize_source_url(episode.get("source_url"))
        episode_description = with_source_link(str(episode.get("description") or episode_title), source_url)
        audio_url = str(episode["audio_url"])
        file_size = str(int(episode["file_size"]))
        guid = str(episode.get("guid") or episode.get("id"))
        duration = str(episode.get("duration") or "00:00:00")
        item_link = source_url or homepage

        ET.SubElement(item, "title").text = episode_title
        ET.SubElement(item, "description").text = episode_description
        ET.SubElement(item, "link").text = item_link
        ET.SubElement(
            item,
            "enclosure",
            {"url": audio_url, "length": file_size, "type": "audio/mpeg"},
        )
        guid_el = ET.SubElement(item, "guid", {"isPermaLink": "false"})
        guid_el.text = guid
        ET.SubElement(item, "pubDate").text = rfc822(str(episode.get("pub_date") or ""))
        ET.SubElement(item, _itunes("author")).text = author
        ET.SubElement(item, _itunes("summary")).text = episode_description
        ET.SubElement(item, _itunes("explicit")).text = explicit
        ET.SubElement(item, _itunes("duration")).text = duration
        ET.SubElement(item, _itunes("image"), {"href": image_url})
        ET.SubElement(item, _itunes("episode")).text = str(resolve_episode_number(episode, store))

    ET.indent(rss, space="  ")
    xml_body = ET.tostring(rss, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_body + "\n"


def write_feed(
    config: dict[str, Any],
    store: dict[str, Any],
    path: Path | str | None = None,
    cover_path: Path | str | None = None,
) -> Path:
    feed_path = Path(path) if path else DEFAULT_FEED_PATH
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    feed_path.write_text(
        build_feed_xml(config, store, cover_path=cover_path),
        encoding="utf-8",
    )
    return feed_path
