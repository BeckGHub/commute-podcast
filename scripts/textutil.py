"""Parse episode metadata and clean spoken scripts for TTS."""

from __future__ import annotations

import re
from html import unescape
from urllib.parse import urlparse

METADATA_LINE = re.compile(
    r"^(?:(voice|rate|title)\s*:\s*(.+?)|(source_url|source)\s*:\s*(.*?))\s*$",
    re.IGNORECASE,
)

FENCED_CODE = re.compile(r"```[\w+-]*\n?(.*?)```", re.DOTALL)
INLINE_CODE = re.compile(r"`([^`]+)`")
IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]+\)")
LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+", re.MULTILINE)
BLOCKQUOTE = re.compile(r"^\s{0,3}>\s?", re.MULTILINE)
UNORDERED_LIST = re.compile(r"^\s*[-*+]\s+", re.MULTILINE)
ORDERED_LIST = re.compile(r"^\s*\d+[.)]\s+", re.MULTILINE)
HORIZONTAL_RULE = re.compile(r"^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$", re.MULTILINE)
BOLD_ITALIC = re.compile(r"(\*\*\*|___)(.+?)\1")
BOLD = re.compile(r"(\*\*|__)(.+?)\1")
ITALIC = re.compile(r"(?<!\w)(\*|_)([^*_]+?)\1(?!\w)")
STRIKE = re.compile(r"~~(.+?)~~")
HTML_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
MULTI_BLANK = re.compile(r"\n{3,}")
MULTI_SPACE = re.compile(r"[ \t]{2,}")


def normalize_source_url(value: str | None) -> str | None:
    """Return a stripped http(s) URL, or None for empty/invalid values."""
    text = (value or "").strip()
    if not text:
        return None
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return text


def parse_leading_metadata(body: str) -> tuple[dict[str, str], str]:
    """Extract optional leading `voice:` / `rate:` / `title:` / `source_url:` lines.

    Metadata must appear at the top of the body. Blank lines before or
    between metadata lines are ignored. Parsing stops at the first
    non-metadata, non-empty line. `source:` is accepted as an alias for
    `source_url:`. Invalid or empty source URLs are ignored.
    """
    text = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    metadata: dict[str, str] = {}
    index = 0

    while index < len(lines) and not lines[index].strip():
        index += 1

    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped:
            lookahead = index + 1
            while lookahead < len(lines) and not lines[lookahead].strip():
                lookahead += 1
            if lookahead < len(lines) and METADATA_LINE.match(lines[lookahead].strip()):
                index = lookahead
                continue
            break
        match = METADATA_LINE.match(stripped)
        if not match:
            break
        key = (match.group(1) or match.group(3) or "").lower()
        value = (match.group(2) if match.group(1) else match.group(4) or "").strip()
        if key in {"source_url", "source"}:
            normalized = normalize_source_url(value)
            if normalized and "source_url" not in metadata:
                metadata["source_url"] = normalized
        elif value:
            metadata[key] = value
        index += 1

    script = "\n".join(lines[index:]).strip()
    return metadata, script


def clean_script(text: str) -> str:
    """Remove accidental Markdown so TTS reads the spoken script smoothly."""
    if not text:
        return ""

    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = FENCED_CODE.sub(lambda m: m.group(1).strip(), cleaned)
    cleaned = IMAGE.sub(lambda m: m.group(1), cleaned)
    cleaned = LINK.sub(lambda m: m.group(1), cleaned)
    cleaned = INLINE_CODE.sub(lambda m: m.group(1), cleaned)
    cleaned = HTML_TAG.sub("", cleaned)
    cleaned = unescape(cleaned)
    cleaned = HEADING.sub("", cleaned)
    cleaned = BLOCKQUOTE.sub("", cleaned)
    cleaned = HORIZONTAL_RULE.sub("", cleaned)
    cleaned = UNORDERED_LIST.sub("", cleaned)
    cleaned = ORDERED_LIST.sub("", cleaned)
    cleaned = STRIKE.sub(lambda m: m.group(1), cleaned)
    cleaned = BOLD_ITALIC.sub(lambda m: m.group(2), cleaned)
    cleaned = BOLD.sub(lambda m: m.group(2), cleaned)
    cleaned = ITALIC.sub(lambda m: m.group(2), cleaned)
    cleaned = cleaned.replace("\\*", "*").replace("\\_", "_").replace("\\`", "`")
    cleaned = MULTI_SPACE.sub(" ", cleaned)
    cleaned = "\n".join(line.strip() for line in cleaned.split("\n"))
    cleaned = MULTI_BLANK.sub("\n\n", cleaned)
    return cleaned.strip()


def prepare_script(body: str) -> tuple[dict[str, str], str]:
    metadata, script = parse_leading_metadata(body)
    return metadata, clean_script(script)


def slugify(title: str, fallback: str = "episode") -> str:
    ascii_slug = re.sub(r"[^a-zA-Z0-9]+", "-", title or "").strip("-").lower()
    ascii_slug = re.sub(r"-{2,}", "-", ascii_slug)
    if ascii_slug:
        return ascii_slug[:40].strip("-") or fallback
    return fallback


def excerpt(text: str, limit: int = 280) -> str:
    compact = re.sub(r"\s+", " ", text or "").strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"
