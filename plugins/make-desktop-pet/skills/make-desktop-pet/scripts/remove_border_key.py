from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path
from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Remove only border-connected chroma-key pixels.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--threshold", type=int, default=80, help="RGB Euclidean distance from sampled border key")
    parser.add_argument("--contract", type=int, default=1, help="Expand transparency inward by N pixels")
    args = parser.parse_args()
    if not 0 <= args.threshold <= 441 or not 0 <= args.contract <= 4:
        raise SystemExit("Invalid threshold or contract")

    image = Image.open(args.input).convert("RGBA")
    width, height = image.size
    source_pixels = image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()
    pixels = list(source_pixels)
    samples = [pixels[0], pixels[width - 1], pixels[(height - 1) * width], pixels[-1]]
    key = tuple(round(sum(sample[channel] for sample in samples) / len(samples)) for channel in range(3))
    limit = args.threshold * args.threshold

    def matches(index: int) -> bool:
        r, g, b, _ = pixels[index]
        return (r - key[0]) ** 2 + (g - key[1]) ** 2 + (b - key[2]) ** 2 <= limit

    background = bytearray(width * height)
    queue: deque[int] = deque()
    for x in range(width):
        for index in (x, (height - 1) * width + x):
            if not background[index] and matches(index): background[index] = 1; queue.append(index)
    for y in range(height):
        for index in (y * width, y * width + width - 1):
            if not background[index] and matches(index): background[index] = 1; queue.append(index)
    while queue:
        index = queue.popleft(); x, y = index % width, index // width
        for neighbor in ((index - 1 if x else -1), (index + 1 if x + 1 < width else -1), (index - width if y else -1), (index + width if y + 1 < height else -1)):
            if neighbor >= 0 and not background[neighbor] and matches(neighbor):
                background[neighbor] = 1; queue.append(neighbor)

    # Clear enclosed pockets of the same generated key color (for example gaps
    # between hair strands) using the same RGB metric. Skin-like hues remain
    # intact because luminance and green-channel distance keep them outside it.
    for index in range(width * height):
        if matches(index):
            background[index] = 1

    for _ in range(args.contract):
        expanded = bytearray(background)
        for index, value in enumerate(background):
            if not value: continue
            x, y = index % width, index // width
            if x: expanded[index - 1] = 1
            if x + 1 < width: expanded[index + 1] = 1
            if y: expanded[index - width] = 1
            if y + 1 < height: expanded[index + width] = 1
        background = expanded

    output = Image.new("RGBA", image.size, (0, 0, 0, 0))
    out_pixels = [(0, 0, 0, 0) if background[index] else (r, g, b, a) for index, (r, g, b, a) in enumerate(pixels)]
    output.putdata(out_pixels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)
    print(f"Wrote {args.output}; key=#{key[0]:02x}{key[1]:02x}{key[2]:02x}; removed={sum(background)}/{len(background)}")


if __name__ == "__main__":
    main()
