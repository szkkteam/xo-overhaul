**Harridan v1 is complete.** [View render sheet](art/xo_enemies/harridan/renders/harridan_v1_views.png) · [Turntable](art/xo_enemies/harridan/renders/harridan_v1_turntable.png) · [Before/after](art/xo_enemies/harridan/renders/harridan_v1_review.png)

| Module | Triangles |
|---|---:|
| Body | 4,672 |
| Helmet | 3,216 |
| ChestShell | 2,328 |
| ArmsArmor | 2,680 |
| LegsArmor | 1,988 |
| BackArmor | 2,444 |
| **Total** | **17,328** |

Dimensions are 1.148 × 0.632 × 2.018 m, with helmet height 1.703 m.

**All 58 joint targets enclosed**, maximum volume-distance error 0 mm. Blender and FBX reimport checks passed.

Iterations improved armour layering, boot shapes, lens visibility, cyan seams, palm fit and elbow topology.

The procedural cloth and armour wear remain less detailed than vanilla X2. Rigging, animation deformation and Unity acceptance remain untested.

**Files** under `art/xo_enemies/harridan/`

- `src/harridan_v1.py`
- `harridan_v1.{blend,fbx,json}`
- `textures/harridan_v1_{color,ao}.png`
- `renders/harridan_v1_{views,turntable,review}.png`
- `renders/v1/harridan_{matte,textured}_*.png`
- `renders/v1/harridan_fit_{front,side}.png`

Intermediate proofs remain under `tmp/` because automatic approval rejected their cleanup.