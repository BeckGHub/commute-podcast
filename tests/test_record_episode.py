from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.episodes import load_episodes
from scripts.feed import ITUNES_NS
from scripts.record_episode import record_episode


def test_record_episode_updates_store_feed_and_homepage(tmp_path: Path):
    episodes_path = tmp_path / "episodes.json"
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    result = {
        "id": "ep-8",
        "title": "第八集",
        "description": "这一集用来验证入库逻辑。",
        "file_size": 2048,
        "duration": "00:01:05",
        "duration_seconds": 65,
        "guid": "commute-podcast-ep-8",
        "issue_number": 8,
        "voice": "zh-CN-YunxiNeural",
        "rate": "+5%",
        "release_tag": "ep-8",
    }
    audio_url = "https://github.com/BeckGHub/commute-podcast/releases/download/ep-8/ep-8.mp3"
    record_episode(
        result,
        audio_url,
        episodes_path=episodes_path,
        docs_dir=docs_dir,
    )

    store = load_episodes(episodes_path)
    assert len(store["episodes"]) == 1
    assert store["episodes"][0]["audio_url"] == audio_url
    assert store["episodes"][0]["issue_number"] == 8
    assert store["episodes"][0]["episode_number"] == 1

    feed = ET.parse(docs_dir / "feed.xml").getroot()
    item = feed.find("channel").find("item")
    assert item.findtext("title") == "第八集"
    assert item.find("enclosure").attrib["url"] == audio_url
    assert item.findtext(f"{{{ITUNES_NS}}}duration") == "00:01:05"
    assert item.findtext(f"{{{ITUNES_NS}}}episode") == "1"

    html = (docs_dir / "index.html").read_text(encoding="utf-8")
    assert "第八集" in html
    assert "第 1 集" in html
    assert "第 8 集" not in html
    assert "<audio" in html
    assert (docs_dir / "cover.png").exists()


def test_record_episode_increments_and_preserves_numbers(tmp_path: Path):
    episodes_path = tmp_path / "episodes.json"
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()

    first = {
        "id": "ep-2",
        "title": "第一集来自 Issue 2",
        "description": "第一集。",
        "file_size": 1024,
        "duration": "00:01:00",
        "duration_seconds": 60,
        "guid": "commute-podcast-ep-2",
        "issue_number": 2,
        "release_tag": "ep-2",
        "pub_date": "2026-12-29T10:00:00Z",
        "source_url": "https://learn.grok.com/learn/article/ai-adoption-maturity-model",
    }
    first_url = "https://github.com/BeckGHub/commute-podcast/releases/download/ep-2/ep-2.mp3"
    record_episode(first, first_url, episodes_path=episodes_path, docs_dir=docs_dir)

    dispatch = {
        "id": "ep-20261230-manual",
        "title": "手动发布的第二集",
        "description": "没有 Issue 编号。",
        "file_size": 2048,
        "duration": "00:02:00",
        "duration_seconds": 120,
        "guid": "commute-podcast-ep-20261230-manual",
        "issue_number": None,
        "release_tag": "ep-20261230-manual",
        "pub_date": "2026-12-30T10:00:00Z",
    }
    dispatch_url = "https://github.com/BeckGHub/commute-podcast/releases/download/ep-20261230-manual/ep-20261230-manual.mp3"
    record_episode(dispatch, dispatch_url, episodes_path=episodes_path, docs_dir=docs_dir)

    store = load_episodes(episodes_path)
    by_id = {item["id"]: item for item in store["episodes"]}
    assert by_id["ep-2"]["episode_number"] == 1
    assert by_id["ep-2"]["issue_number"] == 2
    assert by_id["ep-2"]["guid"] == "commute-podcast-ep-2"
    assert by_id["ep-2"]["audio_url"] == first_url
    assert by_id["ep-2"]["source_url"] == "https://learn.grok.com/learn/article/ai-adoption-maturity-model"
    assert by_id["ep-20261230-manual"]["episode_number"] == 2
    assert "issue_number" not in by_id["ep-20261230-manual"]

    first["title"] = "第一集来自 Issue 2（修订）"
    record_episode(first, first_url, episodes_path=episodes_path, docs_dir=docs_dir)
    store = load_episodes(episodes_path)
    by_id = {item["id"]: item for item in store["episodes"]}
    assert len(store["episodes"]) == 2
    assert by_id["ep-2"]["title"] == "第一集来自 Issue 2（修订）"
    assert by_id["ep-2"]["episode_number"] == 1
    assert by_id["ep-20261230-manual"]["episode_number"] == 2

    html = (docs_dir / "index.html").read_text(encoding="utf-8")
    assert "第 1 集" in html
    assert "第 2 集" in html
    feed = ET.parse(docs_dir / "feed.xml").getroot()
    numbers = [item.findtext(f"{{{ITUNES_NS}}}episode") for item in feed.find("channel").findall("item")]
    assert numbers == ["2", "1"]
