# Brief for Codex (gpt-6.3-astra): model the Rail Machinegun MK-1, MK-2 and MK-3 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
**Start from `src/rail_rifle.py`** (the finished rifle of this family: same parts, materials and painting, larger) and take the bipod from `src/division_heavy_v2.py`. Do not edit them. Also useful: `src/division_rifle_mk1_v2.py` (grip, trigger, painting), `src/mag_rifle_v2.py`, `src/division_heavy_v2.py` (parameter tables per mark, bipod).

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/rail_rifle_v1_posed.png`: the rifles of this family on a soldier in the game engine (first row: vanilla). The new gun must keep this level and be clearly its own family.
3. to 5. the icons MK-1 to MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_rail_heavy_mk1_x3.png`, `_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them**, except where the measurements below say otherwise. Exact outlines: function `rail_heavy` and its helpers in `art/xo_weapons_division/src/rail_sonic.py` (read-only).

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - x0) x 0.0020 with x0 = 402, 413, 420 for MK-1, 2, 3; Z = 0.135 + (88 - y) x 0.0020. Barrel axis Z +0.135.
- **Two armour beams** above and below an open gap, and in the gap **one unbroken white-hot rail** from its pointed tip at the muzzle into the slot of the receiver. It is the signature: visible from both sides and from above at an angle, never crossed by anything. The beams have cut steel tips, the lower beam stands back about 40 mm.
- **Steel clamps** hold the beams from above and from below and stop short of the rail: two pairs on MK-1, three on MK-2, four on MK-3. MK-2 and MK-3 carry a **radiator comb** on the upper beam (thin fins, modelled as one toothed strip); MK-3 has a bolted steel slab on the upper beam sides with a second thin hot line in it.
- **Receiver:** graphite block with a light steel cheek plate cut round the rail slot, window with 1, 2 or 3 white bars (= mark), sunk slots, bolts. **Magazine** with a black window and 1, 2 or 3 white bars, steel foot. **Stock:** solid wedge with a round steel recoil damper on top, ribbed pad; MK-3 has a short hot line in it.
- Colours: cold graphite, near-black polymer, light steel for clamps and cheek plate. No blue, no copper.
- **Under-rail** below the front part: 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this. The folded bipod is two round legs with a hinge at the rear; its feet end in front of the hand (Y beyond -0.39), where they may hang down to Z +0.020.
- **Magazine:** in the icon it reaches into the space of the left hand. Keep it inside Y -0.182 to -0.078, make it 0.085-0.095 wide across the gun and down to about Z -0.110, so it still reads as a heavy magazine. Separate `_mag` object.
- **Carry handle** on two posts over the receiver as in the icon, but its top at most Z +0.262 and its rear end not behind Y -0.030, because the soldier's face is there.
- **Stock short, in line with the receiver as in the icon:** butt at Y +0.275 at most (this is what keeps it out of the shoulder in crouched firing), pad Z -0.020 to +0.150, at most 0.040 wide.
- Beams 0.060-0.066 wide, clamps at most 0.080. It must look a class heavier than the Rail Rifle: thicker beams and rail, deeper receiver. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-1 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, muzzle Y, 0.135) with muzzle Y -0.762, -0.806, -0.834 for MK-1, 2, 3 (tip of the hot rail) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/rail_heavy_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/rail_heavy.py`: deterministic script that builds everything.
- `models/rail_heavy_mkN.fbx` (objects `rail_heavy_mkN` and `rail_heavy_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/rail_heavy_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for every mark also `textures/rail_heavy_mkN_e.png` (black except the lights).
- `renders/rail_heavy_views.png` (each mark: side, top, front three-quarter), `renders/rail_heavy_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (beams, clamps, comb, rail), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing steel about 25 % darker, because the game's top light burns it out; crisp edge highlights; no big empty panels. Glow: the hot line is warm white (255,249,238) in the emission map with a narrow, slightly darker warm-grey rim, the diffuse under it a mid warm grey (about 150,146,140), so it reads as white-hot metal in engine and not as a hole in the picture; everything else in the emission map is pure black.
- Seen on the Rail Rifle in the engine, avoid it here: graphite and polymer were too light (make them about 25 % darker than in `rail_rifle`) and clamps and cheek plate too dull (15 % lighter on the sides, crisp light edge); the hot rail was a flat white area (give it a warm-grey rim, faint seams every 60-70 mm, a darker tip facet) and jumped in height at the receiver slot (keep one straight line); receiver and upper beam were plain from above (sunk centre groove, cross seams, bolts); foregrip slots were half hidden.
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `rail_heavy*`, scratch in `art/xo_weapons_division/tmp/rail_heavy/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
