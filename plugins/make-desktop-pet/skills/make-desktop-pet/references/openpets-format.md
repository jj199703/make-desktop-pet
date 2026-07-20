# OpenPets pet format

OpenPets uses a fixed lossless WebP atlas of 8 columns by 9 rows. Each cell is 192x208 pixels; the full atlas is 1536x1872.

| Row | Folder | Used frames | Purpose |
|---:|---|---:|---|
| 0 | `idle` | 6 | Neutral breathing/blinking loop |
| 1 | `running-right` | 8 | Move right |
| 2 | `running-left` | 8 | Move left |
| 3 | `waving` | 4 | Greeting/attention/click reaction |
| 4 | `jumping` | 5 | Success/celebration/click reaction |
| 5 | `failed` | 8 | Error/disappointment reaction |
| 6 | `waiting` | 6 | Waiting/testing |
| 7 | `running` | 6 | Working/editing/executing |
| 8 | `review` | 6 | Thinking/reading/reviewing |

Name frames with a stable numeric order such as `001.png`, `002.png`. Extra cells in short rows remain transparent. Each state folder must provide exactly the number of used frames listed above.

`pet.json` must contain:

```json
{
  "id": "lowercase-safe-id",
  "displayName": "Human readable name",
  "description": "Short description",
  "spritesheetPath": "spritesheet.webp"
}
```

The ID must match `^[a-z0-9][a-z0-9_-]{0,63}$`, cannot be `builtin`, and should match the package folder name when imported as a local Codex/OpenPets pet.

The host supplies the transparent, frameless, always-on-top window, dragging, click-through handling, screen-edge containment, reaction mapping, and roaming physics. A pet package supplies identity and animation art; it is not an executable by itself.
