# Grass as shells

The lawn is drawn several times, each copy a little higher; every copy shows the cross-section of the blades at its height.
No model to download, one draw call per lawn mesh, light from the lawn's own light map.

## What makes it cheap
- **Only the lawn near the feet.** Keep the triangles of the lawn sorted by nothing at all; when the walker has moved a metre, write
  the indices of those within about 7 m into an index buffer and set the draw range. A few thousand triangles take well under a millisecond.
  No lawn near: `visible = false`.
- **Top layer first** (`level = 1 - gl_InstanceID / layers`): it writes depth and hides the layers below, which then cost nothing.
- **`discard` before the lighting**: put the pattern right after the colour texture is read.
- **`renderOrder` after** everything solid, so that covered grass is not calculated.
- Layers are one uniform and `instanceCount`: 14 on a computer, 8 on a phone, 5 when frames come late.

## Setup
```js
const shells = new InstancedBufferGeometry();
for (const [name, a] of Object.entries(lawn.geometry.attributes)) shells.setAttribute(name, a); // shared, no copy
shells.setIndex(nearIndex); // Uint32 BufferAttribute of the full length, refilled every metre
shells.instanceCount = layers;
material.alphaToCoverage = true; // soft edges with MSAA, no sorting
const mesh = new Mesh(shells, material); // a copy of the lawn's material, light map included
mesh.frustumCulled = false;
lawn.add(mesh); // after walking through the model, or the walk finds the new mesh too
```

## Vertex, after `#include <project_vertex>`
```glsl
level = 1.0 - float(gl_InstanceID) / layers;
vec3 at = (modelMatrix * vec4(transformed, 1.0)).xyz;
spot = at.xz;
away = distance(at.xz, cameraPosition.xz);
mvPosition.xyz += viewMatrix[1].xyz * level * 0.042; // straight up, in metres, whatever the scale of a quantized mesh
gl_Position = projectionMatrix * mvPosition;
```

## Fragment, after `#include <map_fragment>`
```glsl
const float cell = 0.0105; // one blade per square centimetre
vec2 wave = vec2(sin(spot.x * 9.0 + spot.y * 4.0), cos(spot.y * 11.0 - spot.x * 5.0)); // tufts lean their own way
vec2 p = (spot - wave * level * level * 0.012) / cell;
vec3 dice = hash32(floor(p)); // any hash without sine
float high = 0.45 + 0.55 * dice.x;
vec2 off = fract(p) - 0.5 - (dice.yz - 0.5) * (0.35 + 0.5 * level);
float wide = 0.46 * sqrt(max(0.0, 1.0 - level / high));
float pixel = max(length(fwidth(spot)) / cell, 0.0001);
float share = clamp((wide - length(off)) / pixel + 0.5, 0.0, 1.0);
share = mix(share, wide * wide * 3.0, smoothstep(0.7, 2.0, pixel)); // finer than a pixel: the average, not noise
share *= 1.0 - smoothstep(3.9, 6.6, away);
share *= 1.0 - smoothstep(0.3, 0.6, texture2D(bare, plotUv).r); // stones and paving
if (share < 0.12) discard;
diffuseColor.a = share;
diffuseColor.rgb *= mix(0.42, 1.6, level) * (0.8 + 0.4 * dice.y); // dark at the root, light at the tip
```

## Traps
- **Grass through the stepping stones.** The lawn mesh usually goes on under them. Draw everything that lies in the lawn once at load
  time from above, white on black, into a small `RedFormat` target (3 cm per pixel is enough) and read it in the shader.
- **A ring where the blades end.** Tint the plain lawn so that its average equals the grass, and fade over at least 2.5 m.
- **Grass on the grass.** Adding the shells while traversing the model makes the traversal visit them and give them the plain material again:
  collect the lawns first, add afterwards.
- Light per vertex that changes between day and evening is an attribute: set it on the shells too.
