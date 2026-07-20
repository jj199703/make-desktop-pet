from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw


STATE_ORDER = ["idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Render contact sheets plus animated WebP and GIF previews.")
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--states",
        default=",".join(STATE_ORDER),
        help="Comma-separated states to render (default: all desktop-pet states)",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text(encoding="utf-8")) if args.config else None
    thumb = (128, 160)
    rows: list[tuple[str, list[Image.Image]]] = []
    max_frames = 0
    selected_states = [state.strip() for state in args.states.split(",") if state.strip()]
    unknown = sorted(set(selected_states) - set(STATE_ORDER))
    if unknown:
        raise SystemExit(f"Unknown states: {', '.join(unknown)}")
    for state in selected_states:
        files = sorted((args.frames / state).glob("*.png")) or sorted((args.frames / state).glob("*.webp"))
        images = [Image.open(path).convert("RGBA") for path in files]
        if not images:
            raise SystemExit(f"No frames for {state}")
        rows.append((state, images)); max_frames = max(max_frames, len(images))
        durations = [100] * len(images)
        if config:
            durations = list(config["states"][state]["durationsMs"])
        images[0].save(
            args.output / f"{state}.webp", "WEBP", save_all=True, append_images=images[1:],
            duration=durations, loop=0, lossless=True, method=6,
        )
        gif_frames: list[Image.Image] = []
        for image in images:
            background = Image.new("RGBA", image.size, (30, 34, 42, 255))
            background.alpha_composite(image)
            gif_frames.append(background.convert("P", palette=Image.Palette.ADAPTIVE))
        gif_frames[0].save(
            args.output / f"{state}.gif", "GIF", save_all=True, append_images=gif_frames[1:],
            duration=durations, loop=0, disposal=2,
        )
    label_w = 130
    sheet = Image.new("RGBA", (label_w + max_frames * thumb[0], len(rows) * thumb[1]), (26, 29, 36, 255))
    draw = ImageDraw.Draw(sheet)
    for row, (state, images) in enumerate(rows):
        draw.text((8, row * thumb[1] + 8), state, fill=(235, 238, 244, 255))
        for col, image in enumerate(images):
            fitted = image.copy(); fitted.thumbnail(thumb, Image.Resampling.LANCZOS)
            x = label_w + col * thumb[0] + (thumb[0] - fitted.width) // 2
            y = row * thumb[1] + (thumb[1] - fitted.height) // 2
            sheet.alpha_composite(fitted, (x, y))
    sheet.save(args.output / "contact-sheet.png")
    print(f"Created previews in {args.output}")


if __name__ == "__main__":
    main()
