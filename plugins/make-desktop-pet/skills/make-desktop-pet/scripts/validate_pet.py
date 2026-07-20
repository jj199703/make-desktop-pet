from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an OpenPets package.")
    parser.add_argument("pet_folder", type=Path)
    args = parser.parse_args()
    folder = args.pet_folder.resolve()
    errors: list[str] = []

    try:
        metadata = json.loads((folder / "pet.json").read_text(encoding="utf-8"))
        pet_id = metadata.get("id")
        if not isinstance(pet_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", pet_id) or pet_id == "builtin":
            errors.append("pet.json id is invalid")
        if not isinstance(metadata.get("displayName"), str) or not metadata["displayName"].strip() or len(metadata["displayName"]) > 80:
            errors.append("displayName must contain 1-80 characters")
        if not isinstance(metadata.get("description"), str) or not metadata["description"].strip() or len(metadata["description"]) > 500:
            errors.append("description must contain 1-500 characters")
        if metadata.get("spritesheetPath") != "spritesheet.webp":
            errors.append("spritesheetPath must be spritesheet.webp")
    except Exception as exc:
        errors.append(f"Cannot read pet.json: {exc}")

    try:
        atlas = Image.open(folder / "spritesheet.webp").convert("RGBA")
        if atlas.size != (1536, 1872):
            errors.append(f"spritesheet dimensions are {atlas.size}, expected (1536, 1872)")
        pixels = atlas.get_flattened_data() if hasattr(atlas, "get_flattened_data") else atlas.getdata()
        residue = sum(1 for r, g, b, a in pixels if a == 0 and (r or g or b))
        if residue:
            errors.append(f"{residue} transparent pixels retain RGB residue")
    except Exception as exc:
        errors.append(f"Cannot read spritesheet.webp: {exc}")

    if not (folder / "preview.html").is_file():
        errors.append("preview.html is missing")
    if errors:
        raise SystemExit("Validation failed:\n- " + "\n- ".join(errors))
    print(f"Valid OpenPets package: {folder}")


if __name__ == "__main__":
    main()
