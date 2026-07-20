from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image


STATE_ORDER = ["idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"]
EXTENSIONS = {".png", ".webp"}


def natural_key(path: Path) -> list[object]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def timings(state: str, count: int) -> list[int]:
    if state == "idle":
        profile = [350, 250, 200, 120, 70, 60, 70, 120, 250, 300, 350, 500]
        return [profile[index % len(profile)] for index in range(count)]
    per_frame = {
        "running-right": 75,
        "running-left": 75,
        "waving": 95,
        "jumping": 85,
        "failed": 115,
        "waiting": 150,
        "running": 100,
        "review": 140,
    }[state]
    values = [per_frame] * count
    if state in {"waving", "jumping", "failed", "waiting", "review"}:
        values[-1] = round(per_frame * 1.8)
    return values


def load_metadata(args: argparse.Namespace) -> dict[str, str]:
    if args.source:
        metadata = json.loads((args.source.resolve() / "pet.json").read_text(encoding="utf-8"))
    else:
        if not args.id or not args.name:
            raise SystemExit("Provide --source or both --id and --name")
        metadata = {"id": args.id, "displayName": args.name, "description": args.description}
    pet_id = str(metadata.get("id", ""))
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", pet_id):
        raise SystemExit("pet.json contains an invalid id")
    return metadata


