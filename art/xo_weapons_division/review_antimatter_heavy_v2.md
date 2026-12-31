# AntiMatter Heavy · MK-1 through MK-4

[Matched v1 and v2](renders/antimatter_heavy_v2_before_after.png) · [Battle comparison](renders/antimatter_heavy_v2_battle.png) · [Four angles](renders/antimatter_heavy_v2_views.png) · [Icons and meshes](renders/antimatter_heavy_v2_vs_ref.png)

## Visual review in priority order

1. **Class silhouette.** In the supplied v1 soldier views, the heavy and rifle have almost the same profile when the camera looks along the barrel. The vanilla LMGs get their weight from a broad fore-end and deep feed assembly. MK-1 was the weakest match. Its underbarrel hardware collapsed into one thin line. V2 takes the exposed tube from 54 to 67.5 mm diameter, adds a second feed pipe and uses four substantial clamps with three cable spans. The muzzle ring has a wider band along the barrel. MK-2 through MK-4 gain a stepped shoulder and broader muzzle blocks within the 84 mm envelope. The removable cells on MK-1 through MK-3 fill more of the space under the core. Their sides now span 88 mm across the gun, the foot spans 90 mm and the display bars are 32 mm long. MK-4 keeps the seal in place of a cell.
2. **Core silhouette.** The icon has a continuous, legible octagon. In v1 the cage blended into the dark barrel and the shield. The v2 lead bevel traces both outer faces. A 74 mm cage over a 60 mm neck gives a 7 mm step on each side at the barrel joint. The rear receiver is 58 mm wide. The shield still spans 104 mm and the cage keeps its prescribed side-view radii. The jaw tips stand another 4 mm beyond the lip. Narrowing the neck locally preserves the heavy casing and the shield clearance.
3. **MK-4 at battle distance.** The two sides of the v1 slit nearly merged at 90 pixels. The ceramic shutters now have 10 mm light strips on both flanks and the crown. The top opening grew from 56 to 70 mm across and from 24 to 30 mm at its widest point. MK-1 through MK-3 retain one, two and three lit arcs per side and a framed top opening. All four use RGB 156/147/190 for the band and 204/197/230 for the thin inner line. The black sphere or shutter backing stays unlit.
4. **Carry handle.** The narrow v1 posts disappeared against the pale spine from above. A dark floating line was the only cue left. Flared saddles now grow out of the tube or armour, with a 40 mm wide bar, nine raised ribs and two narrow worn bevels. The top remains at Z +262 mm. Repeated ribs merge at distance, but the wider bar and its supports carry the shape.
5. **Surface and mesh economy.** The late marks had evenly repeated plates, with the same marks on every panel. The fourth plate forward from the chamber now has a darker finish and the forward plate loses a corner. The bolt heads, seams and small abrasions remain texture details. The large tube and legs use 16-sided sections, with ten sides on the slimmer MK-1 cable runs. Octagonal casing flats and angular muzzle jaws follow the icons. Reworking the cell as a shell removed the solid wall behind the recessed display. Simpler folded legs free triangles for the handle, clamps and chamber.

## Geometry and fit

| Mark and grip views | v1 tris | v2 body | v2 cell | v2 total | Spare to 6,500 | Atlas coverage | Left box |
|---|---:|---:|---:|---:|---:|---:|---:|
| [MK-1](renders/antimatter_heavy_mk1_v2_grip.png) | 6,161 | 5,998 | 208 | 6,206 | 294 | 53.62% | 0 |
| [MK-2](renders/antimatter_heavy_mk2_v2_grip.png) | 5,548 | 5,240 | 208 | 5,448 | 1,052 | 55.33% | 0 |
| [MK-3](renders/antimatter_heavy_mk3_v2_grip.png) | 5,861 | 5,583 | 208 | 5,791 | 709 | 55.50% | 0 |
| [MK-4](renders/antimatter_heavy_mk4_v2_grip.png) | 5,104 | 5,109 | — | 5,109 | 1,391 | 56.86% | 0 |

The icon comparison uses 1.5 pixels per millimetre. The grip, trigger, receiver, stock, shield and socket locations follow v1. The cage centre stays at Y −140 mm and Z +135 mm. The resulting chamber sits closer to the shooter than in the icons, leaving room for the support hand. The cell occupies Y −182 to −90 mm and ends at Z −105 mm. Within the hand limits it remains taller and narrower in profile than the icon. The 56 mm palm rail and folded bipod keep their clearance under the barrel.

