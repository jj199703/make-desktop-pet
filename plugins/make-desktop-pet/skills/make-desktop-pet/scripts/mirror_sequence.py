from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Mirror a transparent frame sequence horizontally.")
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    files = sorted(p for p in args.input_dir.iterdir() if p.suffix.lower() in {".png", ".webp"})
    if not files:
        raise SystemExit("No frames found")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index, path in enumerate(files, 1):
        Image.open(path).convert("RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(args.output_dir / f"{index:03}.png")
    print(f"Mirrored {len(files)} frames")


if __name__ == "__main__":
    main()
