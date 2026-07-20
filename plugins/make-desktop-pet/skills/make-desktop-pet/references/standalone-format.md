# Standalone desktop-pet format

The standalone folder is the primary deliverable and has no OpenPets dependency.

```text
standalone/
  desktop_pet.py
  desktop_pet.json
  animations/
    idle/001.webp ...
    running-right/001.webp ...
    running-left/001.webp ...
    waving/001.webp ...
    jumping/001.webp ...
    failed/001.webp ...
    waiting/001.webp ...
    running/001.webp ...
    review/001.webp ...
  requirements.txt
  run_pet.bat
  build_exe.ps1
  独立版使用说明.txt
```

Each state in `desktop_pet.json` contains an ordered `files` array, a matching `durationsMs` array, and `loop`. Frame counts may differ between states and are not capped at eight.

```json
{
  "id": "my-pet",
  "name": "My Pet",
  "scale": 1.0,
  "states": {
    "idle": {
      "files": ["animations/idle/001.webp", "animations/idle/002.webp"],
      "durationsMs": [350, 120],
      "loop": true
    }
  }
}
```

## Motion contract

- Use one shared 256x320 transparent canvas for every source frame.
- Align the torso/dress mass to a stable horizontal axis; changing arms and legs must not steer centering.
- Keep authored subject scale within 3% inside a state unless scale change is intentional.
- Grounded poses normally use baseline `y=300`.
- Author jump baselines as a visible crouch, ascent, apex, descent, landing, and recovery arc. Do not bottom-align airborne frames.
- Derive `running-left` by mirroring the approved right gait when the design allows it, so contacts and rhythm match exactly.
- Movement loops usually use 70–100 ms frames. Idle blinks and reaction holds should use asymmetric timing rather than a constant frame rate.
- Save frames as lossless RGBA WebP and set RGB to zero wherever alpha is zero.

## Runtime behavior

- PySide6 supplies per-pixel transparency, frameless always-on-top display, precise timers, tray support, and native input.
- Left drag moves the pet and selects `running-left` or `running-right` without restarting the gait on every mouse event.
- A left click cycles through `waving`, `jumping`, and `failed`.
- Ambient actions periodically select `review` or `waiting` while idle.
- Right click exposes explicit animations, pause, reduced-motion mode, home position, and exit.
- The last position is stored under `%LOCALAPPDATA%/MakeDesktopPet/<pet-id>/state.json`.

## Distribution

`run_pet.bat` needs Python plus `requirements.txt`. `build_exe.ps1` creates a local `.venv-build` and emits `dist/<pet-id>.exe`. The EXE bundles Python, Qt, configuration, and all animation frames; recipients do not need Python or OpenPets.

OpenPets output is an optional compatibility export made from the approved free-frame master. It is not the source of truth for the standalone app.
