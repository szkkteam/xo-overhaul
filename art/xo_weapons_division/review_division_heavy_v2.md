# Division Machinegun · MK-1 to MK-3

[Matched before and after](renders/division_heavy_v2_before_after.png) · [Three views](renders/division_heavy_v2_views.png) · [Icon comparison](renders/division_heavy_v2_vs_ref.png)

## Review in order of visual impact

1. **Folded bipod and silhouette.** In v1 the two tubes project onto one another and disappear into the fore-end. The icons leave a clear gap above the feet. V2 keeps the hinge beside the belt, enlarges its cheeks and pivot, and staggers two round shoes by 17 mm along the gun and 9 mm vertically. The tubes step down only beyond Y −0.394 m. The low foot reaches Z +0.020 m. The higher rear section is intentional to preserve the hold.
2. **Top cover at battle distance.** The original long, evenly lit slab had two painted channels. The vanilla LMGs break this plane with a sight, crosspieces and changes in height. A transverse hinge, raised leaf with two stamped channels and a rear latch now catch separate highlights. The short ochre stripe helps locate the latch from above.
3. **Receiver and stock values.** MK-1 and MK-2 had a cool silver cast beside the finished Division Rifle. The revised warm grey steel sits between dark polymer and the brighter edge wear. On the same unmarked patch of the cover side, median RGB went from 123/129/136 to 103/103/101 and 104/103/101 respectively. That is about a 20% drop in rendered luma. MK-3 uses blue-black plates with thin lighter edges to keep the fork and rail distinct.
4. **Mark identification.** V1's flat yellow bands and saturated cyan lights competed with the belt. MK-2 now uses ochre with brighter rubbed margins on the rings and straps. MK-3 keeps the dark diffuse backing and adds a lighter centre to the ice-blue emission. The exported map ranges from RGB 119/188/255 on full-blue outer pixels to 144/205/255 at the brightest centre. The front ends distinguish the marks at small scale.
5. **Belt box and proportions.** The icons' broad side panels would occupy the support hand. The model keeps its 104 mm fore-aft envelope and 104 mm overall width. The plain front wall now has a strap on a recessed wall with a raised buckle between the pressed ribs. The side retains MK-1's four bolts, MK-2's five vertical vents or MK-3's three horizontal slots. The five exposed rounds keep their spacing and use fewer profile rings to fund the larger hardware.

## What survives at game scale

The matched sheet uses the original and revised Blender meshes with the same orthographic camera, 1.176 m field, light rig, exposure and scale. The second angle looks down at 45°. Open the sheet at 100% to judge the small samples. The guns span 89–90 pixels on olive, charcoal and stone backgrounds. The belt reads as a warm vertical strip, the MK-2 bands survive, and the long MK-3 cage is distinct even when the blue lights shrink to dots. The new legs read most clearly on MK-1 and MK-2. At this distance the two feet merge, the latch becomes a glint and the buckle largely disappears. MK-3 loses some stock contrast on charcoal.

Compared with the vanilla sheet, the Division family has broader, cleaner panels and more regular edges. The slender barrel and three plates, large brake and four plates, and fork with eight teeth match the respective icon profiles. The box is visibly narrower and shallower in profile and the pistol grip retains the Division Rifle angle. The fixed hand positions take priority here.

## Mesh and fit

| Mark | Original tris | V2 body | V2 box | V2 total | Spare to 6,500 | UV coverage | Left-hand vertices |
|---|---:|---:|---:|---:|---:|---:|---:|
| [MK-1](models/division_heavy_mk1_v2.json) | 5,221 | 5,306 | 290 | **5,596** | 904 | 51.66% | 0 |
| [MK-2](models/division_heavy_mk2_v2.json) | 5,887 | 5,813 | 449 | **6,262** | 238 | 57.49% | 0 |
| [MK-3](models/division_heavy_mk3_v2.json) | 5,466 | 5,520 | 290 | **5,810** | 690 | 56.33% | 0 |

All three measure 1.094 × 0.104 × 0.323 m overall, with a top height of +0.198 m. The separate box spans Y −0.182 to −0.078 m. The two unrotated sockets retain the original Blender coordinates in metres, `muzzle` (0, −0.781, +0.105) and `left_handler` (0, −0.285, +0.050).

Each model passed 66 upward probes across the flat Z +0.050 m support. The combined body and box UV check found zero overlapping triangle pairs on each atlas. FBX reimport confirmed two triangulated meshes sharing one material, custom normals, one UV layer per mesh and no coincident vertices within either mesh. Clipping every imported triangle against the six hand-box planes found no intrusions. A separate read of the raw FBX transform properties confirmed the socket translations and zero local rotations.

The 16-sided tubes and single chamfers keep a round highlight at play size. Polygon corners are still visible on the brake and small 10-sided fasteners in close-up. The 1024² atlas carries occlusion, edge wear, slots and grip stippling. The small painted details soften first. The model uses overlapping shells at mechanical joints, with buried triangles culled separately for the weapon and removable box before packing. This sampled visibility test can leave partially embedded faces at joins. The cull removed 958, 1,080 and 1,518 triangles respectively, including each box.

The supplied engine pose shows the Division Rifle. The machinegun checks used the fixed Blender guides for [MK-1](renders/division_heavy_mk1_v2_grip.png), [MK-2](renders/division_heavy_mk2_v2_grip.png) and [MK-3](renders/division_heavy_mk3_v2_grip.png). In both idle and aim, the palm meets the flat underside and the folded feet clear the fingers. The shorter visible section on MK-3 keeps its shoes tucked close to the fork collar. These sheets use diffuse only. Unity lighting, bloom, animated finger contact and in-game acceptance remain unverified.

## Rebuild

Run `python art/xo_weapons_division/src/division_heavy_v2.py` from the repository root with Blender 5.3 and Pillow available. Keep the v1 blends and textures for the comparison. The script exports into `models/` and `textures/`, then calls the unchanged grip checker and composes the sheets in `renders/`. Use `--sheets` to recompose from existing scratch renders.

The standalone checker initially resolved a relative tile path at the drive root and could not save it. The generator passes an absolute output path under `tmp/division_heavy/` and checks for a zero count before copying each sheet.

