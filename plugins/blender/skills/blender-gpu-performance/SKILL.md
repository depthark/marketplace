---
name: blender-gpu-performance
description: >-
  Make slow headless Blender and Cycles jobs (renders, light baking, panoramas, texture baking, exports) use the
  graphics card fully. Measures whether the card or the processor is the bottleneck, then removes the usual
  causes: the scene sent to the card again for every picture, baking single objects inside a full scene, too many
  parallel Blenders, more samples than the denoiser needs. Use when a render, bake or export takes too long, when
  GPU utilisation is low, or when someone asks for more threads, CUDA or OptiX to speed Blender up.
---

# Keep the graphics card busy

More threads or more Blenders rarely help. A card that idles is waiting for Blender to prepare the scene. **Measure
first, change one thing, and prove that the result is the same.**

## 1. Measure
```sh
python <skill dir>/scripts/gpu_watch.py -- blender -b scene.blend --factory-startup --addons cycles -P job.py
```
| Reading | Meaning | Go to |
|---|---|---|
| Card above 90 % | It really computes | 3: fewer samples, less work |
| Card in short spikes, processor full | The scene is prepared again and again | 2 |
| Card at 0 %, processor full from the start | Cycles runs on the CPU | set the device, below |
| Card at 0 %, one core busy | Blender does something it can do on one core only (unwrapping, packing, joining, modifiers, export) | 4 |
| Card memory nearly full | Too many Blenders at once | fewer workers |

Then time the parts **inside** the job (render only, write, load, own numpy) over 5–10 pictures. The guess is often
wrong: a loop that seemed to wait for the disk was in fact rebuilding the scene.

With `--factory-startup` the device must be set in the script, or Cycles silently uses the CPU:
```python
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'      # CUDA, HIP, METAL, ONEAPI on other cards; OptiX is the fastest on RTX
pr.get_devices()
for d in pr.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
```

## 2. The card waits: stop sending the scene again
- **Many pictures of one scene**: `render.use_persistent_data = True`, and between two renders change only the
  camera. **Creating or removing any data-block** (`bpy.data.images.load`, `images.remove`, new objects) throws the
  prepared scene away. Read results without Blender, or keep one image and `reload()` it.
  Measured with 2.2 million triangles: 3.4 s per picture, 0.2 s after the fix; 640 pictures went from 26 min to
  2.4 min with identical numbers.
- An uncompressed EXR is read by numpy in milliseconds (one part, scan lines, RGB, 32-bit float,
  `exr_codec = 'NONE'`; channels are stored as B, G, R):
  ```python
  q = np.fromfile(path, 'u1')[-H * (8 + 12 * W):].reshape(H, 8 + 12 * W)
  assert (q[:, :4].copy().view('<i4')[:, 0] == np.arange(H)).all()   # line numbers: the layout is as expected
  bgr = q[:, 8:].copy().view('<f4').reshape(H, 3, W)
  ```
- **Baking one object's colours**: link the object to a new, empty scene and bake there with
  `bpy.context.temp_override(scene=…, view_layer=…, active_object=…, object=…, selected_objects=[…], selected_editable_objects=[…])`.
  In the full scene each bake sends everything: 17 s per object, 0.8 s in a scene of its own.
  Hiding the other objects does not help.
- **Workers**: independent pictures can be shared by several Blenders. Start with 2–3 and measure before adding more: each
  needs its own copy of the scene in the card's memory and its own processor time. Fix the waiting first; six workers
  with the fault above were 11 times slower than three without it. Pack the scene into a small file for them, and
  let the parent check that every worker finished and that the counts add up.

## 3. The card works: give it less
- **Samples**: with a denoiser, compare 1/2 and 1/4 of the samples against a reference of 1024 or more, in the hardest
  room (small lamps, evening). In lightmaps 160 instead of 320 took half the time with a mean difference of about 1 of 255.
  Compare numbers *and* look at both pictures side by side.
- Bake objects of one room joined, in one call: every call has a fixed start (1.7 s in a house of 2.2 million triangles).
- Bake only what is seen, at the density it is seen. Lower `max_bounces` only after a comparison.
- When one job already keeps the card above 90 %, a second one beside it only slows both down.
- Look at free graphics memory and RAM before a long job. A local language model can hold 9 GB of the card and 20 GB of RAM while it does
  nothing: helpers then end without a result, or everything runs from slow memory. Ask before stopping somebody's program, stop it the
  way its supervisor offers (or it is back in seconds), and start it again afterwards.
- `use_persistent_data` keeps scenes on the card between pictures. Use it only with several gigabytes free.

## 4. The card has nothing to do: share the single-core steps
Unwrapping, packing of UV islands, joining, booleans and exporters use one core and never the card. A long job is often
mostly this. Print the time of every step, tell the user which steps cannot use the card, and share out the slow ones:
- Start the same script again as 3 helper Blenders (`subprocess.Popen([bpy.app.binary_path, '-b', bpy.data.filepath, …, '--helper'])`)
  and let the parent work too. Each takes the next free item by creating a file `ITEM.busy` with `os.O_CREAT | os.O_EXCL`:
  no list to divide beforehand, and the largest items go first.
- A helper writes its result with numpy under a temporary name and renames it when complete; the parent waits for all,
  stops if one ends with an error (`--python-exit-code 1`) and loads the arrays with `foreach_set`.
- Works only if every Blender builds the same meshes in the same order: sort before joining.
  Unwrapping 20 rooms went from 243 s to 96 s with identical coordinates; the largest room sets the limit.
- `pack_islands` with `shape_method='CONVEX'` is slow for many islands; keep it for rooms where the denser layout is worth it.
- Count on about 1.5 GB of memory per helper. Do this while the card is idle, not beside a bake.
- Repeat only the step that changed. A fault made by the web export needs no new bake.

## 5. Prove it
Keep the old result and compare: identical arrays for counting, difference per pixel for pictures. If a clever new
method disagrees with the old one, check some disputed items with an independent calculation (`BVHTree.ray_cast`) before
believing either.
- **Baking many small pieces into one picture**: a bake also writes the texel next to a face. Leave at least one empty
  texel between pieces, and count written texels by alpha, or neighbours overwrite each other without any warning.
- Never sum huge and tiny values with running totals over a picture: the small ones vanish.

Report the time before and after, and how the results were compared.
