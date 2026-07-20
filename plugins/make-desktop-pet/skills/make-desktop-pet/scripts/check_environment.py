from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


MIN_PYTHON = (3, 10)


def module_version(name: str) -> str | None:
    if importlib.util.find_spec(name) is None:
        return None
    module = __import__(name)
    return str(getattr(module, "__version__", "installed"))


def command_version(command: str, argument: str = "--version") -> str | None:
    executable = shutil.which(command)
    if not executable and platform.system() == "Windows":
        candidate = Path.home() / ".cargo" / "bin" / f"{command}.exe"
        executable = str(candidate) if candidate.is_file() else None
    if not executable:
        return None
    try:
        result = subprocess.run([executable, argument], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return "installed"
    return (result.stdout or result.stderr).strip().splitlines()[0]


def find_msvc() -> str | None:
    if platform.system() != "Windows":
        return None
    program_files_x86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    vswhere = program_files_x86 / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    if not vswhere.is_file():
        return None
    result = subprocess.run(
        [str(vswhere), "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Make Desktop Pet authoring, runtime, and EXE build requirements.")
    parser.add_argument(
        "--phase",
        choices=("authoring", "native-build", "pyside-runtime", "pyside-build"),
        default="authoring",
    )
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    windows = platform.system() == "Windows"
    checks = {
        "platform": platform.system(),
        "windows": windows,
        "python": platform.python_version(),
        "pythonSupported": sys.version_info >= MIN_PYTHON,
        "pillow": module_version("PIL"),
        "pyside6": module_version("PySide6"),
        "pyinstaller": module_version("PyInstaller"),
        "rustc": command_version("rustc"),
        "cargo": command_version("cargo"),
        "msvc": find_msvc(),
        "powershell": shutil.which("powershell") or shutil.which("pwsh"),
    }

    required = ["pythonSupported", "pillow"]
    if args.phase in {"pyside-runtime", "pyside-build"}:
        required.append("pyside6")
    if args.phase == "pyside-build":
        required.extend(("windows", "pyinstaller", "powershell"))
    if args.phase == "native-build":
        required.extend(("windows", "rustc", "cargo", "msvc", "powershell"))
    missing = [name for name in required if not checks[name]]
    checks["phase"] = args.phase
    checks["ok"] = not missing
    checks["missing"] = missing

    if args.as_json:
        print(json.dumps(checks, ensure_ascii=False, indent=2))
    else:
        print(f"Platform: {checks['platform']} | Python: {checks['python']}")
        print(f"Pillow: {checks['pillow'] or 'missing'}")
        print(f"PySide6: {checks['pyside6'] or 'missing'}")
        print(f"PyInstaller: {checks['pyinstaller'] or 'missing'}")
        print(f"Rust: {checks['rustc'] or 'missing'}")
        print(f"Cargo: {checks['cargo'] or 'missing'}")
        print(f"MSVC Build Tools: {checks['msvc'] or 'missing'}")
        if not windows:
            print("Windows EXE building is unavailable on this platform; authoring and frame validation may still work.")
        if missing:
            print("Missing requirements: " + ", ".join(missing))
            print("Install authoring dependencies with: python -m pip install -r requirements-authoring.txt")
            if args.phase == "native-build":
                print("Install Rust with: winget install --id Rustlang.Rustup --exact")
                print("Install MSVC Build Tools with the Desktop development with C++ workload.")
            else:
                print("Install PySide fallback dependencies with: python -m pip install -r requirements-build.txt")
        else:
            print(f"Environment is ready for the {args.phase} phase.")
    raise SystemExit(0 if not missing else 1)


if __name__ == "__main__":
    main()
