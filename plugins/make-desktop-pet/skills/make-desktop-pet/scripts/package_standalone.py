from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from PIL import Image


STATE_ORDER = ["idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"]
EXTENSIONS = {".png", ".webp"}


def natural_key(path: Path) -> list[object]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def timings(state: str, count: int) -> list[int]:
    if state == "idle":
        profile = [350, 250, 200, 120, 70, 60, 70, 120, 250, 300, 350, 500]
        return [profile[i % len(profile)] for i in range(count)]
    per_frame = {
        "running-right": 75, "running-left": 75, "waving": 95, "jumping": 85,
        "failed": 115, "waiting": 150, "running": 100, "review": 140,
    }[state]
    result = [per_frame] * count
    if state in {"waving", "jumping", "failed", "waiting", "review"}:
        result[-1] = round(per_frame * 1.8)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Package free-length frame sequences as an independent desktop pet.")
    parser.add_argument("--source", type=Path, help="Optional folder containing pet.json")
    parser.add_argument("--id")
    parser.add_argument("--name")
    parser.add_argument("--description", default="Independent animated desktop pet")
    parser.add_argument("--frames", required=True, type=Path, help="State folders containing full-canvas transparent frames")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scale", type=float, default=0.8)
    args = parser.parse_args()

    frame_root, output = args.frames.resolve(), args.output.resolve()
    if not 0.25 <= args.scale <= 4.0:
        raise SystemExit("--scale must be between 0.25 and 4.0")
    if args.source:
        metadata = json.loads((args.source.resolve() / "pet.json").read_text(encoding="utf-8"))
    else:
        if not args.id or not args.name:
            raise SystemExit("Provide --source or both --id and --name")
        metadata = {"id": args.id, "displayName": args.name, "description": args.description}
    pet_id = str(metadata.get("id", ""))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", pet_id):
        raise SystemExit("pet.json contains an invalid id")

    output.mkdir(parents=True, exist_ok=True)
    animations = output / "animations"
    runtime = Path(__file__).resolve().parent.parent / "assets" / "standalone_runtime" / "desktop_pet.py"
    shutil.copy2(runtime, output / "desktop_pet.py")

    states: dict[str, dict[str, object]] = {}
    dimensions: tuple[int, int] | None = None
    for state in STATE_ORDER:
        source_dir = frame_root / state
        files = sorted((p for p in source_dir.iterdir() if p.suffix.lower() in EXTENSIONS), key=natural_key) if source_dir.is_dir() else []
        if len(files) < 4:
            raise SystemExit(f"{state}: expected at least 4 frames, found {len(files)}")
        target_dir = animations / state
        target_dir.mkdir(parents=True, exist_ok=True)
        paths: list[str] = []
        for index, source_file in enumerate(files, 1):
            with Image.open(source_file) as image:
                size = image.size
                if dimensions is None:
                    dimensions = size
                elif size != dimensions:
                    raise SystemExit(f"Mixed frame dimensions: {source_file} is {size}, expected {dimensions}")
                if image.mode != "RGBA":
                    raise SystemExit(f"Frame must be RGBA: {source_file}")
            target = target_dir / f"{index:03}.webp"
            Image.open(source_file).convert("RGBA").save(target, "WEBP", lossless=True, method=6, exact=True)
            paths.append(target.relative_to(output).as_posix())
        states[state] = {
            "files": paths,
            "durationsMs": timings(state, len(paths)),
            "loop": state in {"idle", "running-right", "running-left", "running"},
        }

    assert dimensions is not None
    config = {
        "id": pet_id,
        "displayName": metadata.get("displayName", pet_id),
        "description": metadata.get("description", "Independent animated desktop pet"),
        "frameWidth": dimensions[0], "frameHeight": dimensions[1], "scale": args.scale,
        "screenMargin": 24, "clickThreshold": 7, "ambientIntervalMs": 22000,
        "clickActions": ["waving", "jumping", "failed"],
        "ambientActions": ["waving", "review", "waiting"], "states": states,
    }
    (output / "desktop_pet.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "requirements.txt").write_text("PySide6>=6.7,<7\npyinstaller>=6.8,<7\n", encoding="utf-8")
    (output / "run_pet.bat").write_text("@echo off\r\ncd /d %~dp0\r\npython desktop_pet.py\r\n", encoding="utf-8")
    build_script = f'''$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") {{ throw "Standalone EXE builds require Windows." }}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {{ throw "Python 3.10 or newer is required." }}
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $root ".venv-build"
if (-not (Test-Path (Join-Path $venv "Scripts\\python.exe"))) {{ python -m venv $venv }}
$python = Join-Path $venv "Scripts\\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r (Join-Path $root "requirements.txt")
Push-Location $root
try {{
  & $python -m PyInstaller --noconfirm --clean --windowed --onefile --name "{pet_id}" --add-data "animations;animations" --add-data "desktop_pet.json;." desktop_pet.py
}} finally {{ Pop-Location }}
Write-Host "EXE created:" (Join-Path $root "dist\\{pet_id}.exe")
'''
    (output / "build_exe.ps1").write_text(build_script, encoding="utf-8")
    (output / "独立版使用说明.txt").write_text(
        "直接运行：安装 requirements.txt 后双击 run_pet.bat。\n"
        "生成独立 EXE：在 PowerShell 运行 .\\build_exe.ps1。\n"
        "操作：左键拖动；单击轮换反应；右键选择动画、低动态模式、暂停或退出。\n",
        encoding="utf-8",
    )
    print(f"Created free-frame standalone desktop pet: {output}")


if __name__ == "__main__":
    main()
