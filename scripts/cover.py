"""Generate a 1400x1400 podcast cover PNG."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COVER_PATH = ROOT / "docs" / "cover.png"
COVER_SIZE = 1400

FONT_CANDIDATES = [
    Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf"),
    Path("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"),
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            try:
                return ImageFont.truetype(str(candidate), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _vertical_gradient(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (size, size), top)
    draw = ImageDraw.Draw(image)
    for y in range(size):
        ratio = y / max(size - 1, 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    return image


def _center_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    y: int,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    canvas: int,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    width = bbox[2] - bbox[0]
    x = (canvas - width) / 2
    draw.text((x, y), text, font=font, fill=fill)


def generate_cover(
    path: Path | str | None = None,
    *,
    title: str = "Commute Podcast",
    subtitle: str = "把通勤时间变成输入时间",
    author: str = "Beck",
) -> Path:
    cover_path = Path(path) if path else DEFAULT_COVER_PATH
    cover_path.parent.mkdir(parents=True, exist_ok=True)

    image = _vertical_gradient(COVER_SIZE, (28, 52, 84), (196, 92, 38))
    overlay = Image.new("RGBA", (COVER_SIZE, COVER_SIZE), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.ellipse((160, 180, 1240, 1260), fill=(255, 248, 238, 28))
    overlay_draw.rounded_rectangle((120, 120, 1280, 1280), radius=80, outline=(255, 244, 230, 70), width=8)
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(image)

    kicker_font = _load_font(42)
    title_font = _load_font(168)
    subtitle_font = _load_font(48)
    author_font = _load_font(44)

    _center_text(draw, "PERSONAL COMMUTE PODCAST", 360, kicker_font, (255, 232, 210), COVER_SIZE)
    _center_text(draw, title, 560, title_font, (255, 250, 244), COVER_SIZE)
    _center_text(draw, subtitle, 800, subtitle_font, (255, 236, 220), COVER_SIZE)
    _center_text(draw, author, 980, author_font, (255, 244, 230), COVER_SIZE)

    image.save(cover_path, format="PNG", optimize=True)
    return cover_path


if __name__ == "__main__":
    generate_cover()
