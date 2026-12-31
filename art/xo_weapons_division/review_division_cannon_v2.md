# Division Cannon v2 review

[Before and after](renders/division_cannon_v2_before_after.png) · [All marks](renders/division_cannon_v2_views.png) · [Idle and aim](renders/division_cannon_v2_grip.png)

## Ranked findings and changes

1. **Silhouette at 90 pixels.** The three slanted plates, triangular stock insert and ochre band make v1 a good match for the Division Rifle. In the posed view the forearm hides much of the box magazine, leaving a slim barrel as the strongest clue to the weapon class. V2 increases the barrel radius from 20 to 24 mm and the brake radius from 36 to 42 mm. The receiver shell grows from 101 to 115 mm deep. Length stays at 1,120 mm, already 142 mm longer than the vanilla accelerated LMG.
2. **Brake and bore.** The icon's two chambers are clear in profile, but v1's identical straight drums look like cans from above. Its small dark opening gets lost in the front view. V2 rakes the baffles, cuts the port ends on a slant, adds a flared collar and widens the dark entrance to 38 mm around a 26 mm throat. The 24-sided profile keeps a round lip without spending triangles on more segments.
3. **Value separation.** In the soldier render the stock, steel and action nearly merge. The vanilla LMG separates these masses even at small sizes. V2 raises the main steel palette by 15% in sRGB, deepens the polymer and retains the muted blue-green guards. MK-2 keeps its brass rings, rail edge and magazine foot. MK-3 keeps the cold blue slot, receiver and magazine lights.
4. **Receiver and magazine.** V1 has the icon's exposed round and low sight, but its broad flat cover and evenly shaded box look blocky alongside vanilla's stepped feed housing. A raised cover edge, recessed dark field and bright lower ledge now frame the action. Deeper pressed ribs, folded corners and a stepped lower band divide the magazine while preserving its width and short outline.
5. **Surface detail.** V1's grain competes with the edges of its plates. Thin markings blur together at combat scale. V2 reduces brushed noise, concentrates wear on convex edges and uses a short ochre stripe above the shell. The bevels and large value changes carry the shape at distance. Pins and grip checkering are close-view details.

## Fit and construction

The v1 engine pose shows a supported fore-end, a seated butt and a firing hand closed around the grip. The overlapping fingers in the side projection also appear in the top and front views as a wrap around the guard. The grip, trigger, stock, flat palm bed and both unrotated sockets are unchanged. The magazine remains separately removable.

| Mesh | V1 triangles | V2 triangles |
| --- | ---: | ---: |
| `division_cannon` | 6,359 | 6,511 |
| `division_cannon_mag` | 700 | 943 |
| **Total** | **7,059** | **7,454** |

The initial v2 budget check stopped export at 7,502 triangles. Removing a redundant collar loop saved 48. The [builder](src/division_cannon_v2.py) now checks the 5,000–7,500 limit immediately after culling, before baking. Ray probes removed 727 covered body triangles and five magazine triangles. The meshes are checked separately so a removed magazine can still be viewed on its own. Fitted parts intersect at their seats. Culling samples face centres, corners and edge midpoints and cannot prove that every partially obscured surface is visible.

## What the rebuild showed

- The same orthographic camera and lighting were used for both side views. In the 90 px front-quarter crops, the brighter brake and larger black opening are the clearest changes. The stepped magazine stays distinct from the grip. The shallow angle of the ports is easier to see in profile. The round front edge shows slight faceting at full enlargement.
- In all eight views from the unmodified `src/grip_views.py`, the support palm meets the flat underside in idle and aim. The tool reported **0 vertices inside the left-hand box**. A separate FBX check also excluded every triangle from that volume. The fixed cameras crop the muzzle in several tiles, so the front-quarter tiles show the complete weapon.
- The [FBX](models/division_cannon_v2.fbx) reimported with two triangulated meshes, custom normals, one shared material, no loose vertices, no duplicate vertices within 0.099 mm and no inconsistent manifold edges. The [metadata](models/division_cannon_v2.json) matches v1 for both socket transforms. In Blender metres, `muzzle` is (0, −0.780, 0.110) and `left_handler` is (0, −0.285, 0.050). The highest point is 0.194 m.
- The [Blend file](models/division_cannon_v2.blend) reopened with all four external 1024 × 1024 textures. The shared atlas has 53.16% coverage and zero overlapping triangle pairs. Only MK-3 has an emission map. The render shows three lit guard slots, three receiver bars and two magazine bars. MK-1 and MK-2 each had zero emissive samples.

## What remains

The 90 px images are reduced Blender renders. The supplied in-engine soldier image shows v1. V2 still needs an in-engine check of the lighter metal under battle lighting and clearance between the raised sight and the soldier's face during movement. The grip check covers two static poses. No Unity bundle, game files or v1 assets were changed.
