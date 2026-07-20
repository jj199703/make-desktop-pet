from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image


FRAME_W, FRAME_H, COLS = 192, 208, 8
STATES = [
    ("idle", 6), ("running-right", 8), ("running-left", 8), ("waving", 4),
    ("jumping", 5), ("failed", 8), ("waiting", 6), ("running", 6), ("review", 6),
]


def choose(images: list[Path], count: int, loop: bool) -> list[Path]:
    if loop:
        indices = [round(i * len(images) / count) % len(images) for i in range(count)]
    elif count == 1:
        indices = [0]
    else:
        indices = [round(i * (len(images) - 1) / (count - 1)) for i in range(count)]
    return [images[index] for index in indices]


def fit_canvas(path: Path) -> Image.Image:
    source = Image.open(path).convert("RGBA")
    scale = min(FRAME_W / source.width, FRAME_H / source.height)
    size = (round(source.width * scale), round(source.height * scale))
    image = source.resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    canvas.alpha_composite(image, ((FRAME_W - size[0]) // 2, (FRAME_H - size[1]) // 2))
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(description="Downsample free-frame sequences to an optional OpenPets 8x9 atlas.")
    parser.add_argument("--source", required=True, type=Path, help="Folder containing pet.json")
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metadata = json.loads((args.source / "pet.json").read_text(encoding="utf-8"))
    pet_id = str(metadata.get("id", ""))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", pet_id):
        raise SystemExit("Invalid pet id")
    atlas = Image.new("RGBA", (FRAME_W * COLS, FRAME_H * len(STATES)), (0, 0, 0, 0))
    for row, (state, count) in enumerate(STATES):
        files = sorted((args.frames / state).glob("*.png")) or sorted((args.frames / state).glob("*.webp"))
        if len(files) < count:
            raise SystemExit(f"{state}: need at least {count} frames")
        for col, path in enumerate(choose(files, count, state in {"idle", "running-right", "running-left", "running"})):
            atlas.alpha_composite(fit_canvas(path), (col * FRAME_W, row * FRAME_H))
    args.output.mkdir(parents=True, exist_ok=True)
    atlas.save(args.output / "spritesheet.webp", "WEBP", lossless=True, method=6, exact=True)
    (args.output / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output / "preview.html").write_text("<!doctype html><meta charset='utf-8'><img src='spritesheet.webp'>", encoding="utf-8")
    print(f"Created optional OpenPets export: {args.output}")


if __name__ == "__main__":
    main()
