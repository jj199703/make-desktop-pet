from __future__ import annotations

import argparse
import json
import re
from collections import deque
from pathlib import Path
from PIL import Image

FRAME_W, FRAME_H, COLS = 192, 208, 8
STATES = [
    ("idle", 6, 5500),
    ("running-right", 8, 1060),
    ("running-left", 8, 1060),
    ("waving", 4, 700),
    ("jumping", 5, 840),
    ("failed", 8, 1220),
    ("waiting", 6, 1010),
    ("running", 6, 820),
    ("review", 6, 1030),
]
EXTENSIONS = {".png", ".webp"}


def natural_key(path: Path) -> list[object]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def normalize(source: Path, padding: int) -> Image.Image:
    image = Image.open(source).convert("RGBA")
    image = keep_largest_component(image)
    bbox = image.getbbox()
    if bbox is None:
        raise ValueError(f"Frame is fully transparent: {source}")
    image = image.crop(bbox)
    max_w, max_h = FRAME_W - padding * 2, FRAME_H - padding * 2
    scale = min(max_w / image.width, max_h / image.height, 1.0)
    if scale < 1:
        image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    x = (FRAME_W - image.width) // 2
    y = FRAME_H - padding - image.height
    canvas.alpha_composite(image, (x, y))
    pixels = canvas.load()
    for py in range(FRAME_H):
        for px in range(FRAME_W):
            if pixels[px, py][3] == 0:
                pixels[px, py] = (0, 0, 0, 0)
    return canvas


def keep_largest_component(image: Image.Image, alpha_threshold: int = 24) -> Image.Image:
    """Remove detached symbols/particles while retaining the character silhouette."""
    width, height = image.size
    alpha = image.getchannel("A")
    alpha_values = alpha.get_flattened_data() if hasattr(alpha, "get_flattened_data") else alpha.getdata()
    foreground = bytearray(1 if value > alpha_threshold else 0 for value in alpha_values)
    visited = bytearray(width * height)
    largest: list[int] = []
    for start, value in enumerate(foreground):
        if not value or visited[start]:
            continue
        queue = deque([start])
        visited[start] = 1
        component: list[int] = []
        while queue:
            index = queue.popleft()
            component.append(index)
            x, y = index % width, index // width
            if x and foreground[index - 1] and not visited[index - 1]:
                visited[index - 1] = 1; queue.append(index - 1)
            if x + 1 < width and foreground[index + 1] and not visited[index + 1]:
                visited[index + 1] = 1; queue.append(index + 1)
            if y and foreground[index - width] and not visited[index - width]:
                visited[index - width] = 1; queue.append(index - width)
            if y + 1 < height and foreground[index + width] and not visited[index + width]:
                visited[index + width] = 1; queue.append(index + width)
        if len(component) > len(largest):
            largest = component
    if not largest:
        return image
    keep = bytearray(width * height)
    for index in largest:
        keep[index] = 255
    mask = Image.frombytes("L", (width, height), bytes(keep))
    cleaned = Image.new("RGBA", image.size, (0, 0, 0, 0))
    cleaned.paste(image, mask=mask)
    return cleaned


def preview_html(name: str) -> str:
    rows = "\n".join(
        f'<section><h2>{state}</h2><div class="sprite s{row}"></div><span>{frames} frames · {duration} ms</span></section>'
        for row, (state, frames, duration) in enumerate(STATES)
    )
    rules = "\n".join(
        f'.s{row}{{--y:-{row * FRAME_H}px;--frames:{frames};--duration:{duration}ms}}'
        for row, (_, frames, duration) in enumerate(STATES)
    )
    return f'''<!doctype html><meta charset="utf-8"><title>{name} animation preview</title>
<style>
:root{{color-scheme:dark}}body{{margin:0;padding:32px;font:14px system-ui;background:#15171c;color:#f7f7f8}}h1{{margin:0 0 24px}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}}section{{display:grid;place-items:center;padding:16px;border:1px solid #343842;border-radius:16px;background:#20232a}}h2{{margin:0 0 8px;font-size:15px}}span{{color:#aeb4c0}}.sprite{{width:{FRAME_W}px;height:{FRAME_H}px;background-image:url(spritesheet.webp);background-size:{FRAME_W * COLS}px {FRAME_H * len(STATES)}px;background-position:0 var(--y);animation:play var(--duration) steps(var(--frames)) infinite}}@keyframes play{{to{{background-position:calc(-{FRAME_W}px * var(--frames)) var(--y)}}}}{rules}
</style><h1>{name}</h1><main>{rows}</main>'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble an OpenPets 8x9 spritesheet and package.")
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--padding", type=int, default=4)
    args = parser.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", args.id) or args.id == "builtin":
        raise SystemExit("Invalid pet id")
    if not 0 <= args.padding <= 32:
        raise SystemExit("--padding must be between 0 and 32")

    atlas = Image.new("RGBA", (FRAME_W * COLS, FRAME_H * len(STATES)), (0, 0, 0, 0))
    for row, (state, required, _) in enumerate(STATES):
        state_dir = args.frames / state
        files = sorted((p for p in state_dir.iterdir() if p.suffix.lower() in EXTENSIONS), key=natural_key) if state_dir.is_dir() else []
        if len(files) != required:
            raise SystemExit(f"{state}: expected {required} PNG/WebP frames, found {len(files)}")
        for col, source in enumerate(files):
            atlas.alpha_composite(normalize(source, args.padding), (col * FRAME_W, row * FRAME_H))

    args.output.mkdir(parents=True, exist_ok=True)
    atlas.save(args.output / "spritesheet.webp", "WEBP", lossless=True, method=6, exact=True)
    metadata = {"id": args.id, "displayName": args.name, "description": args.description, "spritesheetPath": "spritesheet.webp"}
    (args.output / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output / "preview.html").write_text(preview_html(args.name), encoding="utf-8")
    print(f"Created {args.output} ({atlas.width}x{atlas.height})")


if __name__ == "__main__":
    main()