def write_build_script(output: Path, pet_id: str) -> None:
    script = f'''$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") {{ throw "Native EXE builds require Windows." }}
$cargoBin = Join-Path $env:USERPROFILE ".cargo/bin"
if ((Test-Path (Join-Path $cargoBin "cargo.exe")) -and -not ($env:Path -split ';' | Where-Object {{ $_ -eq $cargoBin }})) {{ $env:Path = $cargoBin + ';' + $env:Path }}
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {{ throw "Rust is missing. Install it with: winget install Rustlang.Rustup" }}
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$project = Join-Path $root "native-build"
$cargoTarget = Join-Path $env:LOCALAPPDATA "MakeDesktopPet/cargo-target"
$env:CARGO_TARGET_DIR = $cargoTarget
$vswhere = Join-Path ${{env:ProgramFiles(x86)}} "Microsoft Visual Studio/Installer/vswhere.exe"
if (-not (Test-Path $vswhere)) {{ throw "MSVC Build Tools are missing. Install Visual Studio Build Tools with the C++ workload." }}
$vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) {{ throw "MSVC C++ tools were not found. Add the Desktop development with C++ workload." }}
$devcmd = Join-Path $vs "Common7/Tools/VsDevCmd.bat"
$command = 'call "' + $devcmd + '" -arch=amd64 -host_arch=amd64 && cargo build --release --locked'
Push-Location $project
try {{
  & cmd.exe /d /s /c $command
  if ($LASTEXITCODE -ne 0) {{ throw "cargo build failed with exit code $LASTEXITCODE" }}
}} finally {{ Pop-Location }}
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$source = Join-Path $cargoTarget "release/make-desktop-pet-native.exe"
$target = Join-Path $dist "{pet_id}.exe"
Copy-Item -Force $source $target
Write-Host "EXE created:" $target
'''
    (output / "build_exe.ps1").write_text(script, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Package animation frames into a compact native Windows desktop-pet EXE project.")
    parser.add_argument("--source", type=Path, help="Optional folder containing pet.json")
    parser.add_argument("--id")
    parser.add_argument("--name")
    parser.add_argument("--description", default="Independent native animated desktop pet")
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scale", type=float, default=0.8)
    parser.add_argument("--quality", type=int, default=90, help="WebP quality from 1 to 100")
    parser.add_argument("--webp-method", type=int, default=4, help="WebP effort from 0 (fast) to 6 (smallest)")
    parser.add_argument("--lossless", action="store_true", help="Use larger lossless WebP frames")
    parser.add_argument("--force", action="store_true", help="Replace a previous generated native-build folder")
    parser.add_argument("--build", action="store_true", help="Build the final EXE after packaging")
    args = parser.parse_args()

    if not 0.25 <= args.scale <= 4.0:
        raise SystemExit("--scale must be between 0.25 and 4.0")
    if not 1 <= args.quality <= 100:
        raise SystemExit("--quality must be between 1 and 100")
    if not 0 <= args.webp_method <= 6:
        raise SystemExit("--webp-method must be between 0 and 6")

    frame_root = args.frames.resolve()
    output = args.output.resolve()
    metadata = load_metadata(args)
    pet_id = str(metadata["id"])
    runtime_template = Path(__file__).resolve().parent.parent / "assets" / "native_runtime"
    build_root = output / "native-build"
    if build_root.exists():
        if not args.force:
            raise SystemExit(f"{build_root} already exists; pass --force to replace generated build files")
        if build_root.parent != output:
            raise SystemExit("Refusing to replace a build folder outside the requested output")
        shutil.rmtree(build_root)
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(runtime_template, build_root)
    bundle = build_root / "pet_bundle"
    animations = bundle / "animations"
    animations.mkdir(parents=True)

    states: dict[str, dict[str, object]] = {}
    dimensions: tuple[int, int] | None = None
    right_count = 0
    for state in STATE_ORDER:
        source_dir = frame_root / state
        files = sorted((path for path in source_dir.iterdir() if path.suffix.lower() in EXTENSIONS), key=natural_key) if source_dir.is_dir() else []
        if len(files) < 4:
            raise SystemExit(f"{state}: expected at least 4 frames, found {len(files)}")
        if state == "running-left":
            states[state] = {
                "files": [],
                "durationsMs": timings(state, right_count),
                "loop": True,
                "mirrorOf": "running-right",
            }
            continue
        target_dir = animations / state
        target_dir.mkdir(parents=True)
        relative_files: list[str] = []
        for index, source_file in enumerate(files, 1):
            with Image.open(source_file) as source_image:
                size = source_image.size
                if dimensions is None:
                    dimensions = size
                elif size != dimensions:
                    raise SystemExit(f"Mixed frame dimensions: {source_file} is {size}, expected {dimensions}")
                if source_image.mode != "RGBA":
                    raise SystemExit(f"Frame must be RGBA: {source_file}")
                image = source_image.copy()
            target = target_dir / f"{index:03}.webp"
            image.save(target, "WEBP", lossless=args.lossless, quality=args.quality, method=args.webp_method, exact=True)
            relative_files.append(target.relative_to(bundle).as_posix())
        if state == "running-right":
            right_count = len(relative_files)
        states[state] = {
            "files": relative_files,
            "durationsMs": timings(state, len(relative_files)),
            "loop": state in {"idle", "running-right", "running"},
        }

    assert dimensions is not None
    config = {
        "id": pet_id,
        "displayName": metadata.get("displayName", pet_id),
        "description": metadata.get("description", "Independent native animated desktop pet"),
        "frameWidth": dimensions[0],
        "frameHeight": dimensions[1],
        "scale": args.scale,
        "screenMargin": 24,
        "clickThreshold": 7,
        "ambientIntervalMs": 22000,
        "clickActions": ["waving", "jumping", "failed"],
        "ambientActions": ["waving", "review", "waiting"],
        "states": states,
    }
    (bundle / "desktop_pet.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_build_script(output, pet_id)
    (output / "使用说明.txt").write_text(
        "运行 build_exe.ps1 生成原生 Windows EXE。最终 EXE 不需要 Python、PySide6、PyInstaller 或 OpenPets。\n"
        "操作：左键拖动；单击轮换反应；右键选择动作、低动态模式、暂停或退出。\n",
        encoding="utf-8",
    )
    print(f"Created native desktop-pet project: {output}")
    if args.build:
        if sys.platform != "win32":
            raise SystemExit("--build requires Windows; the generated project can be built later on Windows")
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(output / "build_exe.ps1")],
            check=True,
        )


if __name__ == "__main__":
    main()
