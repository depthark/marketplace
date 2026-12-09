---
name: furniture-to-sketchup
description: >-
  Model custom furniture (wardrobes, kitchen units, shelves, built-ins, beds, desks) to exact
  millimetre sizes in Blender and export it in formats SketchUp and other tools import (DAE first,
  then FBX, OBJ and GLB). Use when the user wants custom or built-in furniture designed, a piece
  exported for SketchUp, a carpenter or another app, or asks "can I open this in SketchUp".
---

# Custom furniture → SketchUp-ready export

`scripts/furniture_export.py` (relative to this skill's folder) builds a parametric piece, applies
the rules below, exports every format and checks the DAE by re-importing it. Verified with
Blender 5.3 and the "Collada Support" extension.

```
blender -b --python <skill dir>/scripts/furniture_export.py -- --out <export folder> --name wardrobe \
    --room bedroom --width 1200 --depth 600 --height 2400 --board 18 --shelves 1800,400 --doors 2 \
    [--blend <file.blend>]
```

The example piece is a carcass with shelves and doors. For other furniture, copy the script next to
the project's files and replace `build()`; keep everything after it. If Blender MCP is connected, run
the same code through it instead of headless Blender.

Where files go: use the export folder and room names the project already uses (look in its README,
CLAUDE.md or notes). If there is none, ask once and suggest an `export/` folder next to the .blend.

## Rules
- Scene units: metric, 1 Blender unit = 1 m, lengths displayed in mm. Model real board thicknesses
  (18 mm carcass, 18–22 mm fronts, 8 mm HDF back), never "approximately".
- Build furniture **parametrically in Python** (width, depth, height, board thickness, shelf heights as
  variables), so "make it 100 mm narrower" is a re-run, not a hand edit.
- One piece = one **collection** named `FURN_<room>_<piece>_<WxDxH>` (for example
  `FURN_bedroom_wardrobe_1200x600x2400`), origin at floor level in the middle of the back edge, so it
  snaps to walls in SketchUp.
- Store sizes as custom properties (`width_mm`, `depth_mm`, `height_mm`) and give materials readable
  names (`Oak_veneer`, `White_matte`); SketchUp shows material names.
- Before export: apply scale, make normals consistent, check `dimensions` in mm against the brief, no
  loose or duplicated vertices.

## Export formats
| Format | Operator | SketchUp | Notes |
|---|---|---|---|
| **DAE** (best) | `bpy.ops.export_scene.collada(filepath=…, selected=True)` | Free + Pro: File → Import → COLLADA | Metres, Z-up, keeps material colours and textures. Blender 5 removed the built-in Collada exporter; it comes from the `collada_support` extension. |
| FBX | `bpy.ops.export_scene.fbx(filepath=…, use_selection=True, apply_unit_scale=True)` | Pro only | Good for textures. |
| OBJ (+MTL) | `bpy.ops.wm.obj_export(filepath=…, export_selected_objects=True, export_materials=True)` | Pro only, or via an extension | Universal fallback; ship the .mtl and textures with it. |
| GLB | `bpy.ops.export_scene.gltf(filepath=…, use_selection=True, export_format="GLB")` | via SketchUp extensions; also web/AR preview | One file including textures. |
| DXF (2D, for a carpenter) | extension `export_autocad_dxf_format_dxf` (install only when asked) | — | Cutting and front views. |

Blender cannot write native `.skp`; DAE is the standard bridge. For textures, export DAE with
`use_texture_copies=True` and keep the texture files next to the export.

## Verify
1. Every export exists and is larger than 0 bytes; the DAE header has `<unit meter="1.0"/>` and
   `<up_axis>Z_UP</up_axis>`.
2. Re-import the DAE into an empty scene and compare `dimensions` in mm with the source: they must
   match to 1 mm (the script prints `VERIFY_DAE ok`).
3. Show the user a screenshot of the piece (front and perspective).

## Known failure modes
- `bpy.ops.wm.collada_export` not found: Blender 5 removed it; install the "Collada Support"
  extension and use `export_scene.collada`.
- Objects 1000× too big or small in SketchUp: the scene unit scale is not 1.0, or scale was not applied.
- Dark or black faces in SketchUp: flipped normals; run `bpy.ops.mesh.normals_make_consistent(inside=False)`
  before export.
- Blender crashes after loading another scene: an `Object` or `.dimensions` reference read after
  `read_homefile()` points at freed memory; copy the values first.
