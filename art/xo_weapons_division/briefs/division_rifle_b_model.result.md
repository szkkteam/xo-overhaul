Both rifles are complete. **MK-1 remains untouched.**

| Model | Body tris | Mag tris | Total | Dimensions L × W × H | Hand-box vertices |
|---|---:|---:|---:|---|---:|
| MK-2 | 5,219 | 296 | **5,515** | 1009 × 64 × 278 mm | 0 |
| MK-3 | 5,163 | 188 | **5,351** | 1009 × 64 × 281 mm | 0 |

**Iterations**
1. Established shared chassis, upgraded silhouettes and hand clearance.
2. Refined brake recesses, rail angles, sight and illuminated details.
3. Baked AO, wear and emission, then refined the magazine foot and receiver trim following independent review.

Both FBXs passed reimport checks, with zero UV overlaps, weighted normals, one material and correct sockets. Both grip sheets show palm contact in idle and aim.

**Deliverables** under `art/xo_weapons_division/`

- [Generator](art/xo_weapons_division/src/division_rifle_b.py)
- [Models, blends and JSON](art/xo_weapons_division/models/) · [Textures](art/xo_weapons_division/textures/)
- [Model views](art/xo_weapons_division/renders/division_rifle_b_views.png) · [Icon comparison](art/xo_weapons_division/renders/division_rifle_b_vs_ref.png) · [Before/after](art/xo_weapons_division/renders/division_rifle_b_before_after.png)
- [MK-2 grip](art/xo_weapons_division/renders/division_rifle_mk2_grip.png) · [MK-3 grip](art/xo_weapons_division/renders/division_rifle_mk3_grip.png)

**Remaining validation:** Unity shading, emission brightness and live gameplay are untested.