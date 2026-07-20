from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Split an equal-cell animation strip or grid in row-major order.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--frames", required=True, type=int)
    parser.add_argument("--columns", type=int)
    parser.add_argument("--rows", type=int, default=1)
    args = parser.parse_args()
    if args.frames < 1 or args.frames > 32:
        raise SystemExit("--frames must be between 1 and 32")

    columns = args.columns or args.frames
    if columns < 1 or args.rows < 1 or columns * args.rows < args.frames:
        raise SystemExit("Grid must contain at least --frames cells")
    image = Image.open(args.input).convert("RGBA")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index in range(args.frames):
        row, column = divmod(index, columns)
        left = round(column * image.width / columns)
        right = round((column + 1) * image.width / columns)
        top = round(row * image.height / args.rows)
        bottom = round((row + 1) * image.height / args.rows)
        cell = image.crop((left, top, right, bottom))
        cell.save(args.output_dir / f"{index + 1:03d}.png")
    print(f"Wrote {args.frames} frames to {args.output_dir}")


if __name__ == "__main__":
    main()
