# Rail Rifle MK-1 to MK-3 | V2 model review

[Matched before and after](renders/rail_rifle_v2_before_after.png) · [Three views](renders/rail_rifle_v2_views.png) · [Icon comparison](renders/rail_rifle_v2_vs_ref.png)

The split muzzle, straight luminous rail and steel bands already identify the family. The supplied V1 soldier poses show where it loses definition. The light stays bright, but the clamps and receiver flatten into the dark body. The vanilla gauss rifle separates its pale shell, blue panels and open barrel even in the overhead view. V2 uses light and dark surfaces to get that separation within the icon palette.

## Five changes in order of impact

| Rank | V1 finding | V2 change |
|---|---|---|
| 1 | Steel loses contrast in the engine, especially against the receiver. The icon has a clear light cheek framed by charcoal. | Darkened graphite and polymer by 25% and lifted the broad steel sides by 15%. Added a narrow bevel highlight and retained V1's top-light compensation on upward steel. |
| 2 | The tip and long white face merge. Seen obliquely, the point looks like a cutout. | Added two 1.5 mm warm-grey bevels, a dimmer tip facet and subtle emission seams on a 64 mm pitch. Warm reflected light on the adjoining lips is diffuse only. |
| 3 | The core steps down at the receiver because V1 switches from 14.6 to 11.8 mm of lit height. That change interrupts the strongest line on the rifle. | A 17 mm core runs at Z 120 mm through the slot, with one continuous rim. The pointed tip stays at the muzzle socket. |
| 4 | From above, the MK-1 beam and receiver are long strips. V1's shallow tone changes vanish sooner than the panel breaks on the vanilla rifles. | Modelled a recessed receiver track. Painted a bevelled beam channel, twin cross seams, captive fasteners and edge returns. The later marks retain the raised optic and toothed comb. |
| 5 | The lower clamps cover parts of the foregrip vents. The grip has little room for a deeper cut above the palm. | Moved all ten painted vents to Z 51.6–56.7 mm, below the 57.3 mm clamp edge. Reduced the lower bevel to 1.25 mm, keeping the 55 mm palm shelf at Z 50 mm. |

## Second look

The comparison uses fresh renders of the saved V1 and V2 scenes with the same lights, camera directions, centre and 1.10 m orthographic width for each pair. The inset shows the silhouette 90 pixels wide at about 50 degrees elevation. The rail and bright bands survive reduction. MK-1 reads by its open crown and iron sights. MK-2 adds the raised optic and comb, and MK-3 adds a fourth band and the second illuminated strip. Counting the tiny window bars is less reliable at that scale. The bolts, rail joints and vent lips are close-up details.

The side sheet registers the supplied 3x icons on their luminous tips at 1.9 mm per original pixel. The model keeps the slightly longer grip and narrower magazine required by the hand guides. The cheek is brighter in Blender than in the icons to compensate for the supplied engine poses. The straight cut noses and one-segment bevels suit the angular vanilla weapons. The 16-sided damper and square fin crests still show flats in close-up. The comb resolves as a textured band at play size.

## Export and fit

Each mark uses two triangulated meshes with custom normals, a separate magazine and one shared material. The diffuse and emission maps are 1024 x 1024. The diffuse includes ray-baked occlusion, wear and painted details. Atlas space favours the rail, vent faces and visible upper panels. The MK-1 cheek sample rose from RGB 148/152/156 to 170/174/179 and the frame fell from 67/70/74 to 51/53/56.

| Grip sheet | V1 tris | Body + mag | V2 tris | Spare to 6,500 | Buried tris culled | L x W x H, mm | UV fill | Hand-box vertices |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| [MK-1](renders/rail_rifle_mk1_v2_grip.png) | 5,046 | 4,878 + 192 | **5,070** | 1,430 | 606 | 953 x 67.5 x 307.95 | 59.56% | 0 |
| [MK-2](renders/rail_rifle_mk2_v2_grip.png) | 5,654 | 5,496 + 192 | **5,688** | 812 | 604 | 1004 x 67.5 x 330.75 | 57.74% | 0 |
| [MK-3](renders/rail_rifle_mk3_v2_grip.png) | 5,788 | 5,632 + 192 | **5,824** | 676 | 608 | 1046 x 67.2 x 330.75 | 58.38% | 0 |

The body and removable magazine were culled separately. Parts overlap at their seats. Geometric checks cover coincident vertices, zero-area faces, UV triangle overlaps and visible gaps across both beam sides. A 1 mm ray sweep checked the rail at three heights and the support surface along Y −380 to −180 mm. Both flanks were probed at nine points per vent. These are sampled visibility checks. They cannot rule out every buried fragment.

The saved Blender files and reimported FBXs preserve the V1 dimensions and socket positions. In Blender metres, `left_handler` is (0, −0.285, 0.050) and `muzzle` is (0, −0.665 / −0.716 / −0.758, 0.120) by mark. Both have identity rotation relative to the model. The fixed `src/grip_views.py` sheets use diffuse only. The support palm meets the underside in idle and aim, with the right hand on the original grip. Fingers overlap the side in projection. The hand-box result covers the reserved volume only.

V2 was checked in Blender. The supplied Unity poses show V1. V2 brightness, weapon motion and fit in the game still need an engine check.

## Rebuild

From the repository root, run `python art/xo_weapons_division/src/rail_rifle_v2.py`. The generator reads the original Blender scenes for comparison and writes V2 outputs. The `--sheets` option recomposes the three boards from saved render tiles. Each mark has `models/rail_rifle_mkN_v2.{blend,fbx,json}` and `textures/rail_rifle_mkN_v2_{d,e}.png`.
