from scripts.audio_meta import format_duration
from scripts.publish_episode import release_tag


def test_format_duration():
    assert format_duration(0) == "00:00:00"
    assert format_duration(62.4) == "00:01:02"
    assert format_duration(3661) == "01:01:01"


def test_release_tag_for_issue_and_dispatch():
    assert release_tag(12, "任意标题") == "ep-12"
    tag = release_tag(None, "Hello Commute")
    assert tag.startswith("ep-")
    assert tag.endswith("-hello-commute")
