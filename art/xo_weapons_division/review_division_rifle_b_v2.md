# Division Rifle MK-2 and MK-3 | V2 review

[Matched V1 and V2 renders](renders/division_rifle_b_v2_before_after.png) · [Icon comparison](renders/division_rifle_b_v2_vs_ref.png) · [Model views](renders/division_rifle_b_v2_views.png)

## Fixes ranked by visual impact

1. **MK-3 metal was too light and blue.** In the supplied soldier views, the sight, magazine and plates read as one slate shell. The icon uses much darker metal, with narrow highlights separating assemblies like those on the vanilla LMG. V2 darkens the receiver, plates, sight, magazine and polymer, reduces broad reflections and concentrates wear on the edges. In the matched side renders, median RGB in the fore-end sample dropped from 75, 90, 107 to 56, 64, 75.
2. **MK-3 lights leaned cyan.** They drew more attention than the fork and differed from the finished minigun. V2 puts an ice-blue gradient over dark blue backing. Fully lit emission texels (blue at least 248) average RGB 119, 188, 251. Centres reach 137, 202, 255. The narrow dark lip remains visible around the plate lights.
3. **MK-2 brass looked uniformly yellow.** The tube and magazine base competed with the silhouette in the engine poses. The new ochre finish has a darker lower half, a narrow worn highlight and recessed seams. The tube sample dropped from RGB 161, 132, 77 to 107, 84, 52. The magazine foot now flares toward the sole and has a thicker lower section, closer to the icon.
4. **Front joints and fork openings lacked depth.** V1's bright inner barrel and similarly lit webs flattened the split. Both marks now have a deeper break behind the front collar. MK-3 has darker, wider diagonal webs and a narrow reflection along the inner tube. The seven bays are clearer in profile.
5. **The block sight read as a slab.** V2 builds the shoulder, dark lid joint and bevel into a continuous shell. A thin cap line catches the light from above. The existing adjustment dial, lens and mounting position stay in place.

## Shape and readability

The MK-1 stock, swept grip, trigger and receiver give both upgrades a consistent silhouette. The four plates and scope distinguish MK-2 from the three plates, toothed rail and fork on MK-3. Relative to the icons the undersides sit higher and the magazine stays at the approved chassis position to preserve hand contact. The brief excludes the lettering.

At 45° and 90 pixels wide, MK-2 keeps its lighter fore-end and warm foot. MK-3 reads through the long dark nose, rail and blue marks. The diagonal openings merge into a dark strip at this size. Screw slots, grip checks and the lid seam are close-up details. The end rings show slight faceting in enlarged oblique views, with no obvious stepping at battle scale. The broad bevels do more work here than extra sides on the cylinders would.

The comparison uses V1's saved meshes and materials with the same orthographic cameras, scale, light rig and view transform as V2. Each inset is 90 pixels wide at native sheet resolution. The reference board uses the supplied inventory images. The 1024² maps retain baked ambient occlusion, subdued top faces and fine edge wear. The comparison shows less grain across the flat faces and sharper breaks at the collar and fork.

## Mesh and export checks

| Mark | V1 body + mag | V2 body + mag | V2 total | Spare to 6,500 | L × W × H in mm | UV coverage |
|---|---:|---:|---:|---:|---:|---:|
| MK-2 | 5,219 + 296 | 5,292 + 476 | **5,768** | 732 | 1,009 × 64 × 283.7 | 52.99% |
| MK-3 | 5,163 + 188 | 5,156 + 188 | **5,344** | 1,156 | 1,009 × 64 × 281 | 55.21% |

The MK-2 band now shares the magazine skin, removing its buried caps. The tube seats directly under the plates without a filler slab. The visibility pass removed 426 covered body triangles on MK-2 and 1,012 on MK-3 before UV packing. Fitted pieces still intersect at joins. Sampled visibility cannot certify that every partially obscured triangle is visible from outside. The stills show no obvious holes or coplanar speckling.

Both combined body and magazine UV layouts passed with zero overlapping triangle pairs. Each reimported FBX has two named triangle meshes, custom normals, one shared material, one UV layer per mesh and zero duplicate vertices within 0.001 mm per object. Both saved Blender files loaded their relative 1024² texture links. MK-2 has diffuse only. MK-3 adds emission.

## Hands and sockets

[MK-2 grip sheet](renders/division_rifle_mk2_v2_grip.png) · [MK-3 grip sheet](renders/division_rifle_mk3_v2_grip.png)

Both socket matrices match the V1 FBX reimports exactly. The authored empties have zero rotation. In Blender metres, `muzzle` is (0, −0.717, 0.090) and `left_handler` is (0, −0.285, 0.050). Clipping the reimported triangles against all six hand-box planes found zero intersections on either mark, including the magazines.

The unmodified `src/grip_views.py` reported **0 vertices inside** for each mark. In both idle and aim, the support palm meets the MK-2 tube or the MK-3 lower strip, and the firing hand stays at the grip. The fingers overlap the side plates in projection, particularly the aiming thumb. The reserved box tests clearance under the weapon, not every finger. A separate V1-to-V2 comparison found identical grip and trigger vertex positions and zero height change across 414 underside samples per mark. The grip tool uses only diffuse colour, so the MK-3 lamps appear dark on these sheets.

The supplied engine poses establish the V1 hold. V2 checks used Blender and the supplied hand guides. Unity lighting, bloom and live animation remain unverified for V2.

## Reproduce

From the repository root in PowerShell, with Blender 5.3 and Python with Pillow available, run

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python art/xo_weapons_division/src/division_rifle_b_v2.py -- --grips
```

The [generator](src/division_rifle_b_v2.py) reads the original blends for the comparisons. The [MK-2](models/division_rifle_mk2_v2.json) and [MK-3](models/division_rifle_mk3_v2.json) manifests list the texture paths, objects, sockets and dimensions. Each matching FBX and blend sits beside its manifest.
