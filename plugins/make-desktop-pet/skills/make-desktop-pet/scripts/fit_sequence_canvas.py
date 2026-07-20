from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit full-cell animation frames to one fixed canvas without per-frame cropping or rescaling.")
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--height", type=int, default=320)
    args = parser.parse_args()
    files = sorted(p for p in args.input_dir.iterdir() if p.suffix.lower() in {".png", ".webp"})
    if not files:
        raise SystemExit("No PNG/WebP frames found")
    source_size = Image.open(files[0]).size
    if any(Image.open(path).size != source_size for path in files):
        raise SystemExit("All source frames must share one full-cell canvas size")
    scale = min(args.width / source_size[0], args.height / source_size[1])
    fitted_size = (round(source_size[0] * scale), round(source_size[1] * scale))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index, path in enumerate(files, 1):
        image = Image.open(path).convert("RGBA").resize(fitted_size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (args.width, args.height), (0, 0, 0, 0))
        canvas.alpha_composite(image, ((args.width - fitted_size[0]) // 2, (args.height - fitted_size[1]) // 2))
        canvas.save(args.output_dir / f"{index:03}.png")
    print(f"Fitted {len(files)} frames to {args.width}x{args.height} without per-frame normalization")


if __name__ == "__main__":
    main()
