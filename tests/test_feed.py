from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.config import load_config
from scripts.episodes import build_episode_record, load_episodes, upsert_episode
from scripts.feed import ATOM_NS, ITUNES_NS, build_feed_xml, write_feed

ROOT = Path(__file__).resolve().parent.parent


def _sample_store():
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-1",
            title="把通勤变成输入",
            description="今天聊为什么要把口播稿做成播客。",
            audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-1/ep-1.mp3",
            file_size=456789,
            duration="00:03:21",
            duration_seconds=201,
            guid="commute-podcast-ep-1",
            pub_date="2026-12-29T12:00:00Z",
            issue_number=1,
        ),
    )
    return store


def test_feed_xml_is_valid_podcast_rss():
    config = load_config()
    xml_text = build_feed_xml(config, _sample_store())
    root = ET.fromstring(xml_text)

    assert root.tag == "rss"
    assert root.attrib["version"] == "2.0"
    channel = root.find("channel")
    assert channel is not None
    assert channel.findtext("title") == "通勤播客"
    assert channel.findtext("language") == "zh-cn"
    assert channel.findtext(f"{{{ITUNES_NS}}}author") == "Beck"
    assert channel.findtext(f"{{{ITUNES_NS}}}explicit") == "false"
    category = channel.find(f"{{{ITUNES_NS}}}category")
    assert category is not None
    assert category.attrib["text"] == "Technology"
    image = channel.find(f"{{{ITUNES_NS}}}image")
    assert image is not None
    assert image.attrib["href"] == "https://beckghub.github.io/commute-podcast/cover.png"

    atom_link = channel.find(f"{{{ATOM_NS}}}link")
    assert atom_link is not None
    assert atom_link.attrib["rel"] == "self"
    assert atom_link.attrib["href"] == "https://beckghub.github.io/commute-podcast/feed.xml"

    item = channel.find("item")
    assert item is not None
    enclosure = item.find("enclosure")
    assert enclosure is not None
    assert enclosure.attrib["url"].endswith("/ep-1.mp3")
    assert enclosure.attrib["length"] == "456789"
    assert enclosure.attrib["type"] == "audio/mpeg"
    guid = item.find("guid")
    assert guid is not None
    assert guid.attrib["isPermaLink"] == "false"
    assert guid.text == "commute-podcast-ep-1"
    assert item.findtext("pubDate")
    assert item.findtext(f"{{{ITUNES_NS}}}duration") == "00:03:21"


def test_committed_empty_feed_is_well_formed():
    feed_path = ROOT / "docs" / "feed.xml"
    tree = ET.parse(feed_path)
    root = tree.getroot()
    assert root.tag == "rss"
    channel = root.find("channel")
    assert channel.findtext("title") == "通勤播客"
    assert channel.find(f"{{{ATOM_NS}}}link") is not None
    store = load_episodes(ROOT / "data" / "episodes.json")
    items = channel.findall("item")
    assert len(items) == len(store["episodes"])


def test_write_feed_roundtrip(tmp_path: Path):
    config = load_config()
    path = write_feed(config, {"episodes": []}, tmp_path / "feed.xml")
    root = ET.parse(path).getroot()
    assert root.find("channel").findtext("title") == "通勤播客"
