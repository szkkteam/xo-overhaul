# Division Minigun MK-1 · model review

[Matched V1 and V2 renders](renders/division_minigun_v2_before_after.png) · [Three finishes](renders/division_minigun_v2_views.png) · [FBX grip check](renders/division_minigun_v2_grip.png)

## Ranked findings and changes

| Rank | V1 against the X2 references | V2 decision |
|---|---|---|
| 1 | In profile the inner pair of barrel rows is separated by a wide dark channel. It makes the two close pairs look like two solid rails. The icon relies on evenly repeated lines for its rotary silhouette. | Turned the six tubes 30° around the original axis. Three evenly spaced rows now show daylight between them. The front quarter still shows six open bores. |
| 2 | In the supplied soldier render, the bridge, receiver and drum run together. The accelerated LMG has stronger steps between metal, dark furniture and its yellow markings. V1's grain also softens the thin edge highlights. | Raised barrel steel from RGB 89/91/94 to 102/105/108 before shading. Gave the bridge, drum rim and inspection cover distinct values. Kept the near-black stock and grip, reduced grain, and strengthened bevel wear. The alloy panels and ochre collar still match the Division Rifle. |
| 3 | The thin retaining bands lose their shape across the dark tubes at tactical scale. | Widened each band from 26 to 30 mm (+15.4%) and increased its radial thickness from 11 to 13 mm. Kept the latch pads, MK-2 brass and MK-3 light positions. |
| 4 | Four fine longitudinal lines leave the broad receiver roof looking flat beside the raised fittings on the vanilla LMG. The rear transition lacks a clear break. | Added a low chamfered cover and stepped rear latch. Five painted slots, a small ochre tab and short shoulder grooves break up the roof without competing with the carry loop. |
| 5 | The 28-sided drum rim shows straight runs in profile. Small cartridge grooves consume triangles where the rounds disappear behind the feed guides. | Raised the drum to 40 sides. Painted the inner score and case grooves, retaining stepped covers, seven separate rounds and the removable feed assembly. |

## Proportions and fit

The 1,020 mm model is 4.3% longer than the 978 mm accelerated LMG. The shroud is deliberately wider for the rotary cluster. The stock is longer and the drum smaller than in the inventory painting. The supplied soldier pose supports those compromises. The cheek, shoulder pad, trigger grip, rail and hand targets were left in place. The three slanted plates, open bridge and exposed brass feed carry the icon likeness.

## Geometry and export

| Triangles | V1 | V2 |
|---|---:|---:|
| Body | 5,902 | 5,998 |
| Magazine and feed | 3,020 | 2,537 |
| **Total** | **8,922** | **8,535** |

- Length × width × height is 1,020 × 132 × 336 mm. The handle peaks at 234 mm. The wider bands add 2 mm to overall width.
- Hidden-face sampling culled 468 body and 427 magazine triangles before unwrapping. The two objects are tested separately to preserve surfaces exposed when the drum is removed. Bands meet the tubes, the feed overlaps the drum, and the lid seats into the roof. Intersecting parts retain partially covered triangles. Visibility sampling cannot prove every interior fragment is gone.
- Reimported both FBXs. The two mesh transforms and both socket transforms match V1. Blender applies the same X-axis conversion to every imported object. Socket rotations are zero relative to the body and in the source blend. Blender positions in metres are `muzzle (0, -0.680, 0.120)` and `left_handler (0, -0.285, 0.050)`.
- One shared material, custom normals, triangles only, no duplicate vertices within 0.001 mm and no duplicate triangle indices. The 1,024² UV layout has zero overlapping pairs and 48.85% coverage. All four PNGs loaded at the expected size. Only MK-3 uses emission.

## What remains visible at game scale

I kept the 30° turn. At 90 px the side view has three readable strokes. V1's widest gap was in the middle, where the dark hub filled part of it. V2 hides that hub behind the middle stroke. At 45° elevation both versions have some tube overlap. V2's brighter parallel edges, two bands and brass feed remain distinct. The cost is a less even straight-down view, where the paired rows now overlap. The 4× inset enlarges the actual 90 px sample. Fine screw slots, grip stippling and individual cartridges still merge at this distance. The MK-3 cyan lights remain confined to the shroud slots, clamp pads and drum.

The unmodified `src/grip_views.py` reported **0 vertices inside the left-hand box** on the exported FBX. In both idle and aim, the palm meets the flat rail and the fingers curl around the shroud. The right hand stays behind the feed guides and the butt seats at the shoulder in aim. The drum partly obscures the trigger hand from the feed side. All 66 underside probes met the 50 mm palm plane.

The soldier image supplied for V1 is the engine reference. V2 was reviewed in Blender only. In-game contrast under tactical lighting, mip filtering and moving poses remain unverified.

## Rebuild

Run from the repository root with Blender 5.3 and system Python with Pillow. The comparison loads the existing V1 blend and MK-1 diffuse read-only. Scratch images and grip tiles stay under `tmp/minigun/`.

```powershell
$root = 'art/xo_weapons_division'
$env:TEMP = $env:TMP = (Resolve-Path "$root/tmp/minigun").Path
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python "$root/src/division_minigun_v2.py"
```
