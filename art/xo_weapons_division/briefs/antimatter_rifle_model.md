# Brief for Codex (gpt-6.3-astra): model the AntiMatter Rifle MK-1, MK-2, MK-3 and MK-4 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
Scripts to copy from (do not edit): `src/rail_rifle_v2.py` (parameter tables per mark, grip, painting, emission map), `src/division_rifle_mk1_v2.py` (grip, trigger), `src/pulse_rifle_v2.py` (round parts).

## References (attached, in this order)
1. `art/_reference/renders/vanilla_advanced_rifle_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/rail_rifle_v2_posed.png`: our finished guns on a soldier in the game engine (first row: vanilla). The new gun must keep this level and be clearly its own family.
3. to 6. the icons MK-1 to MK-4 (muzzle left): `art/xo_weapons_division/refs/xo_antimatter_rifle_mk1_x3.png` to `_mk4_x3.png`. **The side view must match them**, except where the measurements below say otherwise. Exact outlines: function `antimatter_rifle` and its helpers in `art/xo_slice5_icons/src/antimatter.py` (read-only).

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - x0) x 0.0019 with x0 = 377, 396, 406, 407 for MK-1, 2, 3, 4; Z = 0.120 + (90 - y) x 0.0019. Barrel axis Z +0.120. Core, cell and shield plate are placed by the numbers below, not by the icon.
- **The core is the signature, and it gives no light:** a matt black sphere (diffuse about 5,5,7, no highlight painted on it) in an octagonal lead cage. Centre at Y -0.140 on the barrel axis. This is further back than in the icon, because the left hand is under the icon's place. Cage radius (Y and Z) 0.066, 0.070, 0.073 and 0.075 for MK-1 to MK-4, flat side down, cage at most 0.060 wide in X; sphere radius 0.036, 0.038, 0.040 and 0.041. The sphere **bulges out of both sides** of the cage by about 0.012, and the cage has an **open gap on top** (about 0.030 wide in X, 90 degrees of arc) through which the sphere is seen from above.
- **Pale grey-violet rim:** a thin bevelled ring (3 to 4 mm) round the sphere on both sides, tilted outward so it catches the eye from the side and from above, plus a thin line on both edges of the top gap. In the emission map it is lit as arcs: MK-1 one arc of 60 degrees, MK-2 two, MK-3 three, each placed so that at least one arc lies on the **upper half**; the lines at the top gap are lit on all marks. It must still be visible as a dark hole with a pale edge in a view from 45 degrees above and behind, 90 px gun length: render that view and look.
- **Jaws** hold the sphere: four steel ones on MK-1, four ceramic on MK-2, six ceramic on MK-3. **MK-4 is sealed:** two ceramic half shells with a leaning slit; behind it black, along its edges the closed rim line; on top the same slit instead of the gap.
- **Lead shield plate** between core and shooter, slightly leaning, with a light edge and four bolts: Y -0.060 to -0.042, **Z +0.060 to +0.205**, X -0.052 to +0.052, corners cut. Measured: the right hand reaches up to Z +0.051 there and the face begins behind Y 0. Do not make it lower, higher or thicker. The receiver starts behind it.
- **Barrel per mark:** MK-1 improvised: bare steel tube, feed pipe, loose cables (round, at least 6 sides) held by three pipe clamps, wire stock with tape. MK-2 closed near-black octagonal casing with two ceramic collars, lead muzzle block with a deep black bore. MK-3 the same casing with ceramic back plates, side strake with four slots and ceramic muzzle jaws, ceramic angle on the stock. MK-4 "Ancient": overlapping ceramic spine plates, two long ceramic fangs around the bore, solid stock with a ceramic plate, **no cell, no cables, no magazine object**; a ceramic seal plate sits where the cell was.
- **Cables** from the cage over the shield plate into the receiver as in the icon (MK-1 two, MK-2 and MK-3 one), highest point Z +0.215 at most.
- **Cell** (`_mag` object, MK-1 to MK-3) hangs under the cage: lead canister with ceramic neck and foot (steel on MK-1), sunk black window with 1, 2 or 3 small lit bars. Inside Y -0.182 to -0.098, about 0.045 wide, down to about Z -0.050.
- **Receiver:** near-black, lead side plate (ceramic on MK-4), slots; iron sights on MK-1, optic on the others.
- **Stock:** butt at Y +0.275 at most, pad at most 0.040 wide; its top edge runs in line with the receiver as in the icon.
- **Hand rail** under the barrel: 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.215 to Y -0.38, on every mark (on MK-1 a plain clamped-on steel rail below the feed pipe). The left hand holds this. In the space |X| < 0.09, Y -0.38 to -0.20, Z +0.05 to +0.13 the fingers wrap round the rail: the barrel may be there, but no loose cables, clamps or strakes wider than |X| 0.032.
- Casing 0.052-0.058 wide, muzzle at most 0.066. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-1 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, muzzle Y, 0.120) with muzzle Y -0.644, -0.714, -0.752, -0.758 for MK-1, 2, 3, 4 and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/antimatter_rifle_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3, 4)
- `src/antimatter_rifle.py`: deterministic script that builds everything.
- `models/antimatter_rifle_mkN.fbx` (objects `antimatter_rifle_mkN` and `antimatter_rifle_mkN_mag`, MK-4 only the first, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/antimatter_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for every mark also `textures/antimatter_rifle_mkN_e.png` (black except the lights).
- `renders/antimatter_rifle_views.png` (each mark: side, top, front three-quarter, battle camera from 45 degrees above and behind), `renders/antimatter_rifle_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (core and cage, shield plate, barrel, cables), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); polymer and casing near black, lead plates clearly lighter, bone ceramic lightest but matt (about 160,151,131, never cream white); upward-facing lead and ceramic about 25 % darker, because the game's top light burns them out; crisp edge highlights; no big empty panels. Pose lessons from the last guns: no blank flat squares on top, colours judged darker than they look in Blender. Emission: only the thin rim lines at the core (about 178,171,216) and the small bars on the cell; everything else, and above all the sphere, is pure black in the emission map. The diffuse under a rim line is a mid grey-violet (about 95,90,115).
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `antimatter_rifle*`, scratch in `art/xo_weapons_division/tmp/antimatter_rifle/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
