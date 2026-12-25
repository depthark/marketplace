"""Finds the usual faults of a scripted scene before anyone spends an hour rendering or baking it.

blender -b scene.blend --factory-startup -P check_scene.py -- [--gap 0.001] [--min-area 0.0025] [--top 25] [--only NAME] [--strict]

FIGHT   two faces looking the same way in (almost) one plane, overlapping: they flicker in every real-time viewer
IMAGE   image file that does not exist: renders pink
UNLINKED object that is in the file but in no collection of the scene: never rendered
SCALE   negative scale: normals turn inside out on export
EMPTY   mesh without faces
Hidden places count too (two walls touching inside a corner), so read the list from the parts you changed: --only GATE
shows only pairs in which one object's name starts with GATE.
Prints one line per finding and a SUMMARY line. --strict ends with exit code 1 if anything was found.
"""
import argparse
import os
import sys
from collections import Counter

import bpy
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--gap', type=float, default=.001, help='planes closer than this fight (metres)')
ap.add_argument('--min-area', type=float, default=.0025, help='ignore smaller faces (square metres)')
ap.add_argument('--top', type=int, default=25)
ap.add_argument('--only', default='', help='only pairs with an object whose name starts with this')
ap.add_argument('--strict', action='store_true')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

found = Counter()


def report(kind, text):
    found[kind] += 1
    if found[kind] <= args.top:
        print(kind, text)


for im in bpy.data.images:
    if im.source == 'FILE' and im.users and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath, library=im.library)):
        report('IMAGE', f'{im.name}: {im.filepath}')

linked = set(bpy.context.scene.objects)
faces = []  # normal, distance, area, corners, object, material
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    if o not in linked:
        if o.users:
            report('UNLINKED', o.name)
        continue
    if not o.data.polygons:
        report('EMPTY', o.name)
        continue
    if o.hide_render:
        continue
    m = np.array(o.matrix_world)
    if np.linalg.det(m[:3, :3]) < 0:
        report('SCALE', o.name)
    n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    # cheap filter first: no face can grow by more than the square of the largest scale
    size = np.empty(len(o.data.polygons), np.float32)
    o.data.polygons.foreach_get('area', size)
    grow = float(np.linalg.norm(m[:3, :3], axis=0).max()) ** 2
    for k in np.where(size * grow >= args.min_area)[0]:
        p = o.data.polygons[int(k)]
        c = co[list(p.vertices)]
        cross = np.zeros(3)
        for i in range(1, len(c) - 1):
            cross += np.cross(c[i] - c[0], c[i + 1] - c[0])
        area = float(np.linalg.norm(cross)) / 2
        if area < args.min_area:
            continue
        normal = cross / (2 * area)
        slot = o.material_slots[p.material_index].material if p.material_index < len(o.material_slots) else None
        faces.append((normal, float(normal @ c[0]), area, c, o.name, slot.name if slot else '-'))


def inside(point, poly):
    """Even-odd rule; point and polygon in the two axes of the plane."""
    x, y = point
    hit = False
    for (ax, ay), (bx, by) in zip(poly, np.roll(poly, -1, axis=0)):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


groups = {}
for i, f in enumerate(faces):
    groups.setdefault(tuple(np.round(f[0], 2) + 0.0), []).append(i)
pairs = {}
for normal, members in groups.items():
    axes = [a for a in range(3) if a != int(np.argmax(np.abs(normal)))]
    members.sort(key=lambda i: faces[i][1])
    flat = {i: faces[i][3][:, axes] for i in members}
    low = {i: flat[i].min(0) for i in members}
    high = {i: flat[i].max(0) for i in members}
    for k, i in enumerate(members):
        for j in members[k + 1:]:
            if faces[j][1] - faces[i][1] >= args.gap:
                break
            if faces[i][4] == faces[j][4] and faces[i][5] == faces[j][5]:
                continue
            if args.only and not (faces[i][4].startswith(args.only) or faces[j][4].startswith(args.only)):
                continue
            over = np.minimum(high[i], high[j]) - np.maximum(low[i], low[j])
            if over.min() <= .002:
                continue
            small, big = (i, j) if faces[i][2] < faces[j][2] else (j, i)
            middle = np.maximum(low[i], low[j]) + over / 2
            if (inside(middle, flat[i]) and inside(middle, flat[j])) or inside(flat[small].mean(0), flat[big]):
                a, b = sorted((faces[i][4], faces[j][4]))
                size = float(over[0] * over[1])
                if size > pairs.get((a, b), (0,))[0]:
                    pairs[(a, b)] = (size, faces[i][3].mean(0))
for (a, b), (size, at) in sorted(pairs.items(), key=lambda q: -q[1][0]):
    report('FIGHT', f'{a} x {b}: {size * 1e4:.0f} cm2 near {tuple(round(float(v), 2) for v in at)}')
print('SUMMARY', dict(found) or 'clean', f'({len(faces)} faces checked)')
if args.strict and found:
    sys.exit(1)
