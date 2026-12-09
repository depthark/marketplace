"""Build a parametric furniture piece in Blender and export it for SketchUp and other tools.

Run headless (Blender 4.2+; DAE needs the "Collada Support" extension on Blender 5):

    blender -b --python furniture_export.py -- --out ./export --name wardrobe \
        --width 1200 --depth 600 --height 2400 --board 18 [--shelves 1800] [--doors 2] [--blend piece.blend]

Sizes are millimetres. The example piece is a carcass (2 sides, top, bottom, back) with
shelves at the given heights and 0-2 doors; replace `build()` for other furniture and keep
the rest (units, naming, origin, custom properties, exports, verification).

Prints one `EXPORT <fmt> <bytes|FAILED: reason>` line per format, `DIMS_MM w d h`, and
`VERIFY_DAE ok|...` after re-importing the DAE into an empty scene.
"""
import argparse
import os
import sys

import bmesh
import bpy


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="furniture_export.py")
    p.add_argument("--out", default="export", help="export folder (created if missing)")
    p.add_argument("--name", default="wardrobe")
    p.add_argument("--room", default="room", help="room label used in the collection name")
    p.add_argument("--width", type=float, default=1200)
    p.add_argument("--depth", type=float, default=600)
    p.add_argument("--height", type=float, default=2400)
    p.add_argument("--board", type=float, default=18, help="board thickness")
    p.add_argument("--shelves", default="", help="comma-separated shelf heights from the floor")
    p.add_argument("--doors", type=int, default=2, choices=(0, 1, 2))
    p.add_argument("--blend", default="", help="also save the scene to this .blend")
    return p.parse_args(argv)


def material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    m.diffuse_color = (*rgb, 1)
    return m


def board(col, name, size, loc, mat):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.data.materials.append(mat)
    col.objects.link(ob)
    return ob


def build(a, col):
    """Example carcass. Metres inside Blender; the front faces -Y, the back edge is at +Y."""
    W, D, H, T = a.width / 1000, a.depth / 1000, a.height / 1000, a.board / 1000
    carcass = material("White_matte", (0.92, 0.92, 0.90))
    front = material("Oak_veneer", (0.62, 0.45, 0.28))
    parts = [
        board(col, "side_L", (T, D, H), (-W / 2 + T / 2, 0, H / 2), carcass),
        board(col, "side_R", (T, D, H), (W / 2 - T / 2, 0, H / 2), carcass),
        board(col, "bottom", (W - 2 * T, D, T), (0, 0, T / 2), carcass),
        board(col, "top", (W - 2 * T, D, T), (0, 0, H - T / 2), carcass),
        board(col, "back", (W - 2 * T, T, H - 2 * T), (0, D / 2 - T / 2, H / 2), carcass),
    ]
    for i, z in enumerate(float(s) / 1000 for s in a.shelves.split(",") if s.strip()):
        parts.append(board(col, f"shelf_{i + 1}", (W - 2 * T, D - T, T), (0, -T / 2, z), carcass))
    gap = 0.002
    if a.doors == 1:
        parts.append(board(col, "door", (W - gap, T, H), (0, -D / 2 - T / 2, H / 2), front))
    elif a.doors == 2:
        for side, x in (("L", -W / 4), ("R", W / 4)):
            parts.append(board(col, f"door_{side}", (W / 2 - gap, T, H), (x, -D / 2 - T / 2, H / 2), front))
    return parts, D


def main():
    a = args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)

    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0          # 1 Blender unit = 1 m
    sc.unit_settings.length_unit = "MILLIMETERS"  # display only

    size = f"{a.width:.0f}x{a.depth:.0f}x{a.height:.0f}"
    col = bpy.data.collections.new(f"FURN_{a.room}_{a.name}_{size}")
    sc.collection.children.link(col)
    parts, depth = build(a, col)

    # One object per piece, origin at floor level in the middle of the back edge.
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    piece = bpy.context.active_object
    piece.name = f"{a.name}_{size}"
    sc.cursor.location = (0, depth / 2, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    piece.location = (0, 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    piece["width_mm"], piece["depth_mm"], piece["height_mm"] = a.width, a.depth, a.height

    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))

    bpy.ops.object.select_all(action="DESELECT")
    piece.select_set(True)
    base = os.path.join(out, a.name)
    exports = {
        "dae": lambda: bpy.ops.export_scene.collada(filepath=f"{base}.dae", selected=True,
                                                    use_texture_copies=True),
        "fbx": lambda: bpy.ops.export_scene.fbx(filepath=f"{base}.fbx", use_selection=True,
                                                apply_unit_scale=True),
        "obj": lambda: bpy.ops.wm.obj_export(filepath=f"{base}.obj", export_selected_objects=True,
                                             export_materials=True),
        "glb": lambda: bpy.ops.export_scene.gltf(filepath=f"{base}.glb", use_selection=True,
                                                 export_format="GLB"),
    }
    for fmt, fn in exports.items():
        try:
            fn()
            print("EXPORT", fmt, os.path.getsize(f"{base}.{fmt}"))
        except Exception as exc:  # a missing exporter must not stop the others
            print("EXPORT", fmt, f"FAILED: {exc}".splitlines()[0])

    # Copy the numbers now: `piece` is freed when the DAE check below loads an empty scene.
    want = tuple(round(v * 1000) for v in piece.dimensions)
    print("DIMS_MM", *want)

    dae = f"{base}.dae"
    if os.path.isfile(dae):
        bpy.ops.wm.read_homefile(use_empty=True)
        try:
            bpy.ops.wm.collada_import(filepath=dae)
        except AttributeError:
            bpy.ops.import_scene.collada(filepath=dae)
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        got = tuple(round(v * 1000) for v in meshes[0].dimensions) if meshes else None
        ok = got is not None and all(abs(g - w) <= 1 for g, w in zip(got, want))
        print("VERIFY_DAE", "ok" if ok else f"MISMATCH {got} vs {want}")


main()
