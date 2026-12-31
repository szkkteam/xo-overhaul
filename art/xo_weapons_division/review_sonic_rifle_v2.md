# Sonic Rifle | MK-1, MK-2 and MK-3

**V2 passes the offline geometry and grip checks.** The most visible improvement is the muzzle from above. Its top now reads as a machined steel cover, and the amber window is the only luminous feature. V1 remains intact.

[Matched v1 and v2 renders](renders/sonic_rifle_v2_before_after.png) · [Three views per mark](renders/sonic_rifle_v2_views.png) · [Icon comparison](renders/sonic_rifle_v2_vs_ref.png)

## Five changes in order of impact

| Rank | V1 finding | V2 change and result |
|---|---|---|
| 1 | In the supplied soldier view the lip becomes a white rectangle. The charging tab behind the vents catches the same highlight. Vanilla rifles break up their top planes with dark channels and bevels. | Darkened upward steel by a further 35% on horizontal faces. Cut a recessed panel and two slanted grooves into the upper lip, with four painted captive bolts. The small tabs use a shallow recess with painted grooves and fasteners. The cap still catches light along its edge. |
| 2 | The orange-brown line loses contrast against the light service plate under engine lighting. | Recessed both windows into the plate with a black surround, dark brown diffuse base, amber rim and RGB 255, 150, 45 emission core. The visible length increases with each mark. The two sides of this strip are the only emissive areas. |
| 3 | Broad, evenly grey head and resonator sides flatten the slope of the louvers. The icon has a light shoulder and a dark skirt. | Graded the steel vertically, added restrained soot near the lips and retained worn bevels. Darkened the five, six and eight groove floors and picked out their lower edges. Preserved all four receiver vents. |
| 4 | The bright yellow-green frame competes with the cells and reads like painted trim at tactical distance. | Narrowed the main frame, dulled the olive and widened the dark inner return. The recessed grille now reads as a single dark field at distance. The cell rims remain sharp in close views. |
| 5 | The lower receiver and magazine are bright next to the stock and grip. The foot and seam carry less weight than in the icons. | Darkened the lower olive by about 10% and the magazine base coat by 16%. Retained the upper olive, stamped channels and off-white witness bars. |

## Shape and fit

The blunt emitter, stepped stock and rail line follow the supplied profiles. MK-1 has iron sights, MK-2 gains an optic and larger head, and MK-3 adds a second low emitter. Against the [vanilla rifles](../_reference/renders/vanilla_advanced_rifle_views.png), the front is intentionally heavier. The single chamfers give clean highlights without distracting faceting. The head and grooves carry more of the design than the fine fasteners.

The continuous foregrip is longer and the trigger assembly lower than in the icons. Both follow the measured soldier fit. The flat support surface stays at 50 mm above the origin, the butt stops at Y +280 mm and the MK-3 lower emitter ends at Y -412 mm. The Division grip, trigger and separate magazine retain their v1 positions.

At 45° and approximately 90 pixels long, the iron sights versus optic and the second emitter are the best distinctions. The larger dark slots survive reduction. Individual cells, tiny bolts and some bars merge at this size, and the amber line is a small accent. Inspect the 90 px insets at 100% zoom. Both versions use the same orthographic cameras, scale and lights. The profile sheet uses 1.9 mm per original icon pixel.

The fixed hand guides show support under the foregrip in idle and aim, with the right hand around the grip. Small patches of fingertip show through the side near the rear of the foregrip in the idle right view. This is above the reserved volume. The magazine and MK-3 lower emitter clear the palm. The guide shader displays diffuse alone, so the amber window appears dark on these sheets.

## Export checks

| Mark | V1 tris | V2 body | V2 magazine | V2 total | Spare to 6,500 | Length × width × height, mm | UV coverage | Hand-box vertices |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| [MK-1](renders/sonic_rifle_mk1_v2_grip.png) | 5,268 | 5,250 | 162 | 5,412 | 1,088 | 875 × 80 × 311.8 | 59.68% | 0 |
| [MK-2](renders/sonic_rifle_mk2_v2_grip.png) | 5,415 | 5,397 | 162 | 5,559 | 941 | 907 × 85 × 323.2 | 58.81% | 0 |
| [MK-3](renders/sonic_rifle_mk3_v2_grip.png) | 5,903 | 5,885 | 162 | 6,047 | 453 | 937 × 90 × 323.2 | 60.53% | 0 |

- Each FBX reimported with two triangulated meshes, one shared material, two unchanged socket transforms and no duplicate triangles or coincident vertices within either mesh. No triangle bounding box intersected the reserved hand volume. The unmodified `src/grip_views.py` ran on all three FBXs.
- The body cull removed 490, 615 and 627 buried triangles respectively, plus six from each magazine. The check samples visibility at faces, corners and edges. Interlocking parts retain partial overlaps at joints. I saw no open seams or doubled surfaces in the reviewed angles.
- Each mark has a unique 1024 × 1024 diffuse atlas with baked ambient occlusion and an emission atlas of the same size. The joint body and magazine UV test found zero overlapping triangle pairs. The new window has its own triangulation and the generator checks both outward-facing lenses after culling.
- The muzzle Y values are -595, -627 and -657 mm at Z +120 mm. The left handler remains at (0, -285, 50) mm. Both sockets have zero authored rotation. Raw FBX local transforms and Blender reimports were compared against the v1 convention.

## Files and scope

[Blender generator](src/sonic_rifle_v2.py) produces `models/sonic_rifle_mkN_v2.{fbx,blend,json}`, `textures/sonic_rifle_mkN_v2_{d,e}.png` and the linked sheets. Replace N with 1, 2 or 3. Run from the repository root with Blender 5.3 in background mode. The comparison loads the saved v1 models.

The [v1 Unity pose](renders/sonic_rifle_v1_posed.png) and [shipped weapons](renders/shipped_bundle_posed.png) informed this pass. V2 was reviewed in Blender only. Unity lighting, in-game mipmaps and animation beyond the two guide poses remain unverified. No mod or Unity files were changed.
