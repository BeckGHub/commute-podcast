"""Generate the GitHub Pages episode listing."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from scripts.config import feed_url, site_url
from scripts.episodes import resolve_episode_number, sorted_episodes
from scripts.feed import parse_pub_date
from scripts.textutil import normalize_source_url

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX_PATH = ROOT / "docs" / "index.html"


def _format_display_date(value: str) -> str:
    try:
        return parse_pub_date(value).strftime("%Y-%m-%d")
    except Exception:
        return value or ""


def _episode_card(episode: dict[str, Any], store: dict[str, Any]) -> str:
    title = html.escape(str(episode.get("title") or "未命名节目"))
    description = html.escape(str(episode.get("description") or ""))
    audio_url = html.escape(str(episode.get("audio_url") or ""), quote=True)
    duration = html.escape(str(episode.get("duration") or ""))
    date = html.escape(_format_display_date(str(episode.get("pub_date") or "")))
    badge = f"第 {resolve_episode_number(episode, store)} 集"
    source_url = normalize_source_url(episode.get("source_url"))
    source_link = ""
    if source_url:
        escaped_source = html.escape(source_url, quote=True)
        source_link = (
            f'<p class="source"><a href="{escaped_source}" target="_blank" '
            f'rel="noopener noreferrer">原文链接</a></p>'
        )
    return f"""
      <article class="episode">
        <div class="episode-meta">
          <span class="badge">{html.escape(badge)}</span>
          <time datetime="{html.escape(str(episode.get("pub_date") or ""), quote=True)}">{date}</time>
          <span class="duration">{duration}</span>
        </div>
        <h2>{title}</h2>
        <p>{description}</p>
        <audio controls preload="none" src="{audio_url}">
          您的浏览器不支持 audio 元素。<a href="{audio_url}">下载本集 MP3</a>
        </audio>
        <p class="download"><a href="{audio_url}">下载 MP3</a></p>
        {source_link}
      </article>
    """


def build_index_html(config: dict[str, Any], store: dict[str, Any]) -> str:
    title = html.escape(str(config.get("title") or "Commute Podcast"))
    subtitle = html.escape(str(config.get("subtitle") or ""))
    description = html.escape(str(config.get("description") or ""))
    author = html.escape(str(config.get("author") or "Beck"))
    rss = html.escape(feed_url(config), quote=True)
    homepage = html.escape(site_url(config), quote=True)
    cover = html.escape(str(config.get("cover_filename") or "cover.png"), quote=True)
    episodes = sorted_episodes(store, newest_first=True)

    if episodes:
        listing = "\n".join(_episode_card(episode, store) for episode in episodes)
    else:
        listing = """
      <article class="episode empty">
        <h2>还没有节目</h2>
        <p>在仓库里新建 Issue 并贴上口播稿，或给 Issue 加上 <code>episode</code> 标签，工作流会自动合成音频并更新这一页。</p>
      </article>
        """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <link rel="alternate" type="application/rss+xml" title="{title}" href="{rss}">
  <link rel="icon" href="{cover}">
  <style>
    :root {{
      --bg: #0E1013;
      --bg-elevated: #111317;
      --ink: #F4F2EC;
      --muted: #A1A1AA;
      --muted-warm: #9A9891;
      --card: #171A1F;
      --line: rgba(255, 255, 255, 0.08);
      --accent: #FF5A36;
      --accent-hover: #FF784F;
      --accent-soft: rgba(255, 90, 54, 0.14);
      --accent-ink: #0E1013;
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
      grid-template-columns: 112px 1fr;
      gap: 20px;
      align-items: center;
      margin-bottom: 28px;
    }}
    header img {{
      width: 112px;
      height: 112px;
      border-radius: 24px;
      object-fit: cover;
      border: 1px solid var(--line);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: clamp(1.8rem, 4vw, 2.4rem);
      color: var(--ink);
    }}
    .subtitle, .byline, .episode p, .download, .source, footer {{
      color: var(--muted);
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
    .subscribe a, .subscribe code {{
      display: inline-flex;
      align-items: center;
      min-height: 40px;
      padding: 0 14px;
      border-radius: 999px;
      text-decoration: none;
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
    .subscribe code {{
      background: var(--bg-elevated);
      color: var(--ink);
      border: 1px solid var(--line);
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
    }}
    .episode h2 {{
      margin: 8px 0;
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
      color: var(--accent-hover);
      border-radius: 999px;
      padding: 0 10px;
    }}
    audio {{
      width: 100%;
      margin-top: 8px;
    }}
    .download a, .source a {{
      color: var(--accent);
    }}
    .download a:hover, .source a:hover,
    .download a:focus-visible, .source a:focus-visible {{
      color: var(--accent-hover);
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
      <img src="{cover}" alt="{title} 封面" width="112" height="112">
      <div>
        <h1>{title}</h1>
        <p class="subtitle">{subtitle}</p>
        <p class="byline">作者 {author}</p>
        <p class="subtitle">{description}</p>
        <div class="subscribe">
          <a href="{rss}">订阅 RSS</a>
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
</body>
</html>
"""


def write_index(
    config: dict[str, Any],
    store: dict[str, Any],
    path: Path | str | None = None,
) -> Path:
    index_path = Path(path) if path else DEFAULT_INDEX_PATH
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(build_index_html(config, store), encoding="utf-8")
    return index_path
