# Alien Dark Rifle and LMG · v2 review

[Before and after](renders/alien_dark_v2_before_after.png) · [Four angles and 90 px](renders/alien_dark_v2_views.png) · [Icon comparison](renders/alien_dark_v2_vs_ref.png) · [Generator](src/alien_dark_v2.py)

## What mattered most

1. **The claws competed with the eye.** In the [v1 game poses](renders/alien_dark_v1_posed.png), overhead light pushed the cream claws toward white and the casing toward grey. The black dot survived at battle distance, but the four bright tips competed with its rim. The icons give the pale line around the void priority. V2 keeps the sphere, three openings, talons and housing geometry in place. Darker bone and a brighter inner line separate the ring from the claws. At 90 px the dark centre remains legible through the top opening. Individual talons merge into the rim at some angles.
2. **The LMG broke into separate pieces.** Thin slits admitted background light through the receiver. The striped foregrip looked like teeth, especially next to the solid wedge on the [vanilla Fusion LMG](refs/alien_fusion_posed.png). V2 overlaps the shell junctions and uses one tapered, slanted grip with three broad raised rings. The five studs on each side still distinguish the heavy weapon from the rifle.
3. **The trigger loop was too heavy.** The wide, angular bone plate filled the underside and pinched the negative space around the hand. A continuous curved section now runs into the heel. Its narrow span is about 9 mm wide and 9 mm deep, with a recessed dark rail underneath. The rail deepens at the lowest point to retain the original overall height. The dark heel remains fuller than the icon.
4. **The rifle ended at the orb.** The icon has a long housing ahead of the eye. On the posed model that space is shorter because moving the eye back would crowd the support hand. The new nose tapers into a stepped lip and a 34 mm blind bore. The muzzle is clearest from the front three-quarter angle. The side profile stays short to preserve the socket.
5. **The shell needed sharper detail at close range.** V1 had broad blank panels and uniform black recesses. V2 follows the silhouette with inset seams, highlights the lower edges of the ovals and adds a three-mark motif to the bone insert. Wear is concentrated on bevels. These small details disappear at battle scale, where the outline, ring and foregrip carry the distinction.

## Build and fit

| Model | V1 triangles | V2 triangles | Limit | Length × width × height, mm | UV coverage |
| --- | ---: | ---: | ---: | --- | ---: |
| [Rifle](models/alien_dark_rifle_v2.json) | 4,622 | 4,921 | 5,000 | 802 × 97.2 × 255 | 34.42% |
| [LMG](models/alien_dark_lmg_v2.json) | 5,289 | 5,421 | 6,000 | 912 × 137.7 × 290 | 37.24% |

Maximum width includes the eye. The Fusion reference meshes measure about 782 and 908 mm long. V2 preserves the grip origin and v1 sockets in metres, with Blender −Y forward and +Z up.

| Weapon | Muzzle | Left handler | Flat support height |
| --- | --- | --- | --- |
| Rifle | (0, −0.520, 0.099) | (0, −0.235, 0.042) | 46 mm |
| LMG | (0, −0.632, 0.104) | (0, −0.225, 0.030) | 34 mm |

The Sebillian wraps large fingers across the side, the Wraith reaches underneath, the Psyon cups the receiver and the Andron carries it low. Those differences also appear with the Fusion weapons. The same hand clearances take priority over moving either eye to the icon's position. [Blender fit sheet](tmp/alien_dark/alien_dark_v2_hands.png) shows both sides and the 48° battle angle for all four aim guides. The guides are excluded from the exports.

## Surface and verification

- Shell paint uses violet-brown charcoal around 14–19 sRGB and loses a quarter on upward faces. The housing starts at 30/26/32. Bone starts at 100/94/82 on the sides and 74/69/60 on top. Ambient occlusion darkens seams. Narrow worn edges reach 90 on the shell.
- Both 1024² texture pairs use 2/2/3 inside the aperture and on the ball. Full-strength bands and side lines in the saved PNGs read 156/147/190, with 204/197/230 at the inner edge. Both use 9/8/13 underneath. Boundary texels are antialiased.
- The generator checks the entire hand-seat envelope, samples its underside every millimetre and checks the lower return. During drafting the guard crossed the support boundary and an inverted section lost its underside during culling. The corrected sweep now has explicit keel-height and continuity checks. The LMG side render also exposed a pinhole at the rear inlay. A silhouette check located small openings at the rifle heel, LMG guard and LMG heel. The generator now checks opacity at those joints and along the main shell joins.
- The mesh uses fitted, overlapping shells. Ray probes remove buried triangles. Partial intersections remain at seated joints. This is a game mesh and has no watertight-solid guarantee.
- Both saved Blend files and reimported FBXs contain one triangulated mesh, one material, one UV set, custom normals and two unrotated sockets at the v1 coordinates. Both maps resolved on reimport. UV overlap pairs were zero. Across the four static guides, the ball, rim, claws and the separate LMG foregrip had zero detected triangle intersections. All sampled receiver regions were fully opaque in the final side renders.
- The supplied game captures establish v1 fit. V2 checks are offline in Blender 5.3.1. The remaining in-engine check is to compare rim brightness, the muzzle silhouette and grip clearance through aim and recoil under the game's overhead light.

Run `python art/xo_weapons_division/src/alien_dark_v2.py` from the repository root. Reassemble with `--sheets` using the cached v1 and v2 tiles in `tmp/alien_dark/`. All v1 sources and exports remain separate.
