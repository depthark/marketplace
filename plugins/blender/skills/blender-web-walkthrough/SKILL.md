---
name: blender-web-walkthrough
description: >-
  Turn a Blender house, room or garden into a first-person walkthrough for the browser (three.js) that
  stays smooth on phones and tablets: baked light, merged meshes, hidden faces removed, visibility per
  place, moving doors, day and evening, touch, keyboard and game controller. Use when the user wants to
  walk through a Blender scene on the web, when such a page stutters, flickers, is too large, shows holes
  or black surfaces, or when baking lightmaps for glTF.
---

# Blender scene → walkthrough in the browser

## Pipeline
1. **Prepare**: put aside what is only for photos (blades of grass, hair, tiny props) with a custom property.
2. **Reduce**: cut the geometry at room borders, drop faces nobody can see from where one can walk, merge by
   room + material. Keep everything that moves (doors, gates, blinds) as separate nodes with stable names.
3. **Bake** light with Cycles into lightmaps for large surfaces, per vertex for dense meshes (plants, cushions).
   Bake each time of day separately; lamps, strips and flames stay emissive materials that the viewer switches.
4. **Export** glTF, quantize and compress textures (WebP/KTX2), split so that no file passes the limit of the host.
5. **Visibility**: from each standing place record which meshes can be seen and draw only those.
6. **Measure**: frame time on a slow device or with CPU throttling, flicker along the walk, size of the download.

## Rules learned the hard way
- See-through and mirror-like materials get no baked light. Opaque glass must have alpha 1, or it is treated as
  see-through and turns black or grey.
- Surfaces in one plane flicker far more than in Cycles: keep 1.5 mm between them. Part the rest in the export script:
  group faces by normal and distance from the origin (within 1 mm), find groups in which *different* objects cover the same
  spot on a 3 cm grid, and move the smaller object forward along the normal by 1.2 mm per layer; the largest stays.
  Do it before baking, so that light and geometry agree. Keep the near plane as far as the walls allow (stop the walker about 17 cm from them).
- Standing places are only a sample. After dropping hidden faces, take back every face that continues a seen one over
  a smooth edge (bend below about 40°), or round things lose slices: half a boiler, wedges of the water in a tub.
  Rooms in a building far from the house need points as dense as the rooms of the house. Look at round objects from
  close up in the exported model, not in the Blender scene.
- Slim round parts (fan grilles, rings, wires) that look torn in the browser but whole in the baked scene: suspect rounding
  of positions before thinning. With one quantization volume per mesh the step is the size of the mesh / 65,536 (or / 32,767),
  so a mesh that also holds distant hills moves points by centimetres. Print the node scale of the exported file; give
  everything much smaller than its mesh a mesh of its own before quantizing, then repeat only the export.
- Ground that is shaped to follow a path or slabs can rise through a step, a mat or a threshold beside it. Limit its height
  there and check with a ray from above that it stays a few centimetres below.
- Doors that move uncover jambs, floors and wall ends. Keep the faces around every door even if the closed door
  hides them, or holes appear when it opens.
- Every way out has to stay free: furniture, plants and curtains in front of a French window block it although it looks open. Have the
  export print, for each door, whether a line of standing places leads through it, and walk through all of them by script.
- Take the reflection panorama of a room with everything movable hidden. A point inside a parked car gives a black room.
- Always draw thin glass seen from afar; sampling misses it. Test visibility from the edge of rooms and with
  doors both open and closed, and compare each view with everything switched on.
- Render on demand. Cap the pixel ratio (about 1.5–2) and lower it when frames get slow; clamp the time step after a
  pause.
- Phones run out of **memory**, not only of speed: day and evening light maps together can make the browser reload the page. Give phones
  maps of half the size, and keep the place and direction in `sessionStorage`, so that a reload goes on where one stood.
- The height of the eyes comes from a grid of the ground, not from collision with the meshes: cheap, and stairs and
  slopes just work. Test that every named room starts on a free cell.
- Emissive surfaces need lower strength in the browser than in Cycles, or the tone mapping turns them white.
- **Game controller** (Gamepad API, also on iPad): it appears only after a button press; read it every frame; treat
  triggers as analogue (`value > 0.3`) because `pressed` differs between browsers; make turning speed depend on
  how far the stick is pushed; act on the change of a button, not on its state. Show the buttons on screen.

## Speed of the pipeline
Exports and bakes that take an hour usually keep the graphics card idle. See the skill `blender-gpu-performance`; on a
house with 2.2 million triangles the search for visible faces went from 26 minutes to 2.4 with the same result.

## Always the newest version, also on phones
- Give model, light and program names with a hash of their content and cache those for ever; send the **page** itself with
  `Cache-Control: no-store`. Then old and new files can never mix, and all times of day use the same model.
- Phones keep a page open in memory for days. When it becomes visible again (`visibilitychange`, `pageshow` with
  `persisted`), fetch the page with `cache: 'no-store'`, compare the name of its program and reload if it changed. Remember
  the version in `sessionStorage`, so that it reloads once and never for ever; ignore errors (offline, logged out).
- Make the same check when the page starts: a browser that threw the page away may open an old stored copy of it.

## Looks
Flat lawns, blocky evening walls, wishes like bloom or reflections: skill `blender-web-realism`.

## Before publishing
Walk every room by script and by hand, open and close everything that moves, in every time of day; check the size of
each file against the host's limit; name the licences of borrowed models on the page.
