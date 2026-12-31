# Slice 7: aircraft art, facts for the Corsair and the planes after it (answers scout question 1)

Read from the game's bundles and code on 2026-12-22. Nothing was run in the game or built in Unity.
Tags: [V] prefab or texture data, [V code] decompiled code, [?] not verified, [GAME] only a start of the game proves it.

## 1. The main fact
**The air battle has no 3D aircraft.** Every plane and UFO there is a flat outline picture on a `SpriteRenderer` [V]. The 3D model never enters the game. It is the source for the pictures below. A mesh in the prefab would also miss the fade-out and the damage flash, which only change a sprite's colour [V code].

| Picture | Vanilla file (Phantom) | Size | Notes |
|---|---|---|---|
| Battle drawing | `aircombat/actor/xenonaut/phantom.svg`, in the prefab | 0.51 x 0.65 sprite units | nose up, flat mesh with vertex colours, no texture; line 52 224 130, inner line 36 146 86, fill 28 62 45 (read off our render) |
| Small icon | `ui/aircombat/combatants/ac_combatant_interceptor_tier2.png` | 72 x 72 | named on the profile (`ACUIPortrait`) |
| Health picture | `ui/aircombat/aircraft/ac_combatant_interceptor_tier2^000.png` to `^100.png` | 180 x 180, 11 files | found by the small icon's **file name** plus health in steps of 10 [V code]; green part = health left |
| Hangar picture | `ui/aircraft/portrait/normal/interceptor_tier2.png` | 1536 x 864 | seen from above, **nose to the right**; `portrait/cons/..._constr.png` while it is built |
| Equipment layers | `ui/aircraft/equipment/engine_tier1^interceptor_tier2^default.png` and others | 1536 x 864 (engine) | found by the hangar picture's **file name** [V code] |
| Weapon layers | `cannon_tier1^default^default.png` | 400 x 120 | shared by all planes, placed by `PaperDollPivot` of each slot on the profile |
| Building pictures | `ui/aircraft/building/normal/` and `cons/interceptor_tier2_hangar_h`, `_v` | 284 x 142, 142 x 284 | |

Vanilla has leftover pictures called `corsair_h.png` and `corsair_v.png` in both building folders [V]. **Name ours `xo_corsair_*`**, or we replace or pick up those.

## 2. The prefab
Angel and Phantom are the same apart from sprite, scale, collider shape and the first four hardpoint positions [V].
```
interceptor_tier1      AirCombatAircraftDataBehaviour, AirCombatFadeEffectsDataBehaviour, Rigidbody (kinematic, no gravity)
  scaler               scale 0.5 1 0.5 (Phantom 0.6 1 0.6)
    visual             visualRootContainer: the roll and the wingover squash this object
      angel            SpriteRenderer, y 0.1, turned 90 degrees about X, scale 1.45 (Phantom 1.4), material Unlit_Vector
    ui_aircraft_circle-selection, .._nofill, ui_target-reticle     SpriteRenderers: highlighted, selected, targeted
    ui_anchor          -1 0 1
    collider           layer 21, ProtoShape2D + MeshFilter + MeshRenderer + convex trigger MeshCollider + kinematic Rigidbody + ACCollisionDetectionBehaviour
    roll_left_preview, roll_right_preview, wingover_preview        each with the plane's sprite again
    hardpoints/0..5
  los_source           y 5, six children "Source", each a disabled Camera + LOS.LOSSource
```
- **Facing:** nose = +Z, right wing = +X; the camera looks straight down [V].
- **Size in world units (wide x long):** Angel 0.34 x 0.50, Phantom 0.43 x 0.55, alien Fighter 0.64 x 0.66 [V, computed]. The camera prefab is orthographic with size 12 and may zoom in 2.4 times [V]. At 1080p that makes 45 to 108 pixels per unit, so an Angel is about 22 to 54 pixels long [?: start zoom not seen].
- **Hardpoints and muzzles are the same points.** A shot starts at `hardpointAnchorGOs[n]`, n = position of the weapon's slot among the profile's `Hardpoint` slots; a missing point falls back to the plane's centre [V code]. Angel 0/1 (+-0.2, 0, -0.1), 2/3 (0.02 and -0.06, 0, 0.32), 4/5 at 0. Phantom 0/1 (0.16 and -0.2, 0, 0.03), 2/3 (0.03 and -0.09, 0, 0.37), 4/5 at 0. Values are before `scaler`.
- **No engine trail** and no particle object in the prefab [V].
- **Hit and death:** the main sprite fades out, then the object is destroyed. The white flash on damage is for alien craft only [V code].
- **Collider:** the prefab stores no mesh. `ProtoShape2D` builds it from its outline points when the plane is created [V code].
- The alien Fighter adds `AirCombatVisibilityBehaviour` and `LOSVisibilityInfo`, and has no previews, selection circles or `los_source`.

