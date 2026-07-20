from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "make-desktop-pet"
SKILL = PLUGIN / "skills" / "make-desktop-pet"
SCRIPTS = SKILL / "scripts"
STATES = ["idle", "running-right", "running-left", "waving", "jumping", "failed", "waiting", "running", "review"]


class ToolchainTests(unittest.TestCase):
    def test_manifest_and_marketplace(self) -> None:
        manifest = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "make-desktop-pet")
        self.assertEqual(manifest["version"], "1.1.0")
        self.assertEqual(market["plugins"][0]["source"]["path"], "./plugins/make-desktop-pet")
        for relative in ("./assets/icon.png", "./assets/logo.png", "./assets/demo.png"):
            self.assertTrue((PLUGIN / relative.removeprefix("./")).is_file())

    def test_python_sources_compile(self) -> None:
        sources = list(SCRIPTS.glob("*.py")) + [SKILL / "assets" / "standalone_runtime" / "desktop_pet.py"]
        subprocess.run([sys.executable, "-m", "py_compile", *map(str, sources)], check=True)

    def test_authoring_environment_check(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_environment.py"), "--phase", "authoring", "--json"],
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(result.stdout)
        self.assertTrue(payload["pythonSupported"])
        self.assertTrue(payload["pillow"])

    def test_package_and_validate_synthetic_pet(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frames = root / "frames"
            for state_index, state in enumerate(STATES):
                folder = frames / state
                folder.mkdir(parents=True)
                for frame_index in range(4):
                    image = Image.new("RGBA", (96, 120), (0, 0, 0, 0))
                    draw = ImageDraw.Draw(image)
                    x = 34 + frame_index
                    draw.ellipse((x, 30, x + 28, 58), fill=(80, 210, 160, 255))
                    draw.rectangle((x + 6, 56, x + 22, 100), fill=(60, 160 + state_index, 130, 255))
                    image.save(folder / f"{frame_index + 1:03}.png")
            output = root / "standalone"
            subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "package_standalone.py"),
                    "--frames", str(frames), "--output", str(output),
                    "--id", "ci-pet", "--name", "CI Pet",
                ],
                check=True,
            )
            subprocess.run([sys.executable, str(SCRIPTS / "validate_standalone.py"), str(output)], check=True)
            config = json.loads((output / "desktop_pet.json").read_text(encoding="utf-8"))
            self.assertEqual(set(config["states"]), set(STATES))
            self.assertTrue(all(len(value["files"]) == 4 for value in config["states"].values()))

    def test_package_and_validate_native_pet(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frames = root / "frames"
            for state_index, state in enumerate(STATES):
                folder = frames / state
                folder.mkdir(parents=True)
                for frame_index in range(4):
                    image = Image.new("RGBA", (96, 120), (0, 0, 0, 0))
                    draw = ImageDraw.Draw(image)
                    x = 34 + frame_index
                    draw.ellipse((x, 30, x + 28, 58), fill=(80, 210, 160, 255))
                    draw.rectangle((x + 6, 56, x + 22, 100), fill=(60, 160 + state_index, 130, 255))
                    image.save(folder / f"{frame_index + 1:03}.png")
            output = root / "native"
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "package_native.py"),
                    "--frames",
                    str(frames),
                    "--output",
                    str(output),
                    "--id",
                    "ci-native-pet",
                    "--name",
                    "CI Native Pet",
                ],
                check=True,
            )
            subprocess.run([sys.executable, str(SCRIPTS / "validate_native.py"), str(output)], check=True)
            config = json.loads((output / "native-build" / "pet_bundle" / "desktop_pet.json").read_text(encoding="utf-8"))
            self.assertEqual(set(config["states"]), set(STATES))
            self.assertEqual(config["states"]["running-left"]["mirrorOf"], "running-right")
            self.assertEqual(config["states"]["running-left"]["files"], [])
            self.assertTrue((output / "native-build" / "src" / "main.rs").is_file())

    def test_repository_contains_no_private_reference_material(self) -> None:
        forbidden_path_fragments = {"user-references", "private-photos", "source-sheets"}
        for path in ROOT.rglob("*"):
            if ".git" in path.parts or not path.is_file():
                continue
            lowered = path.as_posix().lower()
            for forbidden in forbidden_path_fragments:
                self.assertNotIn(forbidden, lowered)
            if path.suffix.lower() in {".jpg", ".jpeg", ".heic"}:
                self.fail(f"Private-reference image type is not allowed: {path}")
            if path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".txt"}:
                text = path.read_text(encoding="utf-8").lower()
                self.assertNotIn("c:\\users\\", text)


if __name__ == "__main__":
    unittest.main()
