import hashlib
from pathlib import Path

from PIL import Image

from scripts.config import cover_src, cover_url, load_config
from scripts.cover import COVER_SIZE, generate_cover

ROOT = Path(__file__).resolve().parent.parent


def _cover_hash8(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def test_generate_cover_is_1400_square(tmp_path: Path):
    path = generate_cover(tmp_path / "cover.png")
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert image.size == (COVER_SIZE, COVER_SIZE)
        assert image.size == (1400, 1400)


def test_committed_cover_dimensions():
    cover = ROOT / "docs" / "cover.png"
    assert cover.exists()
    with Image.open(cover) as image:
        assert image.format == "PNG"
        assert image.size == (1400, 1400)


def test_cover_url_appends_hash_of_committed_cover():
    config = load_config()
    cover = ROOT / "docs" / "cover.png"
    expected = _cover_hash8(cover)
    assert len(expected) == 8
    assert cover_url(config) == (
        f"https://beckghub.github.io/commute-podcast/cover.png?v={expected}"
    )
    assert cover_src(config) == f"cover.png?v={expected}"


def test_cover_url_changes_when_cover_bytes_change(tmp_path: Path):
    config = load_config()
    cover_path = tmp_path / "cover.png"
    cover_path.write_bytes(b"cover-bytes-a")
    first = cover_url(config, cover_path=cover_path)
    cover_path.write_bytes(b"cover-bytes-b")
    second = cover_url(config, cover_path=cover_path)

    assert first == (
        "https://beckghub.github.io/commute-podcast/cover.png?v="
        + hashlib.sha256(b"cover-bytes-a").hexdigest()[:8]
    )
    assert second == (
        "https://beckghub.github.io/commute-podcast/cover.png?v="
        + hashlib.sha256(b"cover-bytes-b").hexdigest()[:8]
    )
    assert first != second


def test_cover_url_omits_query_when_cover_file_is_missing(tmp_path: Path):
    config = load_config()
    missing = tmp_path / "missing-cover.png"
    assert cover_url(config, cover_path=missing) == (
        "https://beckghub.github.io/commute-podcast/cover.png"
    )
    assert cover_src(config, cover_path=missing) == "cover.png"
    assert "?v=" not in cover_url(config, cover_path=missing)
