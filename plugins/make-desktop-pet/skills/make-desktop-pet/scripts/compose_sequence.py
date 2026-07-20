from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path

from PIL import Image


def values(text: str | None, count: int, default: int) -> list[int]:
    if not text:
        return [default] * count
    parsed = [int(item.strip()) for item in text.split(",")]
    if len(parsed) == 1:
        return parsed * count
    if len(parsed) != count:
        raise SystemExit(f"Expected 1 or {count} comma-separated values, got {len(parsed)}")
    return parsed


def keep_largest_component(image: Image.Image, threshold: int = 20) -> Image.Image:
    width, height = image.size
    alpha_channel = image.getchannel("A")
    alpha = list(alpha_channel.get_flattened_data() if hasattr(alpha_channel, "get_flattened_data") else alpha_channel.getdata())
    foreground = bytearray(value > threshold for value in alpha)
    visited = bytearray(width * height)
    largest: list[int] = []
    for start, active in enumerate(foreground):
        if not active or visited[start]:
            continue
        queue = deque([start]); visited[start] = 1; component: list[int] = []
        while queue:
            index = queue.popleft(); component.append(index)
            x, y = index % width, index // width
            for neighbor in (
                index - 1 if x else -1, index + 1 if x + 1 < width else -1,
                index - width if y else -1, index + width if y + 1 < height else -1,
            ):
                if neighbor >= 0 and foreground[neighbor] and not visited[neighbor]:
                    visited[neighbor] = 1; queue.append(neighbor)
        if len(component) > len(largest):
            largest = component
    mask = bytearray(width * height)
    for index in largest:
        mask[index] = 255
    result = Image.new("RGBA", image.size, (0, 0, 0, 0))
    if largest:
        result.paste(image, mask=Image.frombytes("L", image.size, bytes(mask)))
    return result


def body_anchor_x(image: Image.Image, bbox: tuple[int, int, int, int]) -> float:
    """Estimate the stable torso/dress axis, ignoring extended hands and hair."""
    alpha = image.getchannel("A")
    top = round(bbox[1] + (bbox[3] - bbox[1]) * 0.45)
    bottom = round(bbox[1] + (bbox[3] - bbox[1]) * 0.86)
    pixels = alpha.load()
    total = weighted = 0
    for y in range(max(0, top), min(image.height, bottom)):
        for x in range(image.width):
            value = pixels[x, y]
            if value > 20:
                total += value
                weighted += x * value
    return weighted / total if total else (bbox[0] + bbox[2]) / 2


def main() -> None:
    parser = argparse.ArgumentParser(description="Compose one animation sequence on a fixed canvas with authored scale and baselines.")
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--height", type=int, default=320)
    parser.add_argument("--subject-heights", help="One value or one comma-separated value per frame")
    parser.add_argument("--baselines", help="One value or one comma-separated value per frame")
    parser.add_argument("--keep-components", type=int, default=1, help="Keep N largest connected components")
    args = parser.parse_args()
    files = sorted(p for p in args.input_dir.iterdir() if p.suffix.lower() in {".png", ".webp"})
    if not files:
        raise SystemExit("No frames found")
    target_heights = values(args.subject_heights, len(files), round(args.height * 0.78))
    baselines = values(args.baselines, len(files), round(args.height * 0.94))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index, (path, target_height, baseline) in enumerate(zip(files, target_heights, baselines), 1):
        image = Image.open(path).convert("RGBA")
        if args.keep_components == 1:
            image = keep_largest_component(image)
        bbox = image.getbbox()
        if not bbox:
            raise SystemExit(f"Transparent frame: {path}")
        anchor_x = body_anchor_x(image, bbox)
        scale = target_height / (bbox[3] - bbox[1])
        scaled_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        scaled = image.resize(scaled_size, Image.Resampling.LANCZOS)
        scaled_bbox = tuple(round(value * scale) for value in bbox)
        x = round(args.width / 2 - anchor_x * scale)
        y = baseline - scaled_bbox[3]
        canvas = Image.new("RGBA", (args.width, args.height), (0, 0, 0, 0))
        canvas.paste(scaled, (x, y), scaled)
        canvas.save(args.output_dir / f"{index:03}.png")
    print(f"Composed {len(files)} frames on {args.width}x{args.height}")


if __name__ == "__main__":
    main()
