from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys


MIN_PYTHON = (3, 10)


def module_version(name: str) -> str | None:
    if importlib.util.find_spec(name) is None:
        return None
    module = __import__(name)
    return str(getattr(module, "__version__", "installed"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Make Desktop Pet authoring, runtime, and EXE build requirements.")
    parser.add_argument("--phase", choices=("authoring", "runtime", "build"), default="authoring")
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
        "powershell": shutil.which("powershell") or shutil.which("pwsh"),
    }

    required = ["pythonSupported", "pillow"]
    if args.phase in {"runtime", "build"}:
        required.append("pyside6")
    if args.phase == "build":
        required.extend(("windows", "pyinstaller", "powershell"))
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
        if not windows:
            print("Windows EXE building is unavailable on this platform; authoring and frame validation may still work.")
        if missing:
            print("Missing requirements: " + ", ".join(missing))
            print("Install authoring dependencies with: python -m pip install -r requirements-authoring.txt")
            print("Install build dependencies with: python -m pip install -r requirements-build.txt")
        else:
            print(f"Environment is ready for the {args.phase} phase.")
    raise SystemExit(0 if not missing else 1)


if __name__ == "__main__":
    main()
