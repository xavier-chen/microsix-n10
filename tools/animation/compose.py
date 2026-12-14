# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Label the rendered PNG sequence with its commanded joint positions."""

from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = (
    Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ROOT / "build"
)
SCALE, WIDTH, HEIGHT = 3, 306, 568
BG, FG, FAINT, RULE, ACCENT = "#11232f", "#f3f8f9", "#accecf", "#37515f", "#62e2c3"


@lru_cache(None)
def font(size, style):
    name, index, fallback = {
        "title": ("Avenir Next", 0, "DejaVuSans-Bold.ttf"),
        "label": ("Avenir Next", 2, "DejaVuSans.ttf"),
        "num": ("Menlo", 0, "DejaVuSansMono.ttf"),
    }[style]
    family = Path("/System/Library/Fonts") / (name + ".ttc")
    if family.exists():
        return ImageFont.truetype(str(family), size * SCALE, index=index)
    return ImageFont.truetype(fallback, size * SCALE)


def panel(angles, limits):
    im = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), BG)
    d = ImageDraw.Draw(im)

    def xy(x, y):
        return round(SCALE * x), round(SCALE * y)

    def line(x, y, x2, y2, color=RULE, width=1):
        d.line([xy(x, y), xy(x2, y2)], fill=color, width=round(SCALE * width))

    def dot(x, y, radius, color):
        d.ellipse([xy(x - radius, y - radius), xy(x + radius, y + radius)], fill=color)

    def text(x, y, s, size, style="label", color=FG, anchor="lm"):
        d.text(xy(x, y), s, font=font(size, style), fill=color, anchor=anchor)

    left, right = 29, WIDTH - 29
    text(left, 56, "MicroSix", 37, "title")
    text(right, 56, "N10", 37, "title", ACCENT, "rm")
    text(left + 1, 96, "6-AXIS DESKTOP ARM", 15, "num", FAINT)
    line(left, 133, right, 133)
    text(left, 168, "JOINT POSITION", 15)
    text(right, 168, "DEG", 14, "num", FAINT, "rm")

    for n, (angle, (lo, hi)) in enumerate(zip(angles, limits)):
        y = 215 + 45 * n
        x0, x1 = 74, 207
        zero = x0 + (x1 - x0) * (-lo) / (hi - lo)
        x = x0 + (x1 - x0) * (angle - lo) / (hi - lo)
        text(left, y, f"J{n + 1}", 18, "num")
        line(x0, y, x1, y, RULE, 3)
        line(zero, y - 6, zero, y + 6, FAINT)
        line(zero, y, x, y, ACCENT, 3)
        dot(x, y, 5, ACCENT)
        value = int(round(angle))
        text(right, y, f"{value:+d}°" if value else "0°", 19, "num", FG, "rm")
    line(left, 483, right, 483)
    dot(left + 6, 524, 5, ACCENT)
    text(left + 23, 524, "CAD", 15, "num", ACCENT)
    text(right, 524, "12 V  /  CAN", 15, "num", FAINT, "rm")
    return im.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def compose():
    data = np.load(BASE / "motion.npz")
    out = BASE / "composite"
    out.mkdir(exist_ok=True)
    frames = BASE / ("draft" if "--draft" in sys.argv else "frames")
    ids = [0, 34, 70, 102] if "--draft" in sys.argv else range(len(data["angle"]))
    previous = None
    for i in ids:
        name = f"{i:03d}.png"
        with Image.open(frames / name) as im:
            result = Image.new("RGB", (WIDTH + im.width, HEIGHT))
            result.paste(panel(data["angle"][i], data["limits"]))
            result.paste(im, (WIDTH, 0))
            scaled = result.resize((952, 514), Image.Resampling.LANCZOS)
            pixels = np.asarray(scaled, dtype=np.int16)
            # Ignore tiny shading fluctuations on the stationary studio backdrop.
            if previous is not None:
                stable = np.max(abs(pixels - previous), axis=2) < 5
                pixels[stable] = previous[stable]
            previous = pixels
            Image.fromarray(pixels.astype("uint8")).save(out / name, compress_level=1)


if __name__ == "__main__":
    compose()
