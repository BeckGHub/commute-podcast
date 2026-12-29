from pathlib import Path

from scripts.episodes import (
    backfill_episode_numbers,
    build_episode_record,
    load_episodes,
    next_episode_number,
    resolve_episode_number,
    save_episodes,
    sorted_episodes,
    upsert_episode,
)


def _record(**overrides):
    payload = {
        "episode_id": "ep-1",
        "title": "第一集",
        "description": "开场白",
        "audio_url": "https://example.com/ep-1.mp3",
        "file_size": 1234,
        "duration": "00:01:02",
        "duration_seconds": 62,
        "guid": "commute-podcast-ep-1",
        "pub_date": "2026-12-29T10:00:00Z",
        "issue_number": 1,
    }
    payload.update(overrides)
    return build_episode_record(**payload)


def test_upsert_adds_and_replaces_episode(tmp_path: Path):
    store = {"episodes": []}
    first = _record()
    upsert_episode(store, first)
    assert len(store["episodes"]) == 1
    assert store["episodes"][0]["episode_number"] == 1

    updated = dict(first)
    updated["title"] = "第一集（修订）"
    upsert_episode(store, updated)
    assert len(store["episodes"]) == 1
    assert store["episodes"][0]["title"] == "第一集（修订）"
    assert store["episodes"][0]["episode_number"] == 1

    second = _record(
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
    assert [item["episode_number"] for item in newest] == [2, 1]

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


def test_new_episode_uses_sequential_number_not_issue_number():
    store = {"episodes": []}
    first = _record(
        episode_id="ep-2",
        guid="commute-podcast-ep-2",
        audio_url="https://example.com/ep-2.mp3",
        issue_number=2,
        pub_date="2026-12-29T16:28:45Z",
    )
    upsert_episode(store, first)
    assert store["episodes"][0]["issue_number"] == 2
    assert store["episodes"][0]["episode_number"] == 1
    assert next_episode_number(store) == 2

    second = _record(
        episode_id="ep-5",
        title="第三集其实是 Issue 5",
        guid="commute-podcast-ep-5",
        audio_url="https://example.com/ep-5.mp3",
        issue_number=5,
        pub_date="2026-12-30T10:00:00Z",
    )
    upsert_episode(store, second)
    by_id = {item["id"]: item for item in store["episodes"]}
    assert by_id["ep-2"]["episode_number"] == 1
    assert by_id["ep-5"]["issue_number"] == 5
    assert by_id["ep-5"]["episode_number"] == 2


def test_workflow_dispatch_episode_without_issue_number_gets_next_number():
    store = {"episodes": []}
    upsert_episode(
        store,
        _record(
            episode_id="ep-2",
            guid="commute-podcast-ep-2",
            issue_number=2,
        ),
    )
    dispatch = _record(
        episode_id="ep-20261230-manual",
        title="手动发布",
        guid="commute-podcast-ep-20261230-manual",
        audio_url="https://example.com/manual.mp3",
        issue_number=None,
        pub_date="2026-12-30T12:00:00Z",
        release_tag="ep-20261230-manual",
    )
    upsert_episode(store, dispatch)
    recorded = next(item for item in store["episodes"] if item["id"] == "ep-20261230-manual")
    assert "issue_number" not in recorded
    assert recorded["episode_number"] == 2


def test_upsert_preserves_episode_number_for_existing_id():
    store = {"episodes": []}
    original = _record(
        episode_id="ep-2",
        guid="commute-podcast-ep-2",
        audio_url="https://github.com/BeckGHub/commute-podcast/releases/download/ep-2/ep-2.mp3",
        issue_number=2,
        release_tag="ep-2",
    )
    upsert_episode(store, original)
    assert store["episodes"][0]["episode_number"] == 1

    updated = dict(original)
    updated["title"] = "修订标题"
    updated["episode_number"] = 99
    upsert_episode(store, updated)
    assert len(store["episodes"]) == 1
    saved = store["episodes"][0]
    assert saved["title"] == "修订标题"
    assert saved["episode_number"] == 1
    assert saved["issue_number"] == 2
    assert saved["guid"] == "commute-podcast-ep-2"
    assert saved["audio_url"].endswith("/ep-2/ep-2.mp3")
    assert saved["release_tag"] == "ep-2"


def test_backfill_assigns_sequential_numbers_by_pub_date():
    store = {
        "episodes": [
            _record(
                episode_id="ep-8",
                guid="commute-podcast-ep-8",
                issue_number=8,
                pub_date="2026-12-31T10:00:00Z",
            ),
            _record(
                episode_id="ep-2",
                guid="commute-podcast-ep-2",
                issue_number=2,
                pub_date="2026-12-29T10:00:00Z",
            ),
            _record(
                episode_id="ep-20261230-manual",
                guid="commute-podcast-ep-20261230-manual",
                issue_number=None,
                pub_date="2026-12-30T10:00:00Z",
            ),
        ]
    }
    assert backfill_episode_numbers(store) is True
    by_id = {item["id"]: item["episode_number"] for item in store["episodes"]}
    assert by_id == {"ep-2": 1, "ep-20261230-manual": 2, "ep-8": 3}
    assert backfill_episode_numbers(store) is False


def test_upsert_persists_optional_source_url():
    store = {"episodes": []}
    upsert_episode(
        store,
        _record(source_url="https://learn.grok.com/learn/article/ai-adoption-maturity-model"),
    )
    assert store["episodes"][0]["source_url"] == "https://learn.grok.com/learn/article/ai-adoption-maturity-model"

    upsert_episode(store, _record(title="第一集（修订）"))
    assert store["episodes"][0]["title"] == "第一集（修订）"
    assert store["episodes"][0]["source_url"] == "https://learn.grok.com/learn/article/ai-adoption-maturity-model"

    upsert_episode(store, _record(source_url="ftp://example.com/not-allowed"))
    assert store["episodes"][0]["source_url"] == "https://learn.grok.com/learn/article/ai-adoption-maturity-model"


def test_resolve_episode_number_falls_back_to_chronological_index():
    store = {
        "episodes": [
            _record(
                episode_id="later",
                guid="later",
                pub_date="2026-12-31T10:00:00Z",
                issue_number=9,
            ),
            _record(
                episode_id="earlier",
                guid="earlier",
                pub_date="2026-12-29T10:00:00Z",
                issue_number=2,
            ),
        ]
    }
    earlier = store["episodes"][1]
    later = store["episodes"][0]
    assert resolve_episode_number(earlier, store) == 1
    assert resolve_episode_number(later, store) == 2
