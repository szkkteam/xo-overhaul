**All three Rail Machineguns are built and verified in Blender.**

| Mark | Body tris | Mag tris | Total | Dimensions L×W×H (mm) | Hand-box vertices |
|---|---:|---:|---:|---|---:|
| MK-1 | 4,823 | 244 | 5,067 | 1036×92×355 | 0 |
| MK-2 | 5,177 | 244 | 5,421 | 1080×92×355 | 0 |
| MK-3 | 5,786 | 244 | 6,030 | 1108×92×355 | 0 |

All pass the triangle budget, UV overlap checks, socket verification and fixed grip test. Palm contact is visible in both poses.

**Three iterations**
1. Established silhouette, beam proportions and hand clearance.
2. Exposed foregrip slots, added crown details, baked AO and emission.
3. Strengthened the stock joint and refined steel shading, bipod collars and glowing tips following independent review.

**Files** under `art/xo_weapons_division/`

- [Generator](art/xo_weapons_division/src/rail_heavy.py)
- [Models](art/xo_weapons_division/models/) · [Textures](art/xo_weapons_division/textures/)
- [All views](art/xo_weapons_division/renders/rail_heavy_views.png) · [Icon comparison](art/xo_weapons_division/renders/rail_heavy_vs_ref.png) · [Before/after](art/xo_weapons_division/renders/rail_heavy_review.png)
- Grip sheets [MK-1](art/xo_weapons_division/renders/rail_heavy_mk1_grip.png) · [MK-2](art/xo_weapons_division/renders/rail_heavy_mk2_grip.png) · [MK-3](art/xo_weapons_division/renders/rail_heavy_mk3_grip.png)

**Remaining verification:** Unity emission and crouched firing alignment remain untested.