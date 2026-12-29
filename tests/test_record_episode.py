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

    feed = ET.parse(docs_dir / "feed.xml").getroot()
    item = feed.find("channel").find("item")
    assert item.findtext("title") == "第八集"
    assert item.find("enclosure").attrib["url"] == audio_url
    assert item.findtext(f"{{{ITUNES_NS}}}duration") == "00:01:05"

    html = (docs_dir / "index.html").read_text(encoding="utf-8")
    assert "第八集" in html
    assert "<audio" in html
    assert (docs_dir / "cover.png").exists()
