"""Generate the GitHub Pages episode listing."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

from scripts.config import cover_src, feed_url, site_url
from scripts.episodes import resolve_episode_number, sorted_episodes
from scripts.feed import parse_pub_date
from scripts.textutil import excerpt, normalize_source_url

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX_PATH = ROOT / "docs" / "index.html"
PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


def _format_display_date(value: str) -> str:
    try:
        return parse_pub_date(value).strftime("%Y-%m-%d")
    except Exception:
        return value or ""


def _transcript_paragraphs(description: str) -> list[str]:
    text = (description or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    paragraphs = [part.strip() for part in PARAGRAPH_SPLIT.split(text) if part.strip()]
    return paragraphs or [text]


def _transcript_html(description: str) -> str:
    paragraphs = _transcript_paragraphs(description)
    if not paragraphs:
        return ""
    return "\n".join(f"          <p>{html.escape(paragraph)}</p>" for paragraph in paragraphs)


def _episode_card(episode: dict[str, Any], store: dict[str, Any]) -> str:
    raw_description = str(episode.get("description") or "")
    title = html.escape(str(episode.get("title") or "未命名节目"))
    preview = html.escape(excerpt(raw_description, limit=140) or raw_description)
    audio_url = html.escape(str(episode.get("audio_url") or ""), quote=True)
    duration = html.escape(str(episode.get("duration") or ""))
    date = html.escape(_format_display_date(str(episode.get("pub_date") or "")))
    badge = f"第 {resolve_episode_number(episode, store)} 集"
    source_url = normalize_source_url(episode.get("source_url"))
    source_button = ""
    if source_url:
        escaped_source = html.escape(source_url, quote=True)
        source_button = (
            f'<a class="action" href="{escaped_source}" target="_blank" '
            f'rel="noopener noreferrer">原文链接</a>'
        )
    transcript = _transcript_html(raw_description)
    transcript_block = ""
    if transcript:
        transcript_block = f"""
        <details class="transcript">
          <summary>展开完整文稿</summary>
          <div class="transcript-body">
{transcript}
          </div>
        </details>
        """
    preview_block = f'<p class="preview">{preview}</p>' if preview else ""
    return f"""
      <article class="episode">
        <div class="episode-meta">
          <span class="badge">{html.escape(badge)}</span>
          <time datetime="{html.escape(str(episode.get("pub_date") or ""), quote=True)}">{date}</time>
          <span class="duration">{duration}</span>
        </div>
        <h2>{title}</h2>
        <audio controls preload="none" src="{audio_url}">
          您的浏览器不支持 audio 元素。<a href="{audio_url}">下载本集 MP3</a>
        </audio>
        <div class="actions">
          {source_button}
          <a class="action" href="{audio_url}">下载 MP3</a>
        </div>
        {preview_block}
        {transcript_block}
      </article>
    """


def build_index_html(
    config: dict[str, Any],
    store: dict[str, Any],
    cover_path: Path | str | None = None,
) -> str:
    raw_title = str(config.get("title") or "Commute Podcast")
    raw_description = str(config.get("description") or "").strip()
    title = html.escape(raw_title)
    subtitle = html.escape(str(config.get("subtitle") or ""))
    description = html.escape(raw_description)
    meta_description = html.escape(raw_description or raw_title)
    description_block = (
        f'<p class="subtitle">{description}</p>' if raw_description else ""
    )
    author = html.escape(str(config.get("author") or "Beck"))
    rss = html.escape(feed_url(config), quote=True)
    homepage = html.escape(site_url(config), quote=True)
    cover = html.escape(cover_src(config, cover_path=cover_path), quote=True)
    episodes = sorted_episodes(store, newest_first=True)

    if episodes:
        listing = "\n".join(_episode_card(episode, store) for episode in episodes)
    else:
        listing = """
      <article class="episode empty">
        <h2>还没有节目</h2>
        <p>在仓库里新建 Issue 并贴上文稿，或给 Issue 加上 <code>episode</code> 标签，工作流会自动合成音频并更新这一页。</p>
      </article>
        """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{meta_description}">
  <link rel="alternate" type="application/rss+xml" title="{title}" href="{rss}">
  <link rel="icon" href="{cover}">
  <style>
    :root {{
      color-scheme: light;
      --bg: #F7F6F2;
      --bg-elevated: #F2F0EA;
      --ink: #18181B;
      --muted: #52525B;
      --muted-warm: #6B6963;
      --card: #FFFFFF;
      --line: #E6E3DC;
      --line-strong: #DFDCD4;
      --action-line: #DFDCD4;
      --pill-ink: #27272A;
      --accent: #E84D28;
      --accent-bright: #FF5A36;
      --accent-hover: #D63F1C;
      --accent-soft: rgba(232, 77, 40, 0.10);
      --badge-ink: #C93D1B;
      --accent-ink: #FFFFFF;
      --card-shadow: 0 1px 3px rgba(17, 19, 23, 0.04), 0 8px 24px rgba(17, 19, 23, 0.04);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "PingFang SC", "Noto Sans SC", "WenQuanYi Micro Hei", sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.65;
    }}
    main {{
      width: min(760px, calc(100% - 32px));
      margin: 0 auto;
      padding: 32px 0 64px;
    }}
    header {{
      display: grid;
      grid-template-columns: 152px 1fr;
      gap: 24px;
      align-items: start;
      margin-bottom: 28px;
    }}
    header img {{
      width: 152px;
      height: 152px;
      border-radius: 24px;
      object-fit: cover;
      border: 1px solid var(--line);
      box-shadow: 0 10px 28px rgba(17, 19, 23, 0.16);
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: clamp(1.8rem, 4vw, 2.4rem);
      color: var(--ink);
    }}
    .subtitle, .byline, footer {{
      color: var(--muted);
    }}
    .episode p {{
      color: var(--ink);
    }}
    .byline {{
      color: var(--muted-warm);
    }}
    a {{
      color: var(--accent);
    }}
    a:hover, a:focus-visible {{
      color: var(--accent-hover);
    }}
    .subscribe {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin: 18px 0 8px;
    }}
    .subscribe a, .subscribe button, .subscribe code {{
      display: inline-flex;
      align-items: center;
      min-height: 40px;
      padding: 0 14px;
      border-radius: 999px;
      text-decoration: none;
      font: inherit;
    }}
    .subscribe a {{
      background: var(--accent);
      color: var(--accent-ink);
      font-weight: 600;
    }}
    .subscribe a:hover, .subscribe a:focus-visible {{
      background: var(--accent-hover);
      color: var(--accent-ink);
    }}
    .subscribe button {{
      border: 1px solid var(--action-line);
      background: var(--card);
      color: var(--pill-ink);
      cursor: pointer;
    }}
    .subscribe button:hover, .subscribe button:focus-visible {{
      border-color: var(--accent);
      color: var(--accent-hover);
    }}
    .subscribe code {{
      background: var(--bg-elevated);
      color: var(--pill-ink);
      border: 1px solid var(--action-line);
      overflow-wrap: anywhere;
      word-break: break-word;
      white-space: normal;
      line-height: 1.4;
      padding-top: 8px;
      padding-bottom: 8px;
    }}
    .episode {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 20px;
      margin: 16px 0;
      box-shadow: var(--card-shadow);
    }}
    .episode h2 {{
      margin: 8px 0 14px;
      font-size: 1.25rem;
      color: var(--ink);
    }}
    .episode-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      color: var(--muted-warm);
      font-size: 0.92rem;
    }}
    .badge {{
      background: var(--accent-soft);
      color: var(--badge-ink);
      border-radius: 999px;
      padding: 0 10px;
    }}
    audio {{
      width: 100%;
      color-scheme: light;
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 14px;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 12px;
    }}
    .action {{
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 0 14px;
      border-radius: 999px;
      border: 1px solid var(--action-line);
      color: var(--pill-ink);
      text-decoration: none;
      background: var(--card);
    }}
    .action:hover, .action:focus-visible {{
      border-color: var(--accent);
      color: var(--accent-hover);
    }}
    .preview {{
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      margin: 14px 0 0;
      line-height: 1.7;
    }}
    .transcript {{
      margin-top: 12px;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}
    .transcript summary {{
      cursor: pointer;
      color: var(--accent);
      font-weight: 600;
      list-style: none;
    }}
    .transcript summary::-webkit-details-marker {{
      display: none;
    }}
    .transcript summary::before {{
      content: "▸ ";
    }}
    .transcript[open] summary::before {{
      content: "▾ ";
    }}
    .transcript summary:hover, .transcript summary:focus-visible {{
      color: var(--accent-hover);
    }}
    .transcript-body {{
      margin-top: 12px;
    }}
    .transcript-body p {{
      margin: 0 0 1em;
      line-height: 1.8;
      color: var(--ink);
    }}
    .transcript-body p:last-child {{
      margin-bottom: 0;
    }}
    footer {{
      margin-top: 36px;
      font-size: 0.92rem;
    }}
    footer a {{
      color: var(--accent);
    }}
    @media (max-width: 640px) {{
      header {{
        grid-template-columns: 1fr;
        justify-items: start;
      }}
      header img {{
        width: 128px;
        height: 128px;
      }}
      .subscribe code {{
        width: 100%;
        border-radius: 16px;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <img src="{cover}" alt="{title} 封面" width="152" height="152">
      <div>
        <h1>{title}</h1>
        <p class="subtitle">{subtitle}</p>
        <p class="byline">作者 {author}</p>
        {description_block}
        <div class="subscribe">
          <a href="{rss}">订阅 RSS</a>
          <button type="button" class="copy-rss" data-rss="{rss}">复制 RSS</button>
          <code>{rss}</code>
        </div>
      </div>
    </header>
    <section>
      {listing}
    </section>
    <footer>
      <p>节目主页：<a href="{homepage}">{homepage}</a></p>
      <p>把 RSS 地址粘贴到 Apple Podcasts、Overcast、Pocket Casts 或小宇宙即可订阅。</p>
    </footer>
  </main>
  <script>
    (function () {{
      var button = document.querySelector(".copy-rss");
      if (!button) return;
      button.addEventListener("click", function () {{
        var url = button.getAttribute("data-rss") || "";
        var done = function () {{
          var original = button.textContent;
          button.textContent = "已复制";
          setTimeout(function () {{ button.textContent = original; }}, 1600);
        }};
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(url).then(done).catch(function () {{
            window.prompt("复制 RSS 地址", url);
          }});
        }} else {{
          window.prompt("复制 RSS 地址", url);
        }}
      }});
    }})();
  </script>
</body>
</html>
"""


def write_index(
    config: dict[str, Any],
    store: dict[str, Any],
    path: Path | str | None = None,
    cover_path: Path | str | None = None,
) -> Path:
    index_path = Path(path) if path else DEFAULT_INDEX_PATH
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(
        build_index_html(config, store, cover_path=cover_path),
        encoding="utf-8",
    )
    return index_path
