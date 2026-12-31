# Brief for Codex (gpt-6.3-astra): model the Sonic Machinegun MK-1, MK-2 and MK-3 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
**Start from `src/sonic_rifle.py`** (the finished rifle of this family: same parts, materials and painting, larger) and take the bipod from `src/division_heavy_v2.py`. Do not edit them. Also useful: `src/division_rifle_mk1_v2.py` (grip, trigger, painting), `src/mag_rifle_v2.py`, `src/division_heavy_v2.py` (parameter tables per mark, bipod).

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/sonic_rifle_v1_posed.png`: the rifles of this family on a soldier in the game engine (first row: vanilla). The new gun must keep this level and be clearly its own family.
3. to 5. the icons MK-1 to MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_sonic_heavy_mk1_x3.png`, `_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them**, except where the measurements below say otherwise. Exact outlines: function `sonic_heavy` and its helpers in `art/xo_weapons_division/src/rail_sonic.py` (read-only).

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - x0) x 0.0020 with x0 = 386, 398, 406 for MK-1, 2, 3; Z = 0.135 + (89 - y) x 0.0020. Barrel axis Z +0.135.
- **Blunt emitter head**, a box with two protruding steel lips top and bottom and an **open, sunk front face** full of dark honeycomb cells; the side panels carry the same honeycomb in a frame. Model the box, lips, frame and sunk face; paint the cells into the texture with depth, do not model them. MK-1 small, MK-2 bigger, MK-3 biggest plus a **second, low emitter row** hanging under the head.
- **Resonator** behind it: solid dark-grey block with slanted sunk grooves, 5, 6 or 8 of them (= mark).
- **Housing** in olive drab with a chamfered nose and tail: grey inset plate with the thin amber strip, four slanted black vents, painted bars 1, 2 or 3 (= mark), bolts, panel seam, accessory rail on top. **Pressed steel magazine** with two long dimples, painted bars and an olive foot. **Stock:** olive with a sunk dark panel and ribbed pad.
- Colours: matt olive drab and gunmetal, off-white paint marks, worn edges. It must look like honest military hardware, not science fiction. No other light than the strip.
- **Under-rail** below the front part: 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this. The folded bipod is two round legs with a hinge at the rear; its feet end in front of the hand (Y beyond -0.39), where they may hang down to Z +0.020. MK-3 has no bipod.
- **Magazine:** in the icon it reaches into the space of the left hand. Keep it inside Y -0.182 to -0.078, make it 0.085-0.095 wide across the gun and down to about Z -0.110, so it still reads as a heavy magazine. Separate `_mag` object.
- **Carry handle** on two posts over the receiver as in the icon, but its top at most Z +0.262 and its rear end not behind Y -0.030, because the soldier's face is there.
- **Stock short, in line with the receiver as in the icon:** butt at Y +0.275 at most (this is what keeps it out of the shoulder in crouched firing), pad Z -0.020 to +0.150, at most 0.040 wide.
- Head 0.100-0.120 wide, resonator and housing 0.068-0.074. The second row of MK-3 ends in front of Y -0.45. It must look a class heavier than the Sonic Rifle. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-1 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, muzzle Y, 0.135) with muzzle Y -0.712, -0.756, -0.788 for MK-1, 2, 3 (front of the lips) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/sonic_heavy_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/sonic_heavy.py`: deterministic script that builds everything.
- `models/sonic_heavy_mkN.fbx` (objects `sonic_heavy_mkN` and `sonic_heavy_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/sonic_heavy_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for every mark also `textures/sonic_heavy_mkN_e.png` (black except the lights).
- `renders/sonic_heavy_views.png` (each mark: side, top, front three-quarter), `renders/sonic_heavy_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (head, lips, frame, resonator), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing faces about 20 % darker, because the game's top light burns them out; crisp edge highlights; no big empty panels. Glow: only the thin amber strip on the housing (emission about 220,110,25, diffuse under it dark brown); everything else in the emission map is pure black.
- Seen on the Sonic Rifle in the engine, avoid it here: the top of the steel lip was a blank white square (upward-facing steel 35 % darker, with a sunk panel, grooves and bolts); the olive frame round the honeycomb was too yellow and bright (thin, dull edge); the amber strip was dull (emission core about 255,150,45 with a darker rim); side plates of head and resonator were flat grey (vertical gradient, soot at the front, worn edges).
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `sonic_heavy*`, scratch in `art/xo_weapons_division/tmp/sonic_heavy/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
