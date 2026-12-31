# Division Rifle MK-1 · V2 art review

**Keep V2 for the next in-game check.** At 128 px the three pale blocks on V1's fore-end drew my eye before the scope did. V2 keeps the three-panel rhythm and the heavy magazine. The lower optic now leaves enough space to distinguish the tube from the receiver, especially at inventory size.

[Before and after](renders/division_rifle_mk1_v2_before_after.png) · [Inventory and 128 px](renders/division_rifle_mk1_v2_readability.png) · [Three views](renders/division_rifle_mk1_v2_views.png) · [Against vanilla](renders/compare_vanilla_vs_division_v2.png)

## Five fixes ranked by visual impact

| Rank | V1 critique against the X2 ballistic rifle | V2 change and result |
|---|---|---|
| 1 | The straight, bright shroud makes a heavy horizontal bar. Vanilla narrows toward the muzzle. The three equal plates read almost like separate cases. | Tapered the shield in height and width, slimmed the front collar and muzzle, and darkened the alloy and edge polish. The cool tint still identifies the upgrade. |
| 2 | The tall scope and full pedestal fill more of the skyline than the open vanilla carry handle. At 128 px the scope is conspicuous but the shroud dominates. | Shortened the optic from 212 to 178 mm and lowered its centre by 13 mm. Two feet and round bands replace the solid saddle and squared straps. The silhouette is 19 mm lower overall. |
| 3 | Painted slots have no visible depth in the front-quarter view. The evenly lit side panels flatten together. | Replaced the six primary side slots with bevelled recesses, three per side, with dark backs 7 mm deep. The lip catches light and the far wall is occluded at an angle. They are closed pockets. |
| 4 | An almost rectangular receiver plate and mirrored ejection detail make the action look stamped on. The cheek pad also forms a long, flat step. | Stepped the receiver shoulder, kept the port on the right, added a smaller left-side control, and lowered the cheek pad. The crisp outline is still more angular than vanilla. |
| 5 | Three bright magazine flutes compete with the shroud. The old floorplate crosses the magazine shell. The seam is easy to miss in a side render. | Built the magazine and base as one continuous surface with two wider pressed channels. Reduced the steel contrast and simplified the lower receiver behind the well. |

## Second look

The barrel and scope have smooth highlights at inventory size. Slight polygon edges remain on the front rim at sheet magnification. The long receiver face and underside rail still read as machined slabs. At 128 px the trigger opening, distinct optic, tapered plates and magazine survive. The stencil, grip chequering and individual pins lose definition. The 560 × 224 reference framing shows these details better. These are size proofs for the mesh, without the outline or halo of a finished inventory icon.

The lower slots, top perforations, muzzle slots and rail teeth remain painted. The thin breaks below the upper rail are visible against a light background. The shroud still reads brighter than vanilla's black polymer, deliberately retaining a cool alloy accent. The raised optic and larger magazine leave V2 about 19 mm taller than the vanilla assembly.

## Measurements and checks

| With magazine | Vanilla X2 | MK-1 V1 | MK-1 V2 |
|---|---:|---:|---:|
| Rifle triangles | 4,501 | 4,483 | 4,443 |
| Magazine triangles | 200 | 202 | 188 |
| Total triangles | 4,701 | 4,685 | 4,631 |
| Length × width × height, mm | 990 × 71 × 255 | 1,009 × 68 × 293 | 1,009 × 66 × 274 |
| Diffuse luma, 95th / 99th percentile | 74 / 79 | 79 / 94 | 71 / 83 |

- Measured the full-size `ballistic_rifle_obj__6.obj` and `ballistic_rifle_mag_obj.obj` under `reference/assets/mesh/`. Luma uses 8-bit sRGB channel weights 0.299/0.587/0.114 at UV-covered texel centres, excluding unused atlas space. These figures describe diffuse paint, independent of the lights.
- Blender 5.3.1 rendered the saved V1 and generated V2 with the same orthographic camera, 1.135 m horizontal field, grip origin, softboxes and colour management. Both rows use the same downsampling and placement. The separate vanilla comparison uses the same rig.
- The V2 build culled 463 fully obscured rifle triangles by sampling ray visibility before UV packing. Partially intersecting shells remain around the mount, trim, grip and receiver. The rifle has 485 open boundary edges after culling. It is an assembled game mesh. The visibility test cannot certify that every interior fragment was removed.
- The magazine went from 32 boundary edges and 70 triangle intersection pairs to zero of each in Blender's mesh and BVH checks. Its winding is consistent and its signed volume is positive.
- Reopened the BLEND and independently reimported the FBX in Blender. Both preserved the two triangulated meshes, custom normals, grip origin, dimensions, shared material, linked 512² diffuse with baked ambient occlusion, and both socket positions. V2 UV coverage is 56.48% with zero overlapping triangle pairs.
- Unity import orientation, prefab scale, soldier hand alignment and in-game appearance remain untested. No mod or game files were changed.

## Rebuild

From the repository root in PowerShell, keep the V1 BLEND and diffuse in place for the comparison. The script also reads the extracted vanilla peer and uses system Python with Pillow for sheet layout.

```powershell
$root = (Resolve-Path art/xo_weapons_division).Path
New-Item -ItemType Directory -Force -Path "$root/tmp" | Out-Null
$env:TEMP = "$root/tmp"
$env:TMP = $env:TEMP
& "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python "$root/src/division_rifle_mk1_v2.py"
```

[Source](src/division_rifle_mk1_v2.py) · [BLEND](models/division_rifle_mk1_v2.blend) · [FBX](models/division_rifle_mk1_v2.fbx) · [Metadata](models/division_rifle_mk1_v2.json) · [Diffuse](textures/division_rifle_mk1_v2_d.png)
