# Brief for Codex (gpt-6.3-astra): model the Sonic Rifle MK-1, MK-2 and MK-3 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
Scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py` (grip, trigger, painting), `src/mag_rifle_v2.py`, `src/division_heavy_v2.py` (parameter tables per mark, bipod).

## References (attached, in this order)
1. `art/_reference/renders/vanilla_advanced_rifle_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/shipped_bundle_posed.png`: our finished guns on a soldier in the game engine. The new gun must keep this level and be clearly its own family.
3. to 5. the icons MK-1 to MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_sonic_rifle_mk1_x3.png`, `_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them**, except where the measurements below say otherwise. Exact outlines: function `sonic_rifle` and its helpers in `art/xo_weapons_division/src/rail_sonic.py` (read-only).

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - x0) x 0.0019 with x0 = 363, 370, 378 for MK-1, 2, 3; Z = 0.120 + (91 - y) x 0.0019. Barrel axis Z +0.120.
- **Blunt emitter head**, a box with two protruding steel lips top and bottom and an **open, sunk front face** full of dark honeycomb cells; the side panels carry the same honeycomb in a frame. Model the box, lips, frame and sunk face; paint the cells into the texture with depth, do not model them. MK-1 small, MK-2 bigger, MK-3 biggest plus a **second, low emitter row** hanging under the head.
- **Resonator** behind it: solid dark-grey block with slanted sunk grooves, 5, 6 or 8 of them (= mark).
- **Housing** in olive drab with a chamfered nose and tail: grey inset plate with the thin amber strip, four slanted black vents, painted bars 1, 2 or 3 (= mark), bolts, panel seam, accessory rail on top. **Pressed steel magazine** with two long dimples, painted bars and an olive foot. **Stock:** olive with a sunk dark panel and ribbed pad.
- Colours: matt olive drab and gunmetal, off-white paint marks, worn edges. It must look like honest military hardware, not science fiction. No other light than the strip.
- **Foregrip** under the front part: 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.38. The left hand holds this.
- Magazine inside Y -0.180 to -0.090, about 0.035 wide, down to about Z -0.050. Separate `_mag` object.
- Head 0.078-0.090 wide, resonator and housing 0.055-0.060. Butt at Y +0.280, not further. The second row of MK-3 ends in front of Y -0.41. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-1 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, muzzle Y, 0.120) with muzzle Y -0.595, -0.627, -0.657 for MK-1, 2, 3 (front of the lips) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/sonic_rifle_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/sonic_rifle.py`: deterministic script that builds everything.
- `models/sonic_rifle_mkN.fbx` (objects `sonic_rifle_mkN` and `sonic_rifle_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/sonic_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for every mark also `textures/sonic_rifle_mkN_e.png` (black except the lights).
- `renders/sonic_rifle_views.png` (each mark: side, top, front three-quarter), `renders/sonic_rifle_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (head, lips, frame, resonator), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing faces about 20 % darker, because the game's top light burns them out; crisp edge highlights; no big empty panels. Glow: only the thin amber strip on the housing (emission about 220,110,25, diffuse under it dark brown); everything else in the emission map is pure black.
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `sonic_rifle*`, scratch in `art/xo_weapons_division/tmp/sonic_rifle/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
