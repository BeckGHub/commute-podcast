from pathlib import Path

from scripts.episodes import (
    build_episode_record,
    load_episodes,
    save_episodes,
    sorted_episodes,
    upsert_episode,
)


def test_upsert_adds_and_replaces_episode(tmp_path: Path):
    store = {"episodes": []}
    first = build_episode_record(
        episode_id="ep-1",
        title="第一集",
        description="开场白",
        audio_url="https://example.com/ep-1.mp3",
        file_size=1234,
        duration="00:01:02",
        duration_seconds=62,
        guid="commute-podcast-ep-1",
        pub_date="2026-12-29T10:00:00Z",
        issue_number=1,
    )
    upsert_episode(store, first)
    assert len(store["episodes"]) == 1

    updated = dict(first)
    updated["title"] = "第一集（修订）"
    upsert_episode(store, updated)
    assert len(store["episodes"]) == 1
    assert store["episodes"][0]["title"] == "第一集（修订）"

    second = build_episode_record(
        episode_id="ep-2",
        title="第二集",
        description="继续聊",
        audio_url="https://example.com/ep-2.mp3",
        file_size=2345,
        duration="00:02:00",
        duration_seconds=120,
        guid="commute-podcast-ep-2",
        pub_date="2026-12-30T10:00:00Z",
        issue_number=2,
    )
    upsert_episode(store, second)
    newest = sorted_episodes(store, newest_first=True)
    assert [item["id"] for item in newest] == ["ep-2", "ep-1"]

    path = tmp_path / "episodes.json"
    save_episodes(store, path)
    loaded = load_episodes(path)
    assert len(loaded["episodes"]) == 2
    assert loaded["episodes"][0]["file_size"] == 1234


def test_upsert_requires_core_fields():
    store = {"episodes": []}
    try:
        upsert_episode(store, {"id": "ep-x", "title": "缺字段"})
    except ValueError as exc:
        assert "missing required fields" in str(exc)
    else:
        raise AssertionError("expected ValueError")
