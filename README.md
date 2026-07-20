# Make Desktop Pet

[![CI](https://github.com/jj199703/make-desktop-pet/actions/workflows/ci.yml/badge.svg)](https://github.com/jj199703/make-desktop-pet/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/target-Windows-0078D4)

Turn one or more character reference images into a smooth, transparent Windows desktop pet with Codex. The default deliverable is a compact native Rust/Win32 executable: it can be dragged, reacts to clicks, plays ambient animations, and lives in the system tray without requiring Python, Qt, OpenPets, or a WebView on the recipient's computer.

> 中文说明见 [README.zh-CN.md](README.zh-CN.md).

![Mint Sprite idle demo](docs/assets/idle.gif)

The demo character is an original fictional mascot generated for this repository. No real-person photos or private pet assets are included.

## Features

- Free-length animation sequences; 12 frames per state by default
- Per-frame timing for blinks, anticipation, impact, and holds
- Stable torso and ground anchors to prevent scale pumping and sprite drift
- Native transparent, always-on-top Win32 runtime written in Rust
- Lazy state decoding and embedded WebP frames for a smaller executable and lower startup memory
- Drag movement with runtime-mirrored left/right gait
- Click reactions, ambient actions, tray menu, remembered position, pause, and reduced-motion mode
- Optional PySide6/PyInstaller fallback and optional OpenPets export
- Environment checks, validators, previews, automated tests, and a real Windows EXE CI smoke test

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

Codex will inspect the references, create a canonical design, author and stabilize nine animation states, render timed previews, package the native runtime, build the EXE, and smoke-test its embedded assets.

## Requirements

| Phase | Requirement |
|---|---|
| Asset authoring | Python 3.10+, Pillow, and an image-generation tool available to Codex |
| Native EXE build | Windows 10/11, PowerShell, Rust stable, Visual Studio 2022 Build Tools with Desktop development with C++ |
| Final EXE runtime | Windows 10/11 only; no Python, Rust, Qt, OpenPets, or installer required |
| PySide fallback | Python 3.10+, PySide6 6.7+, PyInstaller 6.8+ |

Run the preflight checks:

```powershell
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase authoring
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase native-build
```

Install authoring and native build dependencies:

```powershell
python -m pip install -r plugins/make-desktop-pet/skills/make-desktop-pet/requirements-authoring.txt
winget install --id Rustlang.Rustup --exact
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --override "--wait --quiet --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

The build tools are only needed by the creator. People receiving the generated EXE do not need them.

If image generation is unavailable, the skill must stop before asset generation and clearly explain that it can only scaffold the project. It must not invent unrelated placeholder art or claim that an EXE is complete.

## Reference-image rights and privacy

You must own the supplied images or have permission from the depicted person and relevant rights holders. Do not create, publish, or redistribute a real person's likeness without their informed consent. The plugin contains no telemetry and does not bundle user references into its source tree, but the image-generation provider selected in Codex may process uploaded references under that provider's terms. See [PRIVACY.md](PRIVACY.md).

## Repository layout

```text
.agents/plugins/marketplace.json        Marketplace catalog
plugins/make-desktop-pet/               Installable Codex plugin
  .codex-plugin/plugin.json
  skills/make-desktop-pet/              Skill, scripts, references, Rust and fallback runtimes
examples/mint-sprite/                   Original fictional example material
docs/assets/idle.gif                    Demo animation
tests/                                  Toolchain, privacy, packaging, and native-build tests
.github/workflows/ci.yml                Windows and Linux CI
```

## Development

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python tests/build_native_fixture.py
python <codex-home>/skills/.system/plugin-creator/scripts/validate_plugin.py plugins/make-desktop-pet
```

## Limitations

- Native EXE builds target 64-bit Windows. Frame preparation and validation can run on other operating systems.
- This is frame animation, not a rigged Live2D model.
- Generated identity and motion quality still require visual review; the workflow rejects drift and malformed poses instead of blindly packaging them.

## License

MIT. See [LICENSE](LICENSE). Third-party dependencies retain their own licenses.
