import hashlib
from pathlib import Path

from scripts.config import cover_src, load_config
from scripts.episodes import build_episode_record, load_episodes, upsert_episode
from scripts.site import build_index_html, write_index

ROOT = Path(__file__).resolve().parent.parent


def test_index_html_lists_episode_and_rss():
    config = load_config()
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-3",
            title="路上听完这一集",
            description="这一集讨论如何用 Issue 发布节目。",
            audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-3/ep-3.mp3",
            file_size=1000,
            duration="00:04:00",
            duration_seconds=240,
            guid="commute-podcast-ep-3",
            pub_date="2026-12-29T08:00:00Z",
            issue_number=3,
            episode_number=1,
        ),
    )
    html = build_index_html(config, store)
    assert config["title"] in html
    assert "Commute Podcast" in html
    assert "https://beckghub.github.io/commute-podcast/feed.xml" in html
    assert "路上听完这一集" in html
    assert "<audio" in html
    assert "ep-3.mp3" in html
    assert 'lang="zh-CN"' in html
    assert "viewport" in html
    assert "第 1 集" in html
    assert "第 3 集" not in html
    expected_src = cover_src(config)
    assert expected_src.startswith("cover.png?v=")
    assert f'<img src="{expected_src}"' in html


def test_index_html_uses_episode_number_for_dispatch_and_issue_episodes():
    config = load_config()
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-2",
            title="Issue 发布",
            description="第一集。",
            audio_url="https://example.com/ep-2.mp3",
            file_size=1000,
            duration="00:04:00",
            duration_seconds=240,
            guid="commute-podcast-ep-2",
            pub_date="2026-12-29T08:00:00Z",
            issue_number=2,
            episode_number=1,
        ),
    )
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-20261230-manual",
            title="手动发布",
            description="第二集。",
            audio_url="https://example.com/manual.mp3",
            file_size=1000,
            duration="00:03:00",
            duration_seconds=180,
            guid="commute-podcast-ep-20261230-manual",
            pub_date="2026-12-30T08:00:00Z",
            episode_number=2,
        ),
    )
    html = build_index_html(config, store)
    assert "第 1 集" in html
    assert "第 2 集" in html
    assert "手动发布" in html
    assert "第 3 集" not in html


def test_index_html_renders_source_url_link():
    config = load_config()
    source_url = "https://learn.grok.com/learn/article/ai-adoption-maturity-model"
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-2",
            title="成熟度模型",
            description="今天聊一篇文章。",
            audio_url="https://example.com/ep-2.mp3",
            file_size=1000,
            duration="00:04:00",
            duration_seconds=240,
            guid="commute-podcast-ep-2",
            pub_date="2026-12-29T08:00:00Z",
            issue_number=2,
            episode_number=1,
            source_url=source_url,
        ),
    )
    html = build_index_html(config, store)
    assert "原文链接" in html
    assert f'href="{source_url}"' in html
    assert 'target="_blank"' in html
    assert 'rel="noopener noreferrer"' in html
    assert "<audio" in html
    assert "下载 MP3" in html
    assert 'class="actions"' in html
    assert html.index("<audio") < html.index("今天聊一篇文章。")


def test_empty_index_html_has_placeholder():
    html = build_index_html(load_config(), {"episodes": []})
    assert "还没有节目" in html
    assert "贴上文稿" in html
    assert "口播稿" not in html
    assert "https://beckghub.github.io/commute-podcast/feed.xml" in html


def test_index_html_omits_empty_podcast_description():
    config = load_config()
    html = build_index_html(config, {"episodes": []})
    assert "Beck 的个人中文通勤播客。" not in html
    assert '<p class="subtitle"></p>' not in html
    assert html.count('<p class="subtitle">') == 1
    assert "把通勤时间变成输入时间" in html
    assert '<meta name="description" content="Commute Podcast">' in html


def test_committed_index_html_exists_and_mentions_feed():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert load_config()["title"] in html
    assert "Commute Podcast" in html
    assert "https://beckghub.github.io/commute-podcast/feed.xml" in html
    assert "<audio" in html or "还没有节目" in html
    expected_hash = hashlib.sha256((ROOT / "docs" / "cover.png").read_bytes()).hexdigest()[:8]
    assert f'<img src="cover.png?v={expected_hash}"' in html
    assert "Beck 的个人中文通勤播客。" not in html
    assert "口播稿" not in html
    assert "展开完整文稿" in html or "还没有节目" in html
    store = load_episodes(ROOT / "data" / "episodes.json")
    episodes = store["episodes"]
    if episodes:
        for episode in episodes:
            episode_number = episode["episode_number"]
            assert isinstance(episode_number, int)
            assert episode_number >= 1
            assert f"第 {episode_number} 集" in html
            source_url = episode.get("source_url")
            if source_url:
                assert "原文链接" in html
                assert f'href="{source_url}"' in html
                assert 'rel="noopener noreferrer"' in html


def test_index_html_uses_player_first_collapsible_transcript():
    config = load_config()
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-2",
            title="成熟度模型",
            description="第一段开场。\n\n第二段继续展开，内容比较长，用来确认完整文稿会按段落拆开。",
            audio_url="https://example.com/ep-2.mp3",
            file_size=1000,
            duration="00:04:00",
            duration_seconds=240,
            guid="commute-podcast-ep-2",
            pub_date="2026-12-29T08:00:00Z",
            episode_number=1,
        ),
    )
    html = build_index_html(config, store)
    assert html.index("<h2>成熟度模型</h2>") < html.index("<audio")
    assert html.index("<audio") < html.index('class="preview"')
    assert "展开完整文稿" in html
    assert "口播稿" not in html
    assert "<details class=\"transcript\">" in html
    assert "<p>第一段开场。</p>" in html
    assert "<p>第二段继续展开，内容比较长，用来确认完整文稿会按段落拆开。</p>" in html
    assert "color-scheme: light" in html
    assert "#F7F6F2" in html
    assert "#18181B" in html
    assert "复制 RSS" in html
    assert "-webkit-line-clamp: 2" in html


def test_write_index(tmp_path: Path):
    path = write_index(load_config(), {"episodes": []}, tmp_path / "index.html")
    assert path.exists()
    assert "订阅 RSS" in path.read_text(encoding="utf-8")
