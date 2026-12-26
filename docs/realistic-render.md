# Realistic look (Blender path tracing)

User request, 2026-12-25: "find ways to significantly improve the look of the animations. It should look really realistic. Use my
computer for rendering".

**Not chosen.** The user judged the finished Hjerpefinte on 2026-12-26: "I think it is better with how it was and making it super fast".
The WebGL look stays the default. Do not use this one unless the user asks for it.

`--look realistic` draws the 3D scene of any analysis video with Blender's path tracer (Cycles) instead of WebGL. Only the
picture changes. The trace, the timeline, the camera, the captions and every check of docs/video-workflow.md stay the same.

## Commands

```sh
node scripts/video.ts stills hjerpefinte --look realistic --frames 97,480     # a few pictures
node scripts/video.ts draft  hjerpefinte --look realistic                     # half size, for checking the motion
node scripts/video.ts final  hjerpefinte --look realistic                     # 1920x1080
```

- `--samples n`: light samples per pixel (default: `samples` in `assets/realistic/look.json`). `--blender <path>`: else `$BLENDER`,
  the Mac application, or `blender` on the path.
- Files get `-realistic` in their name and go to `out/`. A committed export and its report are never replaced.
- On the user's Mac add `--gl angle --browser <headless shell>` and set `PYTHON` to a Python with shapely (the move check needs it).
- **A stopped render continues.** Every picture goes into the scene cache as soon as it is drawn and checked; run the same command
  again and only the missing ones are drawn.
- Needs Blender 5.3 (made with 5.3.1) and, in practice, a GPU. Without a Metal GPU it falls back to the CPU (not tried).

## How it works

1. `assets/realistic/build_scene.py` opens `assets/scene/full_static_appearance.blend` (scripts off) and builds the scene once per
   look. Goals, end screens, figures with their back prints, and the puck keep their meshes and places.
2. `src/model/shutter.ts` gives every frame an exposure: the pure pose and camera when the shutter opens, in the middle and when it
   closes (half a frame long). The middle is exactly the frame's own state. An exposure never crosses into another segment or
   a camera cut, so freezes stay sharp.
3. `assets/realistic/render_states.py` poses the scene from those numbers and draws it: motion blur, depth of field focused on the
   camera's target, denoising. It reports the pose and camera Blender really used.
4. `scripts/video.ts` compares that report with the pure state (at most 0.001 mm or degrees, camera 0.02 mm) before the picture
   enters the cache, then lays the captions over it as always.

The cache namespace holds the hashes of the scripts, `look.json`, the textures, the room light, the source scene and geometry, the
Blender version, size and samples. Changing any of them starts new pictures.

## What was changed for the eye

| Part | Before | Now | Source |
| --- | --- | --- | --- |
| Light | even light, no shadows | a photographed room (Poly Haven, CC0), a lamp and a window | ASSUMED |
| Ice | matt, blurred print | glossy sheet with a clean print, faint scratches and reflections | marking places from the old texture (overlap 0.92); gloss and scratches ASSUMED |
| Slots | stepped edges, flat colour | smooth edges, a black runner 2.6 mm below | centre lines and widths from `data/geometry.json`, moved at most 0.6 mm; depth ASSUMED |
| Goal opening | ragged tracing of what showed through the net | clean opening with rounded front corners, black tray, two pegs | overhead photo; hidden rear edge and depth ASSUMED |
| Frame | grey boxes | one black moulding with a rounded rail and white board strip | official photos; profile ASSUMED |
| End screens | milky | clear sheet with bright cut edges | official photos |
| Figures | flat paint | moulded plastic; soft highlights. Skaters: shading averaged over 1.5 mm, shape untouched | the user's figure photos |
| Added | - | score counters, rods with red handles, legs, a wooden table | official photos; the table is ASSUMED |

No sponsor or product print is added (decision D6). All numbers are in `assets/realistic/look.json`. The colours are shown with
Blender's "Khronos PBR Neutral" transform, which keeps the kit colours closer to the photos than the film-like AgX.

`assets/realistic/make_ice_maps.py` makes the two ice textures (needs numpy and OpenCV).

## First full video

Hjerpefinte, 2026-12-26, on the user's MacBook Air (M1, on the charger): 807 frames, 1920x1080, 30 fps, 64 samples. 328 different
pictures took 3 h 54 min (about 43 s each; the captions and the encoding 24 s). Every picture passed the pose and camera check (largest pose
difference 0.00003, camera 0.00007 mm). Looked at: a contact sheet of every 27th frame and four full-size frames. The change from frame to
frame was measured over the whole video: still parts do not change, and the largest changes are in the same camera moves as in the old look.

## Limits

- The smoothed slot edges and the goal pegs are drawn only. Contact checks still use the traced geometry, so the puck can pass where
  a peg is drawn. No saved trace has been searched for that.
- The rod handles do not slide or turn with the figures.
- The room light is a photograph of an unrelated room, not the user's.

## Credits

Skater: "thing:6898521" by MAVRIS, CC BY-SA (docs/skater-stl.md). Goalie: the user's resculpt. Room light: "Brown Photostudio 02",
Poly Haven, CC0.
