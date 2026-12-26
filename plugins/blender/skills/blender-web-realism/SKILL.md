---
name: blender-web-realism
description: >-
  Make a three.js walkthrough of a Blender scene look more like the Cycles render without losing frames on
  phones and tablets: choose effects by measured gain and cost, light maps without blotches in dark rooms,
  blades of grass, reflections, bloom, KTX2, quality that adapts to the device. Use when a web walkthrough
  looks flat, blocky, noisy or plastic, when the evening light has squares on the walls, when somebody asks
  for game-like graphics or better realism in the browser, or when an added effect made it slow.
---

# Realism in the browser that costs (almost) nothing

Games on phones look good because the expensive work is done **before** the frame: light is baked, detail sits in
textures, and what is left is calculated only where one looks. Work in that order. For the pipeline itself (bake, merge,
visibility) see the skill `blender-web-walkthrough`.

## 1. Compare before adding anything
1. Render the same camera in Cycles and in the browser, by day and in the evening, and put the pictures side by side.
   Set the exposure of the walkthrough in the test camera too, or you judge the wrong thing.
2. Name the largest difference in plain words ("squares on the wall", "the lawn is a carpet"). Fix that one first.
   The popular effect is often not the one that is missing.
3. After the change take the same views again, with the effect on and off, and measure both. **Nothing to see: remove it**,
   however cheap it is.

Measured on one house with baked light (2360 × 1650 pixels, desktop card, so read the ratios, not the milliseconds):

| Change | Seen | Cost per frame |
|---|---|---|
| Fourth-root light maps instead of sRGB | very much, in every dark room | none; the files grow 1.7–3.5 times |
| Blades of grass around the feet, 14 layers | very much outside | +0.4–0.7 ms on 0.8–1.5 ms; nothing when no lawn is near |
| Relief (bump) and roughness from the colour texture | nothing, even at 5 times the strength | up to +0.4 ms |

The relief failed because baked light has no direction: a normal map only bends the reflection, and on matt floors there is none.
It pays on glossy surfaces, or with directional light maps or a real light.

## 2. Light first
- **Squares or blotches in dark places**: one spot beside a lamp sets the cap of the light map, and the rest of the room lives in
  the lowest 1 %. sRGB leaves about 20 shades there and lossy WebP or AVIF turns them into blocks; a higher quality setting
  hardly helps. Store the fourth root and undo it in the shader:
  - bake: `value = (light / cap) ** 0.25`, plus noise of ±0.5/255 before rounding;
  - file: AVIF with `chromaSubsampling: '4:4:4'`, quality about 88. WebP always halves the colour, which leaves pale blotches on evening
    walls even at quality 98, and its files were larger. Encoding uses the processor: about 2.5 minutes for 80 maps;
  - texture: `colorSpace = NoColorSpace`; shader: `root = texel.rgb * texel.rgb; light = root * root * cap;`
  - do the same for light stored in vertex colours.
  In two dark rooms the error of the darkest-hit 5 % of the surface fell from 16–19 % to 7–8 %.
- Judge an encoding by the **relative** error of the light in blocks of 4 × 4 texels, not by PSNR, which sees only bright places.
- Spend texels where one stands close, not evenly. Fill the gaps between UV islands before making mipmaps.
- Do not add an ambient or hemisphere light over baked light: recesses start to glow and everything looks pasted on.
- Dim reflections in dark corners by the baked light at that point (not on metals and mirrors).
- One tone mapping, the same as in Blender (AgX has a "look" that three.js leaves out). Raise contrast in the light, not with a
  curve after the tone mapping: that flattens wood, plaster and leaves.

## 3. Effects by place, not over the whole picture
| Wish | Cheap way | Avoid |
|---|---|---|
| Grass | shells around the camera: [references/grass-shells.md](references/grass-shells.md) | a mesh of blades over the whole lawn |
| Reflections in a room | one baked panorama per room, corrected for the walls (box projection) | screen-space reflections, which vanish at the edges |
| Polished floor, still water | one mirrored render at half size, only while it is in view | a live cube camera |
| Glow of lamps | a soft additive picture at each lamp | full-screen bloom |
| Real bloom | HDR target, threshold above the brightest sunlit wall, half size or smaller with a chain of down and up samples | a low threshold: white walls start to fog |
| Contact shadows | bake them; dark soft spots under things that move | screen-space occlusion on top of baked occlusion (counted twice) |
| Bright outside, dark inside | ease the exposure over about half a second at the door | adapting to the average of every frame |
| Glass in the ground, lampshades | base colour of what lies behind, low roughness, light of its own in the evening | `transmission`: it draws the whole scene once more |

Every full-screen pass costs phones twice: the picture leaves the fast tile memory, and the built-in antialiasing goes with it.
Allow at most one there, and none if the look does not depend on it.

## 4. Let the device decide
- Draw only when something moves; standing still, draw one last picture at full sharpness.
- Watch the median of about 20 frames. Late: first fewer layers and effects, then fewer pixels. Try the better level again after a few
  seconds, more rarely each time it fails. A phone saving its battery draws 30 at most: if less work does not help, go back to full quality.
- **Memory kills phones before speed does.** An unpacked 2048 × 2048 map takes 22 MB with mipmaps, whatever its download size, and day and
  evening of 20 rooms came to about 900 MB: the browser threw the page away and opened an old copy of it. Give phones maps of half the
  size (a quarter of the memory), and remember the place so that a reload is not noticed.
- KTX2: UASTC without rate optimisation looked better than WebP at quality 92 and takes a quarter of the graphics memory, but the
  download was 8 to 14 times larger. ETC1S and rate-optimised UASTC looked the same or worse. Use it when memory is the limit, not by default.
- Compile everything behind the loading screen (`compileAsync`, then one frame with culling off), or the first look at each room stutters.
- `transparent` with `DoubleSide` draws twice. For leaves and grass use `alphaToCoverage` with MSAA: no sorting, soft edges.

## 5. Measure honestly
- Same page, same camera: switch the effect on and off in turn, at the pixel count of the target tablet, several rounds, take the median.
  Force the card to finish with a one-pixel `readPixels` after a batch of frames.
- Nothing else may use the card meanwhile: a render or a local language model makes every number worthless.
- A desktop card is many times faster than a tablet. Report the ratio, and say so if nobody tried a real phone.

## Sources
The advice was checked against, and partly inspired by, these public skills (read, not copied):
[scottstts/Threejs-Awesome-Graphics-Agent-Skills](https://github.com/scottstts/Threejs-Awesome-Graphics-Agent-Skills) (MIT),
[CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) (MIT),
[majidmanzarpour/threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills) (MIT),
[gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Apache-2.0).
The bloom chain follows Marius Bjørge, "Bandwidth-efficient rendering", SIGGRAPH 2015.