## 3. What ours must copy
1. The whole tree above, same names and layer 21. Change only: the sprite in four places (visual and three previews), scale, collider outline, hardpoints.
2. All references of `AirCombatAircraftDataBehaviour`: three previews, hardpoint list in slot order, `visualRootContainer`, four renderer lists; and `spriteRenderer` of the fade script.
3. Corsair, proposed: 0.475 wide x 0.416 long; hardpoints 0/1 at the cannon muzzles, 2/3 at the missiles, further points at 0.
4. For the hangar: body picture **without** cannon pods and missiles (they come as layers), engine pictures as own layers, `PaperDollPivot` on our four pylons.

## 4. What could fail
| Risk | Why | Answer |
|---|---|---|
| `UIAnchor` is empty: an error every frame | it is a property stored by FullInspector in `_objectReferences`, `_serializedStateKeys`, `_serializedStateValues`, not a normal field [V code] | our stub needs these lists plus `_sharedStateGuid`, filled as in vanilla (`IsVisible` = true, `UIAnchor` = 0, first reference = ui_anchor) |
| Old values win over our fields | the same lists also hold copies of the renderer and hardpoint lists | store only `IsVisible` and `UIAnchor` there [GAME] |
| `ProtoShape2D`, `LOSSource` do not bind | they live in `Assembly-CSharp-firstpass`; our kit's stubs compile into `Assembly-CSharp` | stubs for them under `Assets/Plugins/`. For the collider a baked mesh in the bundle can replace ProtoShape2D [GAME] |
| Plane cannot be clicked or hit | layer 21 has no name in our kit; the code asks for the layer called "AC Collider" | set the number 21 |
| Enemies stay hidden | the six `LOSSource` objects may be what reveals them | copy them all [GAME] |
| Sprite invisible or wrong | `Unlit_Vector` belongs to Unity's vector package, which the kit does not have | a normal sprite texture with `Sprites/Default`; vanilla uses that shader too, on the collider's material |
| Hangar or health picture missing | found by file name, no fallback | one name stem for every file, checked by a script |

**Simplest way, recommended as the first try in T1:** no own prefab. The profile points to `interceptor_tier2.prefab` and a small code part swaps the four sprites, the scale and the hardpoints when the plane is created. No bundle, no stubs, and every risk above except the picture names is gone. An own prefab is the second choice. Both are untested [GAME].

