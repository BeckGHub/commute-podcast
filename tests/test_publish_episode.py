from pathlib import Path

from scripts import publish_episode as publish_module


def test_publish_episode_keeps_source_url_out_of_tts_script(monkeypatch, tmp_path: Path):
    spoken: dict[str, str] = {}

    def fake_synthesize(text, output_mp3, voice=None, rate=None):
        spoken["text"] = text
        Path(output_mp3).write_bytes(b"fake-mp3")

    def fake_measure(_path):
        return {"duration": "00:00:01", "duration_seconds": 1, "file_size": 8}

    monkeypatch.setattr(publish_module, "synthesize", fake_synthesize)
    monkeypatch.setattr(publish_module, "measure_mp3", fake_measure)

    source_url = "https://learn.grok.com/learn/article/ai-adoption-maturity-model"
    result = publish_module.publish_episode(
        title="成熟度模型",
        script_body=f"source_url: {source_url}\n\n今天聊一篇文章。",
        output_mp3=tmp_path / "episode.mp3",
    )

    assert spoken["text"] == "今天聊一篇文章。"
    assert source_url not in spoken["text"]
    assert result["source_url"] == source_url
    assert result["script"] == "今天聊一篇文章。"
    assert source_url not in result["description"]


def test_publish_episode_cli_source_url_overrides_metadata(monkeypatch, tmp_path: Path):
    def fake_synthesize(text, output_mp3, voice=None, rate=None):
        Path(output_mp3).write_bytes(b"fake-mp3")

    def fake_measure(_path):
        return {"duration": "00:00:01", "duration_seconds": 1, "file_size": 8}

    monkeypatch.setattr(publish_module, "synthesize", fake_synthesize)
    monkeypatch.setattr(publish_module, "measure_mp3", fake_measure)

    result = publish_module.publish_episode(
        title="手动发布",
        script_body="source: https://example.com/from-script\n\n正文。",
        output_mp3=tmp_path / "episode.mp3",
        cli_source_url="https://example.com/from-cli",
    )
    assert result["source_url"] == "https://example.com/from-cli"
