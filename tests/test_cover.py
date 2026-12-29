from pathlib import Path

from PIL import Image

from scripts.cover import COVER_SIZE, generate_cover

ROOT = Path(__file__).resolve().parent.parent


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