The generator welds coincident vertices, removes covered triangles by ray testing before UV packing and clips candidate triangles against the reserved hand volume. It checks the complete body and cell atlas for UV triangle overlap. Fitted parts intersect at their seats. Sampling for hidden surfaces cannot prove that every partially covered triangle is necessary.

Two defects showed up during the render check. A reversed section on the rear MK-1 clamp produced a black rectangle. The generator now checks the order of the tapered section. On MK-3, the muzzle block shared a plane with its armour and the new shoulder crossed the rear tile. The block now sits 2 mm inside each jaw and the shoulder narrows beneath the armour on both late marks.

## Export and inspection

The unchanged `src/grip_views.py` imports the final FBX of each mark. The idle and aim rows use the vanilla hand guides. The tool loads only the diffuse texture, so its dark light strips and the highlight it adds to the sphere are unsuitable for judging emission. The hand-box count covers the support hand. Finger clearance throughout the animation and v2 appearance in the game remain unverified.

The shared support socket is (0, −0.285, 0.050) m. All muzzle sockets are at X 0, Z +0.135 m and Y −0.716, −0.788, −0.814 and −0.806 m respectively. Each Blender scene creates both empties with zero rotation. The FBX retains the original object names including `_mag` on MK-1 through MK-3. MK-4 has one mesh.

I inspected all eight grip views per mark. The palm meets the underside in idle and aim. The MK-1 thumb rises beside the narrowed clamp, and the cell sits aft of the fingers on all three open marks. The right hand keeps the v1 grip and trigger position. The fixed side cameras trim the long muzzles on the later marks. The full silhouettes are visible in the separate model sheets.

I reimported all four FBXs in Blender 5.3.1 and checked the object names, socket translations, triangle counts, positive face areas, custom normals, single shared material and UV bounds. Each of the four 1024² emission PNGs contains both specified colours. In the corresponding diffuse images every pixel with nonzero emission reads exactly 9/8/13, including antialiased edges and padded texels. The shared atlas uses baked short-range occlusion, with extra texel density on the light guides. The core stays sharp in close-up. The tiny scratches and fasteners soften first with distance.

## What survives at 90 pixels

The comparison uses the original v1 Cycles renders and the same orthographic framing, lights and 48° elevation for v2. Each pair uses a common crop reduced to 90 pixels wide. The enlarged samples repeat those pixels at 4×. The projected area below is the sum of alpha over the full-resolution gun. Luma is the alpha-weighted mean of the gun's rendered sRGB values on a 0–255 scale, excluding the backdrop.

| Mark | Battle area change | v1 mean luma | v2 mean luma |
|---|---:|---:|---:|
| MK-1 | +4.6% | 46.5 | 46.7 |
| MK-2 | +1.5% | 40.6 | 42.2 |
| MK-3 | +0.6% | 65.3 | 66.9 |
| MK-4 | +0.3% | 70.0 | 68.9 |

MK-1 changes most, gaining 12.9% in overhead area. The four clamps divide the tube into short, heavy sections. The added mass is subtler on the enclosed marks, particularly MK-4. The shoulder, handle and broader cell do more work than the small change in muzzle width. The black centre and grey-violet frame remain visible on the first three. MK-4 shows a distinct dark slash on top and a pale edge on the side. The two are still small at native resolution. Individual arcs, multiple feed pipes and cell bars are close-view details.

The base palette is unchanged. The worn bevels and revised light guides change the image average slightly, most noticeably on MK-2 and MK-3. The broad polymer, steel and receiver colours retain v1's dark finish. MK-4 is darker on average in the battle view. The supplied soldier shots establish v1's in-engine appearance only.

## Files and rebuild

- [Generator](src/antimatter_heavy_v2.py)
- [Models](models/) use `antimatter_heavy_mkN_v2.{fbx,blend,json}`.
- [Textures](textures/) use `antimatter_heavy_mkN_v2_d.png` and `antimatter_heavy_mkN_v2_e.png`.
- [Native-size samples](renders/antimatter_heavy_v2_90px.png)

Run `python art/xo_weapons_division/src/antimatter_heavy_v2.py` from the repository root. The default rebuild renders the saved v1 scenes for comparison. Add `--reuse-before` to reuse matching v1 production tiles when available, as in this pass. Use `--mark 3` for one mark, `--grip-only` for the fixed checker or `--sheets` to assemble the four finished sets again. All source, texture, model and render outputs are separate from v1.
