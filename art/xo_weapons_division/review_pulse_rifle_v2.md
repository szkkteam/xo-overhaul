# Pulse Rifle MK-1 to MK-3 · V2 model review

[Matched V1 and V2 renders](renders/pulse_rifle_v2_before_after.png) · [V2 views](renders/pulse_rifle_v2_views.png) · [Current designs and profiles](renders/pulse_rifle_v2_vs_ref.png)

The vaned emitter, loop stock and upright cells already identify the Pulse family. V1 loses that identity most in the supplied engine poses, where the illuminated glass goes almost white. V2 keeps the lengths, sight progression and hold. The strongest change at play size is the separation between dark steel, violet glass and the lighter shoulder of the receiver.

## Ranked findings and changes

| Priority | V1 finding | V2 change |
|---|---|---|
| 1 | The cells, core and lens have bright colour in both maps. Adding them washes out the violet, especially in the aimed poses. The vanilla plasma rifle keeps its cyan lights distinct from the surrounding material. | Painted RGB 60/20/110 beneath every light before ambient occlusion. Emission centres on 150/66/240 with a narrow pale filament, darker edges and interrupted cell bands. The median emission of bright texels in the three saved maps is 149/66/237, 150/66/237 and 150/66/239 respectively, measured where blue exceeds 218. |
| 2 | The grey-purple slab has less separation between frame and covers than the vanilla gauss and plasma rifles. From above, the white and black spine dominates the whole gun. | Added a near-black plum belly, dark parting lines, an illuminated-looking bevel painted into the upper shoulder, a dark shield and black slanted slots. The spine top drops from RGB 150/150/159 to 101/99/110 with narrower inset slots. |
| 3 | Broad silver vanes and a thick shaft make a bright comb. The exposed rod fills the MK-3 crown. Facets are easiest to see on the larger muzzle rings in a front view. | Reduced the shaft diameter from 26 to 20 mm. Kept 7/10/11 separate vanes with dark faces and narrow bright rims. The main turned profiles now have 24/20/18 sides, formerly 24/16/16. Removed the rod and kept the two supports, open ring and recessed lens. |
| 4 | The long swept grip and square pad distort the silhouette. The box over the trigger reads as a spacer. | Raised the grip toe by 11.1 mm, reduced rake below the hand, shaped the trigger housing and added a ribbed insert. A tapered oval rubber pad with horizontal tread retains the rear stop. The open trigger guard, grip origin and support surface stay in place. |
| 5 | The plain metal cheek, smooth cells and serials differ from the current designs. Fine grain competes with the small details. | Removed the lettering. Added a dark slotted cheek inset, recessed fasteners, collar and bell rivets, cell bands, a grooved tray, stock trim and the MK-3 stock recess. Reduced brush noise and baked the slots into the shield, freeing geometry for the curved parts. |

## Second look

The comparison uses the saved V1 models and V2 with the same lights, 1.135 m orthographic width, camera positions and image scale for each pair. The small views are about 45° above the weapon, 90 pixels long at native sheet size. At that size the banded emitter, sights, cell count and closed MK-3 stock remain useful cues. The light edge follows the receiver even when the spine is foreshortened. Individual screws, grip texture and tray grooves need the larger views. At a shallow front angle the vanes hide much of the core. The 16-sided crown still has small flats in close-up.

The profile sheet uses the current 3× artwork at 1.9 mm per original icon pixel. The magazine is deliberately more compact than the drawings, most visibly on MK-3, so all three trays fit between the guard and support hand. The grip ribs occupy a narrower strip than in the art. The engineer's request for the empty MK-3 crown takes precedence over the luminous bar in the latest drawing.

## Export and fit checks

| Mark | V1 tris | Body | Magazine | V2 tris | Length × width × height, mm | UV coverage | Left-hand box |
|---|---:|---:|---:|---:|---|---:|---:|
| [MK-1](renders/pulse_rifle_mk1_v2_grip.png) | 5,648 | 5,065 | 450 | 5,515 | 893 × 84 × 281.8 | 57.32% | 0 |
| [MK-2](renders/pulse_rifle_mk2_v2_grip.png) | 6,096 | 5,684 | 784 | 6,468 | 954 × 84 × 302.5 | 54.65% | 0 |
| [MK-3](renders/pulse_rifle_mk3_v2_grip.png) | 6,835 | 5,717 | 1,118 | 6,835 | 1,025 × 84 × 302.5 | 58.50% | 0 |

All fit the brief's 5,000–7,000 triangle range. MK-3 remains 335 triangles over the usual 6,500 vanilla reference. The same total as V1 reflects the trade between removed slot meshes and rod, smoother vanes and the new pad.

- Each FBX and Blender file reopened with two triangle meshes, custom normals, one shared material and both 1024² maps. Mesh names retain the original body and `_mag` convention. No zero-area triangles, duplicate vertex positions within a mesh at micrometre precision or intersecting UV triangle pairs were found.
- The shield now carries painted slots instead of overlapping thin plates. The vane roots and core share one continuous surface. A visibility pass removed 307, 386 and 477 buried triangles respectively before UV packing. Small intentional intersections seat the panels, sight feet and pad. Sampling cannot rule out every partially buried face. No holes or coincident flicker patterns were apparent in the stills.
- Both unrotated sockets match V1 on reimport. In Blender metres, `left_handler` is (0, −0.285, 0.050) and `muzzle` is (0, −0.612 / −0.673 / −0.744, 0.105). Each underside passed 111 contact probes at Z = 0.050 m.
- The unchanged `src/grip_views.py` reported zero reserved-box vertices for each FBX. Across all six idle and aim rows the left palm meets the flat underside, the fingers wrap around the fore-end and the right hand encloses the grip. The triple pack comes closest to the support hand in idle. Those sheets display diffuse only.

The supplied engine poses establish the V1 hold. V2 verification covers Blender renders, fixed hand guides and file reimport. The game shader, bloom and animated grip still need an engine check.

## Rebuild

Run [the generator](src/pulse_rifle_v2.py) from the repository root with Blender 5.3 and Python with Pillow on PATH. The default run builds all three marks, runs the grip tool, renders V1 for comparison and assembles the sheets. It reads V1 without saving over it.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/pulse_rifle_v2.py
```

Files for each mark use `models/pulse_rifle_mkN_v2.{fbx,blend,json}` and `textures/pulse_rifle_mkN_v2_{d,e}.png`.
