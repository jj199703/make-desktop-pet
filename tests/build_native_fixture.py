from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "make-desktop-pet" / "skills" / "make-desktop-pet" / "scripts"
STATES = ["idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"]


def main() -> None:
    fixture = ROOT / "artifacts" / "native-ci"
    if fixture.exists():
        shutil.rmtree(fixture)
    frames = fixture / "frames"
    for state_index, state in enumerate(STATES):
        folder = frames / state
        folder.mkdir(parents=True)
        for frame_index in range(4):
            image = Image.new("RGBA", (96, 120), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            x = 32 + frame_index * 2
            draw.ellipse((x, 24, x + 30, 54), fill=(92, 218, 170, 255))
            draw.rectangle((x + 6, 52, x + 24, 102), fill=(52, 150 + state_index, 122, 255))
            image.save(folder / f"{frame_index + 1:03}.png")
    output = fixture / "output"
    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "package_native.py"),
            "--frames",
            str(frames),
            "--output",
            str(output),
            "--id",
            "native-ci-pet",
            "--name",
            "Native CI Pet",
            "--build",
        ],
        check=True,
    )
    subprocess.run([sys.executable, str(SCRIPTS / "validate_native.py"), str(output), "--self-test"], check=True)
    executable = output / "dist" / "native-ci-pet.exe"
    size_mib = executable.stat().st_size / 1024 / 1024
    if size_mib > 15:
        raise SystemExit(f"Native fixture EXE is unexpectedly large: {size_mib:.2f} MiB")
    print(f"Native fixture EXE: {size_mib:.2f} MiB")


if __name__ == "__main__":
    main()
