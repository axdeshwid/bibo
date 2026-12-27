"""Generate 1200x630 social cards for the Bibo website.

This is a local design tool, not part of Bibo's runtime or CI: it needs the
optional Pillow package (``pip install pillow``). The generated PNG files are
committed under docs/website/assets/, so the website build itself still needs
only Bibo and the Python standard library.

Usage (from the project root):

    python tools/make_social_card.py site
    python tools/make_social_card.py release 1.2.0 "Security, reliability and a safer installer"
    python tools/make_social_card.py release 1.0.0 "The first stable release"
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "website" / "assets"
SIZE = (1200, 630)

FONT_CANDIDATES = {
    "bold": [
        Path(r"C:\Windows\Fonts\segoeuib.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ],
    "regular": [
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    ],
}


def load_font(weight: str, size: int):
    from PIL import ImageFont

    for candidate in FONT_CANDIDATES[weight]:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def gradient(width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]):
    from PIL import Image

    image = Image.new("RGB", (width, height), top)
    pixels = image.load()
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(width):
            pixels[x, y] = color
    return image


def draw_logo(image, x: int, y: int, size: int) -> None:
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([x, y, x + size, y + size], radius=size // 5, fill=(20, 163, 153))
    # Left and right brackets.
    stroke = max(4, size // 16)
    for bx, flip in ((x + int(size * 0.24), False), (x + int(size * 0.76), True)):
        sign = -1 if flip else 1
        draw.rounded_rectangle(
            [bx - stroke // 2, y + int(size * 0.27), bx + stroke // 2, y + int(size * 0.73)],
            radius=stroke // 2,
            fill=(204, 251, 241),
        )
        draw.rounded_rectangle(
            [min(bx, bx + sign * int(size * 0.10)), y + int(size * 0.27),
             max(bx, bx + sign * int(size * 0.10)), y + int(size * 0.27) + stroke],
            radius=stroke // 2, fill=(204, 251, 241),
        )
        draw.rounded_rectangle(
            [min(bx, bx + sign * int(size * 0.10)), y + int(size * 0.73) - stroke,
             max(bx, bx + sign * int(size * 0.10)), y + int(size * 0.73)],
            radius=stroke // 2, fill=(204, 251, 241),
        )
    font = load_font("bold", int(size * 0.48))
    box = draw.textbbox((0, 0), "B", font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text((x + size / 2 - tw / 2 - box[0], y + size / 2 - th / 2 - box[1] - size * 0.01),
              "B", font=font, fill=(255, 255, 255))


def wrap(draw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textlength(candidate, font=font) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def make_card(output: Path, title: str, subtitle: str, kicker: str) -> None:
    from PIL import ImageDraw

    image = gradient(SIZE[0], SIZE[1], (15, 118, 110), (8, 47, 73))
    draw = ImageDraw.Draw(image)
    # Subtle decorative rings.
    for radius, alpha_color in ((260, (19, 132, 125)), (420, (17, 94, 101))):
        draw.ellipse([1100 - radius, 630 - radius, 1100 + radius, 630 + radius], outline=alpha_color, width=3)
    draw_logo(image, 74, 74, 132)
    kicker_font = load_font("bold", 26)
    draw.text((236, 108), kicker.upper(), font=kicker_font, fill=(153, 246, 228))
    title_font = load_font("bold", 68 if len(title) < 22 else 54)
    y = 240
    for line in wrap(draw, title, title_font, 1040)[:2]:
        draw.text((74, y), line, font=title_font, fill=(255, 255, 255))
        y += 82
    subtitle_font = load_font("regular", 30)
    for line in wrap(draw, subtitle, subtitle_font, 1020)[:3]:
        draw.text((76, y + 22), line, font=subtitle_font, fill=(204, 251, 241))
        y += 42
    footer_font = load_font("bold", 24)
    draw.text((76, 552), "Bibo Blog  ·  axdeshwid.github.io/bibo", font=footer_font, fill=(153, 246, 228))
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, "PNG", optimize=True)
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


def main(argv: list[str]) -> int:
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Pillow is required for this optional design tool: pip install pillow", file=sys.stderr)
        return 1
    if len(argv) < 2 or argv[1] not in ("site", "release"):
        print(__doc__)
        return 2
    if argv[1] == "site":
        make_card(
            ASSETS / "social-card.png",
            "A small language you can read",
            "Built from scratch, with a fast backend, web toolkit and SQLite. The website builds itself with Bibo.",
            "Bibo Language",
        )
        return 0
    if len(argv) < 3:
        print("Usage: python tools/make_social_card.py release <version> [subtitle]", file=sys.stderr)
        return 2
    version = argv[2]
    subtitle = argv[3] if len(argv) > 3 else "Release notes from the Bibo programming language."
    make_card(
        ASSETS / f"release-v{version}-card.png",
        f"Bibo {version}",
        subtitle,
        "Bibo Blog · Release",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
