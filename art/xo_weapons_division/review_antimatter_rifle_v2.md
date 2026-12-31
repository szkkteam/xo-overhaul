# AntiMatter Rifle MK-1 to MK-4 | v2 review

[Matched comparison](renders/antimatter_rifle_v2_before_after.png) · [Battle at 90 px and 4×](renders/antimatter_rifle_v2_battle.png) · [Four views](renders/antimatter_rifle_v2_views.png) · [Icon comparison](renders/antimatter_rifle_v2_vs_ref.png)

## Critique and changes, ranked by impact

1. **The core disappeared at combat distance.** In the supplied v1 soldier views, the rim was thinner than a pixel and the jaw tips hid much of it. The opening had two hairlines along its length and dark ends. The vanilla plasma cells and the Rail Rifle's illuminated channel retain a definite shape at the same scale. In v2 the side guides have 11 mm of radial width, with a raised inner lip above and a raised outer lip below. The lower arc now faces up toward the camera. The jaws grip the outside of the band. Both long edges and both ends of the crown have a 10 mm light guide. The open marks show one, two and three arcs per cheek, covering 216°, 268° and 300° respectively, including the full upper third. MK-4 has a closed, leaning black slit with 8 mm borders and a matching opening on top. Its opaque shutters use a black backing so no hidden sphere is needed.
2. **The value range gave the wrong parts priority.** V1's MK-1 tube, wire stock and rail were almost white under the engine's top light. Lead read like polished steel, especially on the shield and receiver insert. The icons put those pieces much closer to the dark body. The new matte palette uses violet-brown charcoal around 20–28, lead around 42–52 and steel around 58–66 in 8-bit sRGB before wear and occlusion. Upward faces lose another quarter of their base value. The core is black in both maps. The guides use 178/171/216 emission, a narrow 215/210/240 inner edge and a diffuse-only halo. The cell bars are the only other lights.
3. **The grip looked bolted to a shelf.** The short block projected above the trigger bow and broke the line from receiver to grip. The new 52 mm wide receiver has a straight underside at Z +58 mm through Y +100 mm, then slopes up into the stock. A tapered 26 mm wide throat blends into the raked grip. The bow connects to the underside. The protected shield, butt limit, grip origin and palm rail stay in place.
4. **The late ceramic looked too uniform.** Broad cream panels competed with the core, especially from above. The new side and top targets are 134/127/112 and about 100/95/84. Dark chips break the edges, soot collects at the plate seams and muzzle, and short scratches cross the surface. The five MK-3 plates and six stepped MK-4 plates remain distinct. The broad bands and negative spaces carry the design at 90 px. The screws, slots, grip grooves and small scratches reward a closer look.
5. **Fine geometry needed a different allocation.** MK-1's curved leads showed angular bends up close. The shutter tips and the ends of the crown needed better closure when seen obliquely. The leads now have ten sides and more bend segments. The MK-4 shutters have finer curves and capped ends. The octagonal cage and angular barrel flats are intentional. The mesh builder welds coincident vertices and probes triangles for burial before packing the atlas. Fitted parts still intersect at their seats. The visibility test removes fully buried candidates and does not guarantee a watertight solid or eliminate every partially covered triangle.

## Fit and verification

The icons place the chamber farther toward the muzzle. Both versions keep the prescribed center at Y −140 mm, Z +120 mm to clear the support hand. The added rail is especially visible under MK-1's pipe and MK-3's strake. The grip and cell positions therefore differ from the icon outlines.

| Mark | v1 total | v2 body | v2 cell | v2 total | Spare to 6,500 | UV coverage | Left box |
|---|---:|---:|---:|---:|---:|---:|---:|
| [MK-1](renders/antimatter_rifle_mk1_v2_grip.png) | 6,067 | 6,090 | 224 | 6,314 | 186 | 57.56% | 0 |
| [MK-2](renders/antimatter_rifle_mk2_v2_grip.png) | 5,411 | 5,045 | 224 | 5,269 | 1,231 | 59.85% | 0 |
| [MK-3](renders/antimatter_rifle_mk3_v2_grip.png) | 5,831 | 5,437 | 224 | 5,661 | 839 | 58.47% | 0 |
| [MK-4](renders/antimatter_rifle_mk4_v2_grip.png) | 5,321 | 4,864 | — | 4,864 | 1,636 | 56.73% | 0 |

I ran the unchanged `src/grip_views.py` on all four final FBXs and inspected all eight views per mark. The palm meets the underside in idle and aim, the cell stays behind the support hand and the firing fingers sit alongside the tapered throat. MK-1's thumb rises beside the pipe and clamp. The fixed checker uses the diffuse map alone, so its subdued rim and sphere highlight are features of the guide shader. The box count measures the left hand only. These views cannot establish finger clearance throughout the animation.

Each FBX was reimported into Blender 5.3.1. All four had the expected mesh names, one shared material per rifle, custom normals, triangles only and positive face areas. All four paired 1024² diffuse and emission maps passed the size check. The joint body and cell atlas returned zero UV triangle overlaps for every mark. Both specified emission colors occur in every emission PNG. The generator also clips candidate triangles against the reserved left-hand volume, covering faces that could cross it without a vertex inside.

The raw FBX socket transforms match v1 on all four marks. Only translation is present. In Blender coordinates, `left_handler` is (0, −0.285, 0.050) m. The muzzle is at X 0, Z +0.120 m with Y −0.644, −0.714, −0.752 and −0.758 m respectively. The saved Blender scenes have zero socket rotation. The +90° X shown on Blender FBX reimport is the axis conversion.

## What the camera shows

V1 was loaded from the original saved models. Each pair uses the same orthographic camera, softboxes and background. The battle camera sits 48° above the horizontal and about 33° behind broadside. Each pair shares one crop scaled to 90 pixels across, followed by an exact 4× nearest-neighbor enlargement. The enlargement preserves the pixels that survived reduction.

At native size the violet border and dark center stand out on MK-1 and MK-2. MK-3's longer bone spine is still a strong secondary shape. On MK-4 the leaning slit survives, while the little top opening and its surround merge into a single pale accent. The arc count and cell bars are easiest to distinguish in the larger views. The supplied soldier shots establish v1's in-engine appearance. V2 lighting, texture filtering and animation remain unverified in Unity and the running game.

## Rebuild

Run `python art/xo_weapons_division/src/antimatter_rifle_v2.py` from the repository root with Blender 5.3 installed at the path in the script. It builds each mark, bakes the atlas, exports the models, renders both generations, runs the unchanged grip tool and assembles the sheets. For a single mark use `--mark 1` through `--mark 4`. For just the comparison sheets use `--sheets` after rendering all four.

- [Source](src/antimatter_rifle_v2.py)
- [Models and metadata](models/) use `antimatter_rifle_mkN_v2.{fbx,blend,json}`.
- [Textures](textures/) use `antimatter_rifle_mkN_v2_d.png` and `antimatter_rifle_mkN_v2_e.png`.
