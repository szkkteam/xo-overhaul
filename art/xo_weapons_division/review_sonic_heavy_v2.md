# Sonic Machinegun · MK-1 to MK-3

[Matched v1 and v2 renders](renders/sonic_heavy_v2_before_after.png) · [Profiles against the icons](renders/sonic_heavy_v2_vs_ref.png) · [Three views per mark](renders/sonic_heavy_v2_views.png)

## Review by visual impact

1. **Stock silhouette.** In the v1 aim pose, the comb slopes away from the receiver so quickly that the gun looks hinged behind the grip. The icon and vanilla accelerated LMG both carry the upper line back toward the shoulder. The new comb leaves the receiver level, with a short heel bevel, a wedge underneath and a recessed black insert. The 14 ribs end at Y +275 mm. The 40 mm wide pad spans Z −20 to +150 mm.
2. **Carry handle.** The short v1 posts leave only 22 mm of open height over the housing. The rail reads as a ridge at game size. V2 opens that space to 37 mm, lengthens the bar from 184 to 202 mm and moves the accessory lugs forward. The top is Z +262 mm and the rear edge is Y −32 mm. This leaves less overhang than the icon to clear the face.
3. **Value hierarchy.** The near-white tab behind the vents rivals the amber readout, and v1's light metal makes the head blend into the resonator. The tab now has a stamped dark inset and a roughly 40% darker base. Olive and gunmetal base values drop about 12% and 18% respectively. The steel lip retains a lit edge, while the top faces get extra attenuation. The mark bars remain off-white.
4. **Emitter and readout.** The v1 lip's painted grooves soften from above. Two recessed flutes in a sloped steel panel now catch light like the finished Sonic Rifle. The dull olive surround, darker cell walls and genuine black bezel keep the lens separate from the metal. The diffuse underneath is brown. Only the two sides of the amber window emit light.
5. **Weight under the resonator.** MK-3 loses the folded legs and looked thin between the double head and the magazine. Its vented nose now steps down by 10 mm ahead of the palm. MK-1 and MK-2 retain the twin folded legs. The receiver, head and straight magazine still read as heavier than the rifle.

## Geometry and paint

| Mark | v1 total | v2 body + magazine | v2 total | Spare to 6,500 | L × W × H (mm) | UV coverage |
|---|---:|---:|---:|---:|---:|---:|
| MK-1 | 5,298 | 5,393 + 162 | **5,555** | 945 | 987 × 104 × 372 | 57.64% |
| MK-2 | 5,346 | 5,443 + 162 | **5,605** | 895 | 1031 × 112 × 372 | 59.74% |
| MK-3 | 5,339 | 5,594 + 162 | **5,756** | 744 | 1063 × 120 × 372 | 58.28% |

The vanilla LMGs use broad planes, clean edge breaks and distinct material blocks. The Sonic head is deliberately boxier. Single-segment bevels and weighted normals keep those planes flat. The 16-sided legs stay round in the three-quarter view. The smallest fasteners and rib corners show some faceting close up. Painting the honeycomb leaves room for actual recesses in the vents, lens and cap.

The magazine is narrower in profile than the icon so the support hand can close. Its separate mesh spans Y −182 to −78 mm, measures 94 mm across the foot and ends at Z −110 mm. The lower action and original trigger position also put the grip lower than the icon. The reference sheet uses 2 mm per source pixel and aligns the longitudinal grip origin without stretching individual parts.

The grip, receiver, trim and hinges use overlapping parts. The script removes fully obscured triangles by ray sampling, with body and magazine treated separately. The first preview exposed a sliver of background at the stock joint. Two visible triangles had fallen between samples. The script now preserves first hits along both cheeks and checks the joint after culling. It also measures the finished pad after beveling. Intentional assembly intersections remain.


## Inspection

**Battle camera.** At 45? and about 90 px long, the horizontal comb, dark head, vent rhythm, box magazine and small amber line survive. The raised handle is clearest in profile and overlaps the housing from above. MK-3's second emitter is the strongest tier cue. MK-1 and MK-2 remain close at this distance. Head size helps more than counting bars or cells. The hexagons are crisp at inspection size and merge into a dark grille at tactical zoom. Small top fasteners are softer than the larger machined slots.

**Hands.** I inspected both rows of the fixed grip tool for [MK-1](renders/sonic_heavy_mk1_v2_grip.png), [MK-2](renders/sonic_heavy_mk2_v2_grip.png) and [MK-3](renders/sonic_heavy_mk3_v2_grip.png). The left palm meets the underside in idle and aim, with the magazine behind the hand and the folded feet or stepped nose in front. The right hand stays on the grip. The taller handle clears the face in the aim view. The cheek sits close to the back of the receiver. The fixed camera crops the tip of MK-3 in some grip views. Its full silhouette is visible on the comparison sheets.

| Blender check | MK-1 | MK-2 | MK-3 |
|---|---:|---:|---:|
| Fixed tool, vertices in left-hand box | 0 | 0 | 0 |
| Triangle bounds entering that box | 0 | 0 | 0 |
| Rail samples at Z +50 mm | 633/633 | 633/633 | 633/633 |
| Muzzle Y, mm | ?712 | ?756 | ?788 |
| UV triangle overlap pairs | 0 | 0 | 0 |

All three FBXs reimported with matching triangle counts and socket positions. Both socket transforms have identity local rotation in the FBX. Muzzle X is 0 and Z is +135 mm. The support socket stays at (0, ?285, +50) mm. Saved Blender meshes have unique vertices within each object, triangular faces, custom normals and a shared material. Each 1024? diffuse atlas includes ambient occlusion and light wear. Each matching emission atlas has two connected lit regions with a peak of RGB (255, 150, 45). The grip tool uses diffuse only.

**Scope.** These are Blender checks against the supplied v1 engine pose, vanilla LMG views, rifle v2 and icons. Unity playback, crouched shoulder fit and in-game lighting remain unverified. V1 is preserved.

## Rebuild

Run [sonic_heavy_v2.py](src/sonic_heavy_v2.py) from the repository root with Blender 5.3. The default run builds all three marks, renders the original meshes through the same cameras, writes the comparison sheets and calls the unchanged grip tool.

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python art/xo_weapons_division/src/sonic_heavy_v2.py
```

Files use the stem `sonic_heavy_mkN_v2` in [models](models/) and [textures](textures/). Mesh names retain their original unversioned body and `_mag` names.
