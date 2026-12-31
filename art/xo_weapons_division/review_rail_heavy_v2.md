# Rail Machinegun MK-1, MK-2 and MK-3

[Before and after](renders/rail_heavy_v2_before_after.png) · [Three views](renders/rail_heavy_v2_views.png) · [Icon comparison](renders/rail_heavy_v2_vs_ref.png)

## V1 critique and V2 changes, ranked by impact

1. **Stock silhouette.** In the posed V1 side view, the stock runs down into the gunner’s forearm. The vanilla accelerated LMG and all three icons keep a strong horizontal line behind the receiver. V2 puts the round recoil damper on a level shoulder, cuts the underside into a wedge and gives the pad 13 ribs. The MK-3 lamp now sits inside the stock panel. The fixed butt position makes the wedge steeper than in the icons.
2. **Carry handle.** V1’s short posts and shallow gap make the bridge look like a sight rail. The rifle already has that silhouette. V2 raises and lengthens the bridge, adds post collars and leaves 31 mm of daylight above the 210 mm deck. Its top is at Z +262 mm. The rear bevel ends ahead of Y −30 mm to clear the face.
3. **Rear lower clamp.** V1 cuts the last jaw off at the top of an uninterrupted vent grille. It is especially conspicuous on MK-2. V2 preserves each pair’s alignment and tapers the last jaw into a narrow foot between two banks of vents. The steel stops above the palm surface. All marks retain an open gap on each side of the emitter.
4. **Light and material separation.** The V1 rail reads as a brilliant flat stripe in the posed render. In close-up the graphite wear competes with the steel and the tip looks dull. V2 uses the finished rifle’s warm rim, dimmer tip facets, 64 mm joints, reflected warmth on the inner lips and restrained graphite edge wear. The clamps and cheek have satin bevel highlights. Upward steel retains its 25% reduction. The housing and magazine use one, two or three bars as in the icons.
5. **Overhead detail and texture sharpness.** From above, V1’s dark handle blends into the deck and some cross seams disappear. V2 separates the deck shoulders from the centre channel, increases the edge contrast and moves the grip serrations with the handle. The 16-sided damper and legs look round at play scale. One-step chamfers give the plates hard edges like vanilla. Individual fasteners, narrow vents and the folded feet are close-up details. The large magazine, clamp rhythm and fin bank do most of the work at battle distance.

## Shape and fit

The supplied soldier render shows V1 in the engine. V2 uses the fixed Blender guides. The magazine is deliberately shorter front-to-back than the icon, with the extra volume across the gun. It spans Y −182 to −79 mm and is 92 mm wide at the foot. The support hand has a flat 56 mm-wide underside at Z +50 mm. The pistol grip, trigger, magazine and folded bipod retain the original layout.

The comparison uses identical orthographic cameras, centres, scales and lights for each V1/V2 pair. The second view is 45° above horizontal. Each small inset is 90 pixels wide at native resolution. The reference sheet aligns the hot tips and uses 1.5 pixels per millimetre in both rows. The grip tool displays diffuse only.

At 90 px the white core stays continuous through the receiver and the straight stock is easier to distinguish against the background. Two, three and four clamp pairs remain countable. The thin MK-3 line, individual fins and receiver bars lose definition first. The magazine bars are a better secondary cue. The cheek plates in the studio render are lighter than in the icons, consistent with the V2 rifle.

## Final export checks

| Mark and grip views | V1 tris | Body | Magazine | V2 tris | Spare to 6,500 | Length | Hand-box vertices |
|---|---:|---:|---:|---:|---:|---:|---:|
| [MK-1](renders/rail_heavy_mk1_v2_grip.png) | 5,067 | 5,177 | 244 | 5,421 | 1,079 | 1,036 mm | 0 |
| [MK-2](renders/rail_heavy_mk2_v2_grip.png) | 5,421 | 5,530 | 244 | 5,774 | 726 | 1,080 mm | 0 |
| [MK-3](renders/rail_heavy_mk3_v2_grip.png) | 6,030 | 6,152 | 244 | 6,396 | 104 | 1,108 mm | 0 |

- Each reimported FBX has two triangulated meshes, custom normals, one shared material and two empties. No duplicate vertex positions, degenerate triangles or coplanar overlap pairs were found within either mesh. Parts interlock at their joins. The visibility pass removed 1,051 / 1,330 / 1,280 covered triangles including the magazines. Ray sampling can miss small buried regions.
- Each 1024² atlas has zero UV overlap pairs across both meshes. The diffuse contains baked contact shading. All three emission maps run from black to RGB (255, 249, 238).
- The raw FBX socket transforms match V1. In Blender coordinates the muzzle is at X 0, Z +135 mm with Y −762 / −806 / −834 mm. The support socket stays at (0, −285, +50) mm. Blender converts Y-up FBX empties on import, so the apparent 90° X turn is absent in the stored local rotations.
- The pad spans Z −20 to +150 mm, reaches Y +274 mm and measures 40 mm across. A sloped top initially lost 0.5 mm to the bevel. The generator now uses a flat crown and checks the finished pad vertices. The handle ends at Y −33.3 mm.
- I inspected both rows of all three fixed grip sheets. The palm meets the underside in idle and aim, the fingers wrap around the lower beam, and the trigger hand stays on the grip. Five underside samples from Y −181 to −390 mm measured Z +50 mm. The fixed side cameras crop the longer muzzles. The full silhouettes are in the three-view sheet.
- The guide meshes show local stock overlap with the arm in idle and pad contact with the shoulder in aim. Neither guide head intersects the weapon. The hand-box result only covers the specified reserved volume. Crouched fire, moving poses and in-engine emission remain unverified. No Unity or mod files changed.

## Rebuild

Run `python art/xo_weapons_division/src/rail_heavy_v2.py` from the repository root with Blender 5.3 installed. The generator reads the original blends for the comparison, preserves V1 and writes versioned outputs. `--mark 2` rebuilds a single mark. `--sheets` recomposes the three sheets from the cached views.
