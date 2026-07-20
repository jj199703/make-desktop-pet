from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image


REQUIRED_STATES = {"idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a native desktop-pet build project and optional EXE.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--self-test", action="store_true", help="Run the built EXE's embedded asset self-test")
    args = parser.parse_args()
    folder = args.folder.resolve()
    build_root = folder / "native-build"
    bundle = build_root / "pet_bundle"
    errors: list[str] = []
    for relative in ("Cargo.toml", "src/main.rs", "pet_bundle/desktop_pet.json"):
        if not (build_root / relative).is_file():
            errors.append(f"native-build/{relative} is missing")
    if not (folder / "build_exe.ps1").is_file():
        errors.append("build_exe.ps1 is missing")
    try:
        config = json.loads((bundle / "desktop_pet.json").read_text(encoding="utf-8"))
        states = config.get("states", {})
        missing = REQUIRED_STATES - set(states)
        if missing:
            errors.append("missing states: " + ", ".join(sorted(missing)))
        expected = (int(config["frameWidth"]), int(config["frameHeight"]))
        for state in REQUIRED_STATES & set(states):
            spec = states[state]
            if spec.get("mirrorOf"):
                if spec["mirrorOf"] not in states:
                    errors.append(f"{state}: mirror source is missing")
                continue
            files = spec.get("files", [])
            durations = spec.get("durationsMs", [])
            if len(files) < 4 or len(files) != len(durations):
                errors.append(f"{state}: files and durations must match and contain at least 4 frames")
                continue
            for relative in files:
                path = bundle / relative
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
        config = {}
    if args.self_test and not errors:
        executable = folder / "dist" / f"{config['id']}.exe"
        if not executable.is_file():
            errors.append(f"built EXE is missing: {executable}")
        else:
            result = subprocess.run([str(executable), "--self-test"], check=False)
            if result.returncode != 0:
                errors.append(f"EXE self-test failed with exit code {result.returncode}")
    if errors:
        raise SystemExit("Validation failed:\n- " + "\n- ".join(errors))
    print(f"Valid native desktop pet: {folder}")


if __name__ == "__main__":
    main()