## 5. Corsair clay
`art/xo_slice7_air/corsair/renders/clay_sheet.png`. Sources in `src/`: `build_corsair.py` (model in metres), `clay.py`, `glyph.py` (battle drawing from the model's measures), `vanilla_sprites.py` (vanilla drawings for comparison, never shipped).
Separate moving parts: canopy; inner flaps, outer flaps, ailerons; 2 rudders; 2 elevators; 2 bay doors; 3 gear doors. Not built yet: gear legs, wells, bay inside; fans, nozzle petals and impeller are not separated. **No picture in the game shows any of them moving**, so they are only worth building for other uses.

## 6. Clay of the other five (2026-12-22)
Overview of all six: `art/xo_slice7_air/overview.png`; outlines at battle size: `art/xo_slice7_air/outlines.png`; one sheet each: `art/xo_slice7_air/<plane>/renders/clay_sheet.png`. No paint, no refine pass. The user has not judged any of the six yet.
- **Sources:** `<plane>/src/build.py` (model in metres), shared `common/`: `kit.py`, `parts.py` (intake, nozzle, canopy, wing, fin, torpedo, cannon, missile, turret, markings), `clay.py` and `bl.sh` (views), `glyphs.py` (battle drawings), `outlines.py`, `sheet.py`, `overview.py`. The Corsair keeps its own `src/`.
- **Battle size, proposed (wide x long, world units):** Corsair 0.475 x 0.416, Lancer 0.33 x 0.60, Merlin 0.52 x 0.60, Contrail 0.55 x 0.53, Z-1 0.56 x 0.35, AWACS 0.69 x 0.53. In `common/sizes.json`.
- **Vanilla's Falcon and Angel share one battle drawing at one size** [V], so those two cannot be told apart in a fight; ours can.
- **Loads are an own object** in all five new models, so hangar pictures can be rendered without them (view `body`). The drawings show them always: an outline does not change when a torpedo is fired or another weapon is fitted.
- **Hangar frame:** every sheet shows the plane inside 1536 x 864, at most 1015 x 790, so no wing tip is cut off.
- **Slot count against the table:** Lancer 4 torpedo places + turret, Merlin 6 + turret, Contrail 3 cannons + 1 missile, Z-1 1 + 1, AWACS none. The Lancer's fifth torpedo (instead of the point defence) has no place on the model.

## 7. Paint and pictures (all six done 2026-12-22, none seen in the game yet)
- **Shapes are frozen** (user, 2026-12-22, through the coordinator: "you can paint the ships as they are"). Paint and pictures only.
- **Schemes:** Corsair green splinter, orange tips · Lancer light navy grey, yellow · Merlin the same body darker, white bands · Contrail charcoal, cyan strip · Z-1 sheet metal with primer patches, test marks · AWACS white with orange bands, striped disc. User sheet: `art/xo_slice7_air/hangar_overview.png`.
- **Refine pass** (gpt-6.3-astra, one per plane): done for all six, outlines unchanged; floating bands, doors and flaps fixed. State before it: `art/xo_slice7_air/clay_v1/`.
- **Pictures:** `art/xo_slice7_air/<plane>/export/texture/strategy/...`, 24 files with vanilla's names and sizes under `xo_<plane>`. Copy the folder over the mod's `texture/`. Sheet: `<plane>/renders/final_sheet.png`.
- **Rebuild one plane** (from `art/xo_slice7_air`): `sh common/pass.sh <plane> body 64`, the same with `cons` (Blender, 1-4 min each), then `python common/pictures.py <plane> [body,cons,layers,small|all]` (2 min, no Blender) and, inside `common/`, `python final_sheet.py <plane>`. All pictures, entries and sheets of some or all planes: `sh common/all.sh [plane...]`. Paint, stencils, plates, tanks and workshop things: `<plane>/src/paint.py`.
- **Weapon layers lie under the plane** [V code: sorted by the identifier list, weapons before `fuselage`; engine, armour and tanks above]. So the pods hide below the wing and only barrels and noses show. `pivots.json` holds the fitting `PaperDollPivot` values per slot, for all six (they replace the estimates of the profiles). The point defence of Lancer and Merlin sits before the right wing, off centre on purpose: under the body nobody would see it. The Contrail's missile hangs under the right wing. The aircraft owner's present estimates for the Corsair (0.42, 0.72) put the guns under the booms.
- **`planes.json`** (all six, slots in profile order, left one first in both files): from `common/planes_json.py`. `width` = battle size; `collider` = our size through the drawing of the parent's prefab; `hardpoints` = metres x units per metre / that prefab's `scaler`. Parents: Contrail = Gemini, AWACS = Falcon (scale 0.5), the others = Phantom (0.6); numbers in `PARENT` of the script.
- **Engine layers are empty on purpose:** ours keep `engine_gemini` for good, the engine belongs to the body picture.
- **Build project pictures** (25th file per plane): `python common/project.py` makes `ui/engineering/xo_air_<plane>.png` (248x165) from the hangar pictures and copies them into `_xo_next`. As in vanilla: from above, nose right, no weapons, clear background. Sheet: `art/xo_slice7_air/project_sheet.png`.

## 8. Tier 4 weapons and MAG/Rail turrets (release, 2026-12-23, not seen in the game yet)
- `art/xo_slice7_air/common/tier4.py [layers|icons|turrets|install]` paints and installs them; `coverage.py` lists missing hangar layers; `tier4_sheet.py` makes `art/release_review/aircraft_after.png`.
- Layers `cannon_tier4`, `missile_tier4`, `torpedo_tier4` `^default^default.png`; icons `aircraft_weapons/xo_missile_tier4.png`, `xo_torpedo_tier4.png` (Portrait op in the two item patches); project pictures `xo_air_missile_tier4.png`, `xo_air_torpedo_tier4.png` made from the icons. They replace the older flat-look ones; `art/xo_slice5_icons/src/install.py` still installs those: run `tier4.py install` after it.
- **Singularity keeps `torpedo_tier4`**: the id is not only a picture key. `no_torpedo()` in `tools/xo_air.py` forbids torpedoes on the four-hardpoint planes by `AircraftEquipmentID`; an own id would let the Singularity Torpedo through.
- Turret pictures of the MAG and Rail cannon: `OWN_TURRETS` / `turret_pictures()` in `tools/xo_gen.py` (component `PortraitAndPaperdollLayers`, one entry per tank, then `default`).
- Left as vanilla has it: the Falcon has no armour or tank layer, the Phantom's and Gemini's engine is in the body.
