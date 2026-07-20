# Native standalone desktop-pet format

The native folder is the primary deliverable and has no OpenPets, Python, Qt, or WebView runtime dependency.

```text
native/
  build_exe.ps1
  使用说明.txt
  native-build/
    Cargo.toml
    src/main.rs
    pet_bundle/
      desktop_pet.json
      animations/<state>/001.webp ...
  dist/<pet-id>.exe
```

Each state contains an ordered `files` array, a matching `durationsMs` array, and `loop`. Frame counts may differ between states. `mirrorOf` permits a direction to reuse and mirror another state's embedded frames.

```json
{
  "id": "my-pet",
  "displayName": "My Pet",
  "frameWidth": 256,
  "frameHeight": 320,
  "scale": 1.0,
  "states": {
    "running-right": {
      "files": ["animations/running-right/001.webp"],
      "durationsMs": [75],
      "loop": true
    },
    "running-left": {
      "files": [],
      "durationsMs": [75],
      "loop": true,
      "mirrorOf": "running-right"
    }
  }
}
```

## Motion contract

- Use one shared 256x320 transparent canvas for every source frame.
- Align the torso or dress mass to a stable horizontal axis; changing limbs must not steer centering.
- Keep authored subject scale within 3% inside a state unless scale change is intentional.
- Grounded poses normally use baseline `y=300`.
- Author jumps as crouch, ascent, apex, descent, landing, and recovery. Do not bottom-align airborne frames.
- Derive `running-left` by mirroring the approved right gait when the design permits it.
- Movement loops usually use 70–100 ms frames. Blinks and reaction holds should use asymmetric timing.
- Save RGBA WebP frames and set RGB to zero wherever alpha is zero.

## Native runtime behavior

- Rust calls Win32 layered-window, timer, input, tray, and DPI APIs directly.
- Assets are embedded into the EXE. Only the current action is decoded into memory on first use.
- Left drag moves the pet and selects `running-left` or `running-right` without restarting the gait on every mouse event.
- A click cycles through `waving`, `jumping`, and `failed`; ambient actions select `review`, `waiting`, or `waving` while idle.
- Right click exposes explicit animations, pause, reduced-motion mode, home position, and exit.
- Position is stored under `%LOCALAPPDATA%/MakeDesktopPet/<pet-id>/state-native.json`.
- `--self-test` decodes and validates every embedded action without opening the desktop window.

## Distribution

`build_exe.ps1` builds `dist/<pet-id>.exe` with Rust stable and MSVC Build Tools. Those tools are creator-only dependencies. Recipients need only 64-bit Windows 10/11.

The older `package_standalone.py` output bundles Python and Qt through PyInstaller. Keep it only as a compatibility fallback. OpenPets output is a separate optional compatibility export.
