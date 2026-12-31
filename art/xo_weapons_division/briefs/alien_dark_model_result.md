**Both Alien Dark weapons are complete and within budget.**

| Model | Triangles | Length × width × height |
|---|---:|---|
| Rifle | 4,622 / 5,000 | 802 × 97.2 × 255 mm |
| LMG | 5,289 / 6,000 | 912 × 137.7 × 290 mm |

Five iterations refined the silhouette, corrected claw normals and studs, added dorsal talons, repaired the luminous ring seams, and flattened the hand-contact surfaces.

**Verified** both FBXs round-trip successfully, with one mesh, one material, weighted normals, correct sockets, zero UV overlaps and 1024² diffuse/emission maps. All four alien poses clear the spheres, claws and rims.

**Remaining caveat:** the cropped Psyon torso and Andron wrist show some body overlap. Unity and in-game acceptance remain untested.

[Model views](art/xo_weapons_division/renders/alien_dark_views.png) · [Icon comparison](art/xo_weapons_division/renders/alien_dark_vs_ref.png) · [Hand checks](art/xo_weapons_division/renders/alien_dark_hands.png) · [Before/after](art/xo_weapons_division/tmp/alien_dark/alien_dark_before_after.png)

[Generator](art/xo_weapons_division/src/alien_dark.py) · [Rifle FBX](art/xo_weapons_division/models/alien_dark_rifle.fbx) · [LMG FBX](art/xo_weapons_division/models/alien_dark_lmg.fbx)

Matching `.blend`, `.json` and textures are in `models/` and `textures/`.