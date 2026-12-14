"""Use a shared palette so the background colors remain stable between frames."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
base = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build"
source = base / "composite" / "%03d.png"
target = ROOT / "preview" / "microsix-n10.gif"
filters = (
    "split[a][b];[a]palettegen=max_colors=220:stats_mode=full[p];"
    "[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
)
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "warning",
        "-y",
        "-framerate",
        "25/2",
        "-i",
        str(source),
        "-filter_complex",
        filters,
        "-loop",
        "0",
        str(target),
    ],
    check=True,
)
print(target.name, target.stat().st_size, "bytes")
