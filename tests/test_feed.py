import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.config import cover_url, load_config
from scripts.episodes import build_episode_record, load_episodes, sorted_episodes, upsert_episode
from scripts.feed import ATOM_NS, ITUNES_NS, build_feed_xml, write_feed

ROOT = Path(__file__).resolve().parent.parent


def _sample_store():
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-1",
            title="把通勤变成输入",
            description="今天聊为什么要把文稿做成播客。",
            audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-1/ep-1.mp3",
            file_size=456789,
            duration="00:03:21",
            duration_seconds=201,
            guid="commute-podcast-ep-1",
            pub_date="2026-12-29T12:00:00Z",
            issue_number=1,
            episode_number=1,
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
    assert channel.findtext("title") == config["title"]
    assert channel.findtext("title") == "Commute Podcast"
    assert channel.findtext("description") == "Commute Podcast"
    assert channel.findtext(f"{{{ITUNES_NS}}}summary") == "Commute Podcast"
    assert "Beck 的个人中文通勤播客。" not in xml_text
    assert channel.findtext("language") == "zh-cn"
    assert channel.findtext(f"{{{ITUNES_NS}}}author") == "Beck"
    assert channel.findtext(f"{{{ITUNES_NS}}}explicit") == "false"
    category = channel.find(f"{{{ITUNES_NS}}}category")
    assert category is not None
    assert category.attrib["text"] == "Technology"
    image = channel.find(f"{{{ITUNES_NS}}}image")
    assert image is not None
    expected_cover = cover_url(config)
    assert expected_cover.startswith("https://beckghub.github.io/commute-podcast/cover.png?v=")
    assert image.attrib["href"] == expected_cover
    rss_image = channel.find("image")
    assert rss_image is not None
    assert rss_image.findtext("url") == expected_cover
    item_image = channel.find("item").find(f"{{{ITUNES_NS}}}image")
    assert item_image is not None
    assert item_image.attrib["href"] == expected_cover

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
    assert item.findtext(f"{{{ITUNES_NS}}}episode") == "1"


def test_feed_uses_episode_number_instead_of_issue_number():
    config = load_config()
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-2",
            title="Issue 2 其实是第一集",
            description="编号应与 Issue 脱钩。",
            audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-2/ep-2.mp3",
            file_size=1000,
            duration="00:04:03",
            duration_seconds=243,
            guid="commute-podcast-ep-2",
            pub_date="2026-12-29T16:28:45Z",
            issue_number=2,
            episode_number=1,
        ),
    )
    xml_text = build_feed_xml(config, store)
    root = ET.fromstring(xml_text)
    item = root.find("channel").find("item")
    assert item.findtext(f"{{{ITUNES_NS}}}episode") == "1"
    assert item.find("guid").text == "commute-podcast-ep-2"
    assert item.find("enclosure").attrib["url"].endswith("/ep-2.mp3")


def test_feed_uses_source_url_for_link_and_show_notes():
    config = load_config()
    source_url = "https://learn.grok.com/learn/article/ai-adoption-maturity-model"
    store = {"episodes": []}
    upsert_episode(
        store,
        build_episode_record(
            episode_id="ep-2",
            title="成熟度模型",
            description="今天聊一篇文章。",
            audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-2/ep-2.mp3",
            file_size=1000,
            duration="00:04:03",
            duration_seconds=243,
            guid="commute-podcast-ep-2",
            pub_date="2026-12-29T16:28:45Z",
            issue_number=2,
            episode_number=1,
            source_url=source_url,
        ),
    )
    xml_text = build_feed_xml(config, store)
    root = ET.fromstring(xml_text)
    item = root.find("channel").find("item")
    assert item.findtext("link") == source_url
    assert item.findtext("description").endswith(f"原文链接：{source_url}")
    assert item.findtext(f"{{{ITUNES_NS}}}summary").endswith(f"原文链接：{source_url}")
    assert item.findtext("description").count(source_url) == 1

    store["episodes"][0]["description"] = f"今天聊一篇文章。\n\n原文链接：{source_url}"
    xml_text = build_feed_xml(config, store)
    item = ET.fromstring(xml_text).find("channel").find("item")
    assert item.findtext("description").count(f"原文链接：{source_url}") == 1


