# MAG Rifle MK-1, MK-2 and MK-3 | v2 review

[Matched before and after](renders/mag_rifle_v2_before_after.png) · [Three views](renders/mag_rifle_v2_views.png) · [Current designs and models at equal scale](renders/mag_rifle_v2_vs_ref.png)

## Fixes ranked by visual impact

1. **Overhead glare.** In the [original soldier poses](renders/mag_rifle_posed.png), the return yoke on MK-2 and MK-3 reads as a continuous white stripe. The rail tops and coil flanges have the same problem on all three. This competes with the coil count, the strongest identifying feature from above. V2 reduces the painted RGB values on upward steel by 25% on horizontal flats, tapering to zero on vertical faces. The bolt heads and milled yoke edges remain legible.
2. **Weak separation between materials.** The [vanilla rifles](../_reference/renders/vanilla_advanced_rifle_views.png) separate broad light shells from dark frames even at thumbnail size. V1 put the stock, receiver and magazine close together in grey. V2 gives the frame a warm near-black base, lifts the upper steel panel, darkens its lower lip and deepens contact shadows. The split between the light plate and dark action now carries the receiver at small sizes.
3. **Copper lacked depth.** Wide orange highlights flattened the windings, especially on the top corners. Each turn now has a burnt groove, a narrow ridge highlight and a darker lower half. The colour continues around the rounded sleeves. A separate emission map lights only the MK-3 axial guide and lower winding strips.
4. **Missing family details.** MK-2 and MK-3 had a blank plate behind the indicator and bare rail gaps. Both now share MK-1’s raised dark panel, four baked slanted vents, slotted upper strip, screws and three stencil ticks. The port surround widens with the bar count. Its MK-3 rear corner follows the vent slope. Paired teeth occupy open bays, leaving daylight around the axial guide. MK-1’s raised vent pieces became baked recesses, saving triangles and removing the raised-fin look.
5. **Soft receiver and magazine.** Uniform texture density spent too much space on small parts and bore walls. Larger side charts sharpen the plate edges, stamped magazine wells, witness holes and band shadows. Both sides retain unique UVs in one 1024 × 1024 atlas per mark.

## Profile, surfaces and hold

The design already reads as a human coil rifle. The twin rails, rounded rectangular coils, iron posts on MK-1, enclosed sight on MK-2/3 and four-cell stock on MK-3 are distinct from the white and blue vanilla gauss rifle. The three lengths and the change from an open stock to a solid one match the supplied side designs. The magazine extends roughly 32 mm farther down than the drawing’s y = 164 baseline implies. Its base stays at −55 mm to preserve the brief and the approved hold.

The one-segment bevels give the receiver clean planes. The round cable and guide have 16 sides. A few flats remain visible on the flange corners at close range. I kept those facets because the corners read smoothly at combat scale. The foregrip, rear coil and cable are close together by design. The cable clears the palm and the coil sits above the rest. The teeth have open roots inside the rails. Before packing UVs the generator probes triangle centres, corners and edge midpoints for visibility, removing covered faces separately on the body and removable magazine. This is a sampled visibility check. Small intersections at mechanical joints remain intentional.

## Export checks

| Mark | v1 body + mag | v2 body + mag | Total v1 → v2 | Length | Plate and mag px/m v1 → v2 | Hand-box vertices |
|---|---:|---:|---:|---:|---:|---:|
| [MK-1](renders/mag_rifle_mk1_v2_grip.png) | 4,895 + 118 | 4,487 + 118 | 5,013 → 4,605 | 908 mm | 1,104 → 1,770 | 0 |
| [MK-2](renders/mag_rifle_mk2_v2_grip.png) | 4,543 + 162 | 5,051 + 162 | 4,705 → 5,213 | 969 mm | 998 → 1,576 | 0 |
| [MK-3](renders/mag_rifle_mk3_v2_grip.png) | 5,042 + 206 | 5,514 + 206 | 5,248 → 5,720 | 1,033 mm | 922 → 1,456 | 0 |

All marks stay within 4,500–6,500 triangles. The visibility pass removed 471, 419 and 416 body triangles respectively, plus 14 on each magazine. The reimported FBXs have two triangulated meshes, one shared material, custom normals, zero degenerate triangles, zero coincident vertices within 0.001 mm per mesh and zero UV overlap pairs. Texture density was measured from UV area over geometric area on the broad plate and magazine faces. The saved Blender files resolve their relative texture paths.

The imported v1 and v2 socket matrices match. In Blender metres, `left_handler` stays at (0, −0.285, 0.050) and `muzzle` stays at (0, −0.627 / −0.688 / −0.752, 0.116). The saved empties have zero rotation. World-space contact vertices at the grip and underside and all magazine vertices match v1 to 0.001 mm. The fixed [grip tool](src/grip_views.py) uses the diffuse map alone. In both idle and aim the palm meets the underside, the thumb rises beside the rear coil and the trigger hand stays behind the magazine.

## What survives at battle size

At 45° elevation the 1× images span 83, 89 and 95 pixels. View the [comparison](renders/mag_rifle_v2_before_after.png) at actual size. The coil count, sight shape and solid capacitor stock still distinguish the three marks. The slanted vents merge into a dark wedge. Fasteners, individual windings and ticks resolve only as the camera gets closer. In the matched MK-2 side render, the mean sRGB over the lower front winding dropped from (104, 64, 46) to (77, 45, 35). The sample uses the same 130 × 70 pixel rectangle at (288, 245) in both 2100-pixel source frames.

These are Blender renders and reimport checks. The supplied engine poses establish the v1 hold. A fresh game capture is still needed to judge v2 overhead glare, mip filtering and MK-3 bloom with the game shader. No Unity project, bundle or live mod was changed.

## Reproduction

Run from the repository root with Blender 5.3 and Pillow available to system Python. The [generator](src/mag_rifle_v2.py) uses the preserved v1 Blender files for the comparison and reads the current design PNGs from `refs/`. The comparison uses the same orthographic cameras, lighting, exposure and scale for each pair.

```powershell
$env:TEMP = $env:TMP = (Resolve-Path 'art/xo_weapons_division/tmp/mag').Path
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/mag_rifle_v2.py
```

Files use `models/mag_rifle_mkN_v2.{fbx,blend,json}`, `textures/mag_rifle_mkN_v2_d.png` and `textures/mag_rifle_mk3_v2_e.png`. Scratch tiles are isolated in `tmp/mag/mag_rifle_v2_pass/`.
