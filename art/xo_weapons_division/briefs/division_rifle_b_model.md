# Brief for Codex (gpt-6.3-astra): model the Division Rifle MK-2 and MK-3 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
The MK-1 model exists and is finished: `models/division_rifle_mk1_v2.fbx`, script `src/division_rifle_mk1_v2.py`. Reuse its receiver, grip, trigger, magazine, stock and painting; what changes is listed below. Do not touch its files.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: the finished, user-approved Division Rifle MK-1. MK-2 and MK-3 are clearly the same gun, upgraded.
3. to 4. the icons MK-2 and MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_division_rifle_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them.**

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - 383) x 0.00205, Z = 0.090 + (84 - y) x 0.00205. Barrel axis Z +0.090. Total length 1.009 m as MK-1: muzzle at Y -0.717, butt at Y +0.292.
- **MK-2:** barrel shorter and clearly fatter (radius about 0.020) with a big slotted brake between brass-ochre rings; handguard about 40 mm longer than MK-1 with **four** slanted alloy plates and ochre end plates front and rear; a **brass tube with end caps** under the handguard; two brass bands and a brass base on the magazine; scope as MK-1. No glow.
- **MK-3:** blue-black gunmetal. Barrel is a **long split barrel**: two bars with a row of slanted dark slots between them, open fork at the muzzle with small ice-blue lights; three dark plates with ice-blue slot lights, toothed rail on top of the handguard, dark slotted strip below it, ochre end plates; three lights in the receiver port; a **smooth block sight** with an ice-blue front lens instead of the scope; one light on the stock plate.
- The brass tube (MK-2) and the slotted strip (MK-3) are what the left hand holds: underside at Z +0.050, 0.050-0.060 wide including the handguard edge above it, from Y -0.18 to Y -0.37. That is higher than in the icon because the hand is there.
- Magazine as on MK-1, Y -0.180 to -0.080. Leave out the "D-01" lettering.
- The gun is at most 0.075 wide. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-2 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, -0.717, 0.090) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/division_rifle_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 2, 3)
- `src/division_rifle_b.py`: deterministic script that builds everything.
- `models/division_rifle_mkN.fbx` (objects `division_rifle_mkN` and `division_rifle_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/division_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for MK-3 also `textures/division_rifle_mk3_e.png` (black except the lights).
- `renders/division_rifle_b_views.png` (each mark: side, top, front three-quarter), `renders/division_rifle_b_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (barrel, brake, plates, belt), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing steel about 25 % darker, because the game's top light burns it out; diffuse under a light is dark blue and the emission is saturated ice-blue, not white; crisp edge highlights; no big empty panels.
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `division_rifle*` (and never `division_rifle_mk1*`), scratch in `art/xo_weapons_division/tmp/division_rifle_b/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
