from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

from PIL import Image


REQUIRED_STATES = {"idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a free-frame independent desktop-pet project.")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    errors: list[str] = []
    for name in ["desktop_pet.py", "desktop_pet.json", "requirements.txt", "run_pet.bat", "build_exe.ps1"]:
        if not (folder / name).is_file():
            errors.append(f"{name} is missing")
    try:
        ast.parse((folder / "desktop_pet.py").read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"desktop_pet.py is invalid: {exc}")
    try:
        config = json.loads((folder / "desktop_pet.json").read_text(encoding="utf-8"))
        states = config.get("states", {})
        missing = REQUIRED_STATES - set(states)
        if missing:
            errors.append("missing states: " + ", ".join(sorted(missing)))
        expected = (int(config["frameWidth"]), int(config["frameHeight"]))
        for state in REQUIRED_STATES & set(states):
            files = states[state].get("files", [])
            durations = states[state].get("durationsMs", [])
            if len(files) < 4 or len(files) != len(durations):
                errors.append(f"{state}: files and durations must match and contain at least 4 frames")
                continue
            for relative in files:
                path = folder / relative
                if not path.is_file():
                    errors.append(f"missing frame: {relative}")
                    continue
                with Image.open(path) as image:
                    if image.size != expected:
                        errors.append(f"{relative}: dimensions {image.size}, expected {expected}")
                    if image.mode != "RGBA":
                        errors.append(f"{relative}: mode {image.mode}, expected RGBA")
    except Exception as exc:
        errors.append(f"desktop_pet.json is invalid: {exc}")
    if errors:
        raise SystemExit("Validation failed:\n- " + "\n- ".join(errors))
    print(f"Valid free-frame standalone desktop pet: {folder}")


if __name__ == "__main__":
    main()
