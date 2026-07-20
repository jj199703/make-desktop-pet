# Make Desktop Pet

[![CI](https://github.com/jj199703/make-desktop-pet/actions/workflows/ci.yml/badge.svg)](https://github.com/jj199703/make-desktop-pet/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/target-Windows-0078D4)

Turn one or more character reference images into a smooth, transparent Windows desktop pet with Codex. The generated pet can be dragged, reacts to clicks, plays ambient idle animations, lives in the system tray, and can be packaged as a standalone `.exe` without OpenPets.

> 中文说明见 [README.zh-CN.md](README.zh-CN.md).

![Mint Sprite idle demo](docs/assets/idle.gif)

The demo character above is an original fictional mascot generated for this repository. No real-person photos or private pet assets are included.

## Features

- Free-length animation sequences; 12 frames per state by default
- Per-frame timing for natural blinks, anticipation, impact, and holds
- Stable torso and ground anchors to prevent scale pumping and sprite drift
- Transparent, frameless, always-on-top PySide6 runtime
- Drag movement with mirrored left/right gait
- Click reactions, ambient actions, tray menu, pause, and reduced-motion mode
- Standalone Windows EXE packaging with PyInstaller
- Optional OpenPets-compatible export
- Environment checks, validators, preview rendering, and automated tests

## Install in Codex

### Full plugin (recommended)

```powershell
codex plugin marketplace add jj199703/make-desktop-pet
codex plugin add make-desktop-pet@make-desktop-pet
```

Restart Codex if the plugin does not appear immediately.

### Skill only

Ask Codex:

```text
Use $skill-installer to install:
https://github.com/jj199703/make-desktop-pet/tree/main/plugins/make-desktop-pet/skills/make-desktop-pet
```

## Quick start

Attach one or more reference images, then ask:

```text
Use $make-desktop-pet to turn these references into a smooth standalone Windows desktop pet and build the final EXE.
```

Codex will inspect the references, generate a canonical character sheet, author nine animation states, remove the background, stabilize scale and anchors, render previews, package the runtime, validate it, build the EXE, and smoke-test the result.

## Requirements

| Phase | Requirement |
|---|---|
| Authoring | Python 3.10+, Pillow, and an image-generation tool available to Codex |
| Runtime preview | Windows and PySide6 6.7+ |
| EXE build | Windows, PowerShell, PySide6, and PyInstaller 6.8+ |

Run the preflight checker:

```powershell
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase authoring
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase build
```

Install dependencies:

```powershell
python -m pip install -r plugins/make-desktop-pet/skills/make-desktop-pet/requirements-authoring.txt
python -m pip install -r plugins/make-desktop-pet/skills/make-desktop-pet/requirements-build.txt
```

If image generation is unavailable, the skill must stop before asset generation and clearly explain that it can only scaffold the project. It must not invent unrelated placeholder art or claim that an EXE is complete.

## Reference-image rights and privacy

You must own the supplied images or have permission from the depicted person and relevant rights holders. Do not create, publish, or redistribute a real person's likeness without their informed consent. The plugin contains no telemetry and does not bundle user references into its own source tree, but the image-generation provider selected in Codex may process uploaded references under that provider's terms. See [PRIVACY.md](PRIVACY.md).

## Repository layout

```text
.agents/plugins/marketplace.json        Marketplace catalog
plugins/make-desktop-pet/               Installable Codex plugin
  .codex-plugin/plugin.json
  skills/make-desktop-pet/              Skill, scripts, references, runtime
examples/mint-sprite/                   Original fictional example material
docs/assets/idle.gif                    Demo animation
tests/                                  Toolchain and privacy regression tests
.github/workflows/ci.yml                Windows and Linux CI
```

## Development

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python <codex-home>/skills/.system/plugin-creator/scripts/validate_plugin.py plugins/make-desktop-pet
```

The final validation command uses Codex's bundled plugin validator; its local path varies by installation.

## Limitations

- EXE builds target Windows. Frame preparation and validation can run on other operating systems.
- This is frame animation, not a rigged Live2D model.
- Generated identity and motion quality still require visual review; the workflow deliberately rejects drift and malformed poses instead of blindly packaging them.

## License

MIT. See [LICENSE](LICENSE). Third-party dependencies retain their own licenses.
