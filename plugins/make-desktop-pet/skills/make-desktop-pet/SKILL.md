---
name: make-desktop-pet
description: Create a reusable animated desktop pet from one or more character reference images. Use when Codex needs to turn reference photos or art into a smooth standalone transparent Windows desktop companion with dragging, idle motion, click/reaction animations, directional movement, a tray menu, per-frame timing, stable motion anchors, and a compact native EXE; or optionally export a PySide6 fallback or OpenPets-compatible pack.
---

# Make Desktop Pet

Create a compact native Windows desktop pet by default. Python and Pillow author and validate the frame sequences; Rust and direct Win32 APIs build the final EXE. The resulting EXE must run without Python, Qt, OpenPets, a WebView, or an installer. Use the PySide6 runtime only when native building is unavailable or explicitly requested.

## Workflow

1. Run `scripts/check_environment.py --phase authoring`. Require Windows before promising an EXE build; on another OS, offer frame authoring and validation only.
2. Inspect every supplied reference image. Confirm the user owns the material or has permission from the depicted person and rights holder. Never publish or redistribute the references outside the requested task. Preserve identity, silhouette, palette, costume, accessories, and rendering style.
3. Create an output folder outside this skill. Never overwrite reference images and never copy private references into the skill or repository.
4. Read [references/standalone-format.md](references/standalone-format.md) and [references/generation-prompts.md](references/generation-prompts.md). Read [references/openpets-format.md](references/openpets-format.md) only for optional OpenPets export.
5. Create these state folders under `<output>/frames`: `idle`, `running-right`, `running-left`, `waving`, `jumping`, `failed`, `waiting`, `running`, and `review`.
6. Use `$imagegen` to establish one canonical turnaround, then generate one strict 4x3 sheet of 12 chronological frames per state. Generate one movement direction and mirror it unless asymmetry makes that incorrect.
   - If image generation is unavailable, say: “当前 Codex 环境没有可用的图片生成工具，因此无法从参考图生成动画素材。我可以先创建项目骨架；启用图片生成工具后再继续。” Stop before asset generation. Do not fabricate substitute art or claim completion.
7. Remove chroma key before splitting. Prefer the image helper; if it damages skin, hair, fur, or costume colors, use `scripts/remove_border_key.py`. Split sheets with `scripts/split_strip.py`.
8. Compose every raw sequence onto a shared 256x320 transparent canvas with `scripts/compose_sequence.py`. Anchor horizontal placement to the torso/dress mass and use explicit baselines for airborne frames. Never maximize or bottom-align each frame independently.
9. Create the opposite gait with `scripts/mirror_sequence.py` for visual review. Render a contact sheet and timed WebP/GIF previews with `scripts/render_sequence_preview.py`.
10. Inspect every frame and timed preview. Reject identity drift, cropped limbs, halos, detached artifacts, body-axis drift over 4 px, unintended scale changes over 3%, foot sliding, mismatched gait contacts, a jump without a visible arc, or uniformly timed blinks. Favor interruptible drag motion and do not restart a gait on every mouse event.
11. Package the default native target:
    `scripts/package_native.py --frames <output>/frames --id <pet-id> --name <name> --output <output>/native --scale 1.0 --build`.
    The packager compresses frames to WebP, omits duplicate left-running files, embeds assets, and builds one Rust/Win32 EXE.
12. Run `scripts/validate_native.py <output>/native --self-test`. Launch the exact EXE and verify transparency, dragging, directional movement, click actions, ambient actions, context menu, tray show/hide, remembered position, pause, reduced motion, and clean exit. Stop only the process created by the smoke test.
13. If the native build environment is incomplete, run `scripts/check_environment.py --phase native-build` and report the exact missing component. Install build tools when authorized. Use `scripts/package_standalone.py` only as the PySide6/PyInstaller fallback and label it as larger.
14. If OpenPets compatibility is requested, run `scripts/export_openpets.py` from the approved master frames and validate that export separately.

## Required behavior

- Default to the native standalone target. OpenPets and PySide6 are optional, not runtime dependencies.
- Default to 12 frames per state; accept more. Do not impose an eight-column atlas limit on the native master.
- Use deliberate per-frame durations for blinks, anticipation, impact, and holds.
- Support a transparent always-on-top window, left-drag movement, directional drag animations, click reactions, ambient actions, right-click controls, tray show/hide, remembered position, pause, reduced-motion mode, and exit.
- Treat `waving`, `jumping`, and `failed` as click reactions; use `review` and `waiting` as ambient actions.
- Keep idle motion subtle and seamless. Preserve stable body scale and motion anchors across every state.
- Keep transparent pixels' RGB values at zero to avoid colored residue.
- Build for 64-bit Windows. The generated EXE must not require Python, Rust, Visual Studio, Qt, or OpenPets on the recipient computer.
- Do not claim frame animation is a rigged Live2D model.
- Do not publish or redistribute character art without permission.

## Commands

```powershell
python <skill>/scripts/check_environment.py --phase authoring
python <skill>/scripts/remove_border_key.py --input <sheet.png> --output <transparent.png> --threshold 80 --contract 1
python <skill>/scripts/split_strip.py --input <transparent.png> --output-dir <raw/state> --frames 12 --columns 4 --rows 3
python <skill>/scripts/compose_sequence.py --input-dir <raw/state> --output-dir <frames/state> --width 256 --height 320 --subject-heights 250 --baselines 300
python <skill>/scripts/mirror_sequence.py --input-dir <frames/running-right> --output-dir <frames/running-left>
python <skill>/scripts/render_sequence_preview.py --frames <frames> --output <preview>
python <skill>/scripts/check_environment.py --phase native-build
python <skill>/scripts/package_native.py --frames <frames> --output <native> --id my-pet --name "My Pet" --scale 1.0 --build
python <skill>/scripts/validate_native.py <native> --self-test
python <skill>/scripts/package_standalone.py --frames <frames> --output <pyside-fallback> --id my-pet --name "My Pet"
python <skill>/scripts/export_openpets.py --source <existing-pet-metadata> --frames <frames> --output <openpets-export>
```

When only one usable reference exists, generate a turnaround first. When image generation is unavailable, scaffold state folders and stop before assembly instead of inventing unrelated placeholder art.