def test_feed_falls_back_to_homepage_link_without_source_url():
    config = load_config()
    xml_text = build_feed_xml(config, _sample_store())
    item = ET.fromstring(xml_text).find("channel").find("item")
    assert item.findtext("link") == "https://beckghub.github.io/commute-podcast/"
    assert "原文链接：" not in (item.findtext("description") or "")


def test_feed_falls_back_to_chronological_index_when_episode_number_missing():
    config = load_config()
    store = {
        "episodes": [
            build_episode_record(
                episode_id="ep-5",
                title="较新的一集",
                description="缺少 episode_number。",
                audio_url="https://example.com/ep-5.mp3",
                file_size=1000,
                duration="00:02:00",
                duration_seconds=120,
                guid="commute-podcast-ep-5",
                pub_date="2026-12-30T10:00:00Z",
                issue_number=5,
            ),
            build_episode_record(
                episode_id="ep-2",
                title="较早的一集",
                description="缺少 episode_number。",
                audio_url="https://example.com/ep-2.mp3",
                file_size=1000,
                duration="00:02:00",
                duration_seconds=120,
                guid="commute-podcast-ep-2",
                pub_date="2026-12-29T10:00:00Z",
                issue_number=2,
            ),
        ]
    }
    xml_text = build_feed_xml(config, store)
    root = ET.fromstring(xml_text)
    items = root.find("channel").findall("item")
    assert [item.findtext("title") for item in items] == ["较新的一集", "较早的一集"]
    assert [item.findtext(f"{{{ITUNES_NS}}}episode") for item in items] == ["2", "1"]


def test_committed_empty_feed_is_well_formed():
    feed_path = ROOT / "docs" / "feed.xml"
    tree = ET.parse(feed_path)
    root = tree.getroot()
    assert root.tag == "rss"
    channel = root.find("channel")
    assert channel.findtext("title") == load_config()["title"]
    assert channel.findtext("title") == "Commute Podcast"
    assert channel.findtext("description") == "Commute Podcast"
    assert channel.findtext(f"{{{ITUNES_NS}}}summary") == "Commute Podcast"
    feed_text = feed_path.read_text(encoding="utf-8")
    assert "Beck 的个人中文通勤播客。" not in feed_text
    assert channel.find(f"{{{ATOM_NS}}}link") is not None
    store = load_episodes(ROOT / "data" / "episodes.json")
    items = channel.findall("item")
    assert len(items) == len(store["episodes"])
    expected_hash = hashlib.sha256((ROOT / "docs" / "cover.png").read_bytes()).hexdigest()[:8]
    expected_cover = f"https://beckghub.github.io/commute-podcast/cover.png?v={expected_hash}"
    image = channel.find(f"{{{ITUNES_NS}}}image")
    assert image is not None
    assert image.attrib["href"] == expected_cover
    assert channel.find("image").findtext("url") == expected_cover
    for item in items:
        item_image = item.find(f"{{{ITUNES_NS}}}image")
        assert item_image is not None
        assert item_image.attrib["href"] == expected_cover
    expected_numbers = [
        str(episode["episode_number"])
        for episode in sorted_episodes(store, newest_first=True)
    ]
    assert [item.findtext(f"{{{ITUNES_NS}}}episode") for item in items] == expected_numbers
    for item, episode in zip(items, sorted_episodes(store, newest_first=True)):
        source_url = episode.get("source_url")
        if source_url:
            assert item.findtext("link") == source_url
            assert f"原文链接：{source_url}" in (item.findtext("description") or "")
            assert f"原文链接：{source_url}" in (item.findtext(f"{{{ITUNES_NS}}}summary") or "")


def test_feed_falls_back_to_title_when_description_is_blank():
    config = load_config()
    config["description"] = "   "
    xml_text = build_feed_xml(config, {"episodes": []})
    channel = ET.fromstring(xml_text).find("channel")
    assert channel.findtext("description") == "Commute Podcast"
    assert channel.findtext(f"{{{ITUNES_NS}}}summary") == "Commute Podcast"
    assert "Beck 的个人中文通勤播客。" not in xml_text


def test_write_feed_roundtrip(tmp_path: Path):
    config = load_config()
    path = write_feed(config, {"episodes": []}, tmp_path / "feed.xml")
    root = ET.parse(path).getroot()
    assert root.find("channel").findtext("title") == config["title"]
    assert root.find("channel").findtext("title") == "Commute Podcast"
