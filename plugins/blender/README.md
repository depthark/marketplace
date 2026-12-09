# blender

Plugin `blender` of the [depthark marketplace](../../README.md): Blender for real-world objects.

| Client | Install |
|---|---|
| Claude Code | `/plugin marketplace add depthark/marketplace` → `/plugin install blender@depthark` |
| GitHub Copilot CLI | `copilot plugin marketplace add depthark/marketplace` → `copilot plugin install blender@depthark` |
| Codex | `codex plugin marketplace add depthark/marketplace` → `codex plugin add blender@depthark` |
| Antigravity | `agy plugin install https://github.com/depthark/marketplace/tree/main/plugins/blender` |
| Skills only | `npx skills add depthark/marketplace --skill furniture-to-sketchup` |

## What's inside

| Kind | Name | Use it for |
|---|---|---|
| Skill | `furniture-to-sketchup` | Wardrobes, kitchen units, shelves, built-ins, beds and desks modelled parametrically to the millimetre, exported as DAE/FBX/OBJ/GLB for SketchUp, a carpenter or another app, and verified by re-importing the DAE |

Ask "model a 1200 × 600 × 2400 mm wardrobe and export it for SketchUp" or "can I open this in SketchUp?".

**Requires:** [Blender](https://www.blender.org/) 4.2 or newer. On Blender 5 the DAE export needs the
**Collada Support** extension (Edit → Preferences → Get Extensions). Blender MCP is optional: without it
the agent runs the script headless.

## Run it without an agent

```sh
blender -b --python skills/furniture-to-sketchup/scripts/furniture_export.py -- \
  --out export --name wardrobe --room bedroom --width 1200 --depth 600 --height 2400 \
  --board 18 --shelves 1800,400 --doors 2
```

It prints one `EXPORT <format> <bytes>` line per format, `DIMS_MM w d h` and `VERIFY_DAE ok`.
