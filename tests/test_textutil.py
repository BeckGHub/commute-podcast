from scripts.config import load_config, resolve_voice_and_rate
from scripts.textutil import (
    clean_script,
    normalize_source_url,
    parse_leading_metadata,
    prepare_script,
    slugify,
)


def test_clean_script_strips_markdown_but_keeps_speech():
    raw = """
# 今日主题

今天我们聊 **GitHub Actions** 和 `edge-tts`。

- 先写口播稿
- 再自动合成

详情见 [项目主页](https://example.com)。

> 通勤路上听就好。
"""
    cleaned = clean_script(raw)
    assert "#" not in cleaned
    assert "**" not in cleaned
    assert "`" not in cleaned
    assert "[" not in cleaned
    assert "GitHub Actions" in cleaned
    assert "edge-tts" in cleaned
    assert "先写口播稿" in cleaned
    assert "项目主页" in cleaned
    assert "https://example.com" not in cleaned
    assert "通勤路上听就好。" in cleaned


def test_clean_script_keeps_chinese_and_english_terms():
    cleaned = clean_script("今天把 RSS feed 和 MP3 一起发布。")
    assert cleaned == "今天把 RSS feed 和 MP3 一起发布。"


def test_parse_leading_metadata_and_remaining_script():
    body = """
voice: zh-CN-XiaoxiaoNeural
rate: +0%

今天继续讲通勤播客。
"""
    metadata, script = parse_leading_metadata(body)
    assert metadata["voice"] == "zh-CN-XiaoxiaoNeural"
    assert metadata["rate"] == "+0%"
    assert script == "今天继续讲通勤播客。"


def test_prepare_script_cleans_after_metadata():
    metadata, script = prepare_script("voice: zh-CN-YunxiNeural\n\n# 开场\n\n大家好。")
    assert metadata["voice"] == "zh-CN-YunxiNeural"
    assert script == "开场\n\n大家好。"


def test_parse_source_url_metadata_and_alias():
    body = """
source_url: https://learn.grok.com/learn/article/ai-adoption-maturity-model
voice: zh-CN-YunxiNeural

今天聊成熟度模型。
"""
    metadata, script = parse_leading_metadata(body)
    assert metadata["source_url"] == "https://learn.grok.com/learn/article/ai-adoption-maturity-model"
    assert metadata["voice"] == "zh-CN-YunxiNeural"
    assert script == "今天聊成熟度模型。"
    assert "https://" not in script
    assert "source_url" not in script

    alias_metadata, alias_script = prepare_script(
        "source: https://example.com/article\n\n正文开始。"
    )
    assert alias_metadata["source_url"] == "https://example.com/article"
    assert alias_script == "正文开始。"
    assert "https://example.com/article" not in alias_script


def test_invalid_or_empty_source_url_is_ignored_but_stripped():
    metadata, script = parse_leading_metadata("source_url:\n\n继续讲。")
    assert "source_url" not in metadata
    assert script == "继续讲。"

    metadata, script = parse_leading_metadata("source_url: ftp://example.com/file\n\n继续讲。")
    assert "source_url" not in metadata
    assert script == "继续讲。"
    assert "ftp://" not in script

    assert normalize_source_url("https://example.com/a") == "https://example.com/a"
    assert normalize_source_url("http://example.com/a") == "http://example.com/a"
    assert normalize_source_url("javascript:alert(1)") is None
    assert normalize_source_url("  ") is None


def test_voice_rate_priority():
    config = load_config()
    voice, rate = resolve_voice_and_rate(
        config,
        metadata={"voice": "zh-CN-XiaoxiaoNeural", "rate": "+0%"},
        cli_voice=None,
        cli_rate=None,
        env={"PODCAST_VOICE": "zh-CN-YunjianNeural", "PODCAST_RATE": "+10%"},
    )
    assert voice == "zh-CN-XiaoxiaoNeural"
    assert rate == "+0%"

    voice, rate = resolve_voice_and_rate(
        config,
        metadata={},
        cli_voice="zh-CN-XiaoyiNeural",
        cli_rate="-5%",
        env={"PODCAST_VOICE": "zh-CN-YunjianNeural", "PODCAST_RATE": "+10%"},
    )
    assert voice == "zh-CN-XiaoyiNeural"
    assert rate == "-5%"

    voice, rate = resolve_voice_and_rate(config, metadata={}, env={})
    assert voice == "zh-CN-YunxiNeural"
    assert rate == "+5%"


def test_slugify_falls_back_for_chinese_titles():
    assert slugify("Hello World") == "hello-world"
    assert slugify("通勤随想") == "episode"
