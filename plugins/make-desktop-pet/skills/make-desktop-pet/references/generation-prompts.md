# Animation generation prompts

Start from a canonical turnaround that locks face, hair, proportions, costume, palette, and rendering style. Generate one state at a time as a strict 4x3 sheet containing 12 chronological animation frames.

Core prompt clause:

> Preserve the exact character identity, facial features, silhouette, body proportions, palette, costume, accessories, and rendering style from the reference. Create exactly 12 chronological full-body desktop-pet animation frames in a strict 4-column by 3-row sheet. Every cell has identical dimensions, locked orthographic camera, stable torso axis, consistent character scale, and the complete character visible. Use flat solid #FF00FF only as the background. No gutters, borders, text, shadows, floor, props, detached effects, or overlapping cells.

## State planning

- `idle`: quiet breathing and hair/dress secondary motion; include a quick two-frame blink with longer open-eye holds; frame 12 returns naturally to frame 1.
- `running-right`: two readable gait cycles, alternating contact, recoil, passing, and airborne poses; stable head and torso mass; travel is implied, not drawn.
- `running-left`: mirror the approved right sequence unless costume asymmetry requires a separately authored sheet.
- `waving`: notice, lift, two or three wave oscillations, lower, settle. Keep motion in the arm and hand while the torso stays anchored.
- `jumping`: anticipation crouch, launch, rising, apex hold, descent, landing compression, recovery. Keep character scale constant; vertical travel is authored later through canvas baselines.
- `failed`: surprise, controlled droop or flop, readable hold, recover without injury.
- `waiting`: look aside, small impatient sway or foot tap, then return. Avoid large translation.
- `running`: energetic working/busy action with a stable center of mass and a seamless return.
- `review`: focus, read/think, small eye/head movement, decision beat, return.

## Generation rules

- Prefer 12 frames; use more only when the action genuinely benefits.
- Generate one directional gait and mirror it after approval so left and right timing stay identical.
- Keep all feet inside their own cells and all limbs separated from cell boundaries.
- Chroma background must be a single exact color. If automatic chroma removal erases skin or clothing, use border-connected key removal.
- The sheet is raw pose material. Stable placement, scale, baselines, and jump arcs are finalized on a shared transparent canvas afterward.

Reject and regenerate when identity changes, facial details mutate, body scale pulses, the torso axis wanders, feet slide without a contact change, a limb crosses a cell edge, the action lacks anticipation/follow-through, or the background contains gradients or texture.
