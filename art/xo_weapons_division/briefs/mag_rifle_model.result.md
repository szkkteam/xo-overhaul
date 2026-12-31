Built and verified all three MAG rifles in Blender 5.3.

[Rendered views](art/xo_weapons_division/renders/mag_rifle_views.png) · [Reference comparison](art/xo_weapons_division/renders/mag_rifle_vs_ref.png) · [Before and after](art/xo_weapons_division/renders/mag_rifle_before_after.png)

| Mark | Body tris | Magazine tris | Dimensions L×W×H (mm) | Hand-box vertices |
|---|---:|---:|---|---:|
| MK-1 | 4,895 | 118 | 908 × 76.4 × 264.1 | 0 |
| MK-2 | 4,543 | 162 | 969 × 76.4 × 271.7 | 0 |
| MK-3 | 5,042 | 206 | 1033 × 76.4 × 271.7 | 0 |

**Four iterations** established geometry, corrected stock normals and sight geometry, added baked windings and wear, then refined grip heels, optics and emission.

All exports passed UV overlap, triangulation, material, socket and hand-clearance checks. I visually inspected both grip poses for every mark.

**Files** under `art/xo_weapons_division/`

- [Generator](art/xo_weapons_division/src/mag_rifle.py)
- [FBX, Blender and JSON](art/xo_weapons_division/models/)
- [1024² textures](art/xo_weapons_division/textures/)
- [Grip sheets and comparisons](art/xo_weapons_division/renders/)

The workspace references changed during production. MK-2 and MK-3 retain the originally attached smooth receiver designs. Unity and in-game acceptance remain untested.