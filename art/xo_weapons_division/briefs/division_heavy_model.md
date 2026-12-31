# Brief for Codex (gpt-6.3-astra): model the Division Machinegun MK-1, MK-2 and MK-3 in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
Scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py`, `src/division_minigun_v2.py`, `src/division_cannon_v2.py`.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: the finished, user-approved Division Rifle MK-1. The machinegun is its bigger brother: same alloy plates, panel language, ochre accents.
3. to 5. the icons MK-1 to MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_division_heavy_mk1_x3.png`, `_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them**, except where the hand measurements say otherwise.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - 388) x 0.0021, Z = 0.105 + (83 - y) x 0.0021. Barrel axis Z +0.105. Total length 1.094 m for all marks: muzzle at Y -0.781, butt at Y +0.313.
- **All marks:** deep slab receiver with a sloped top cover, rear sight, inset side panel with bolts; open feed window on the right side with **a short belt of brass rounds** going down into the ammo box; heavy triangular stock with a thick butt pad; folded bipod under the handguard.
- **Ammo box** (separate `_mag` object): in the icon it reaches into the space of the left hand. In the model it must stay inside Y -0.182 to -0.078, so make it wider across the gun instead (0.095-0.105) and down to about Z -0.125, so it still reads as a big belt box.
- **Folded bipod:** the two legs lie side by side in an under-rail and form the grip surface: underside flat at Z +0.050, 0.050-0.060 wide, from Y -0.18 to Y -0.39; the feet end in front of the hand.
- **MK-1:** slim ribbed barrel with a small flash hider and front sight post; three alloy plates; plain box with a bolted panel. No glow.
- **MK-2:** fat barrel, big slotted brake with brass-ochre rings, front sight; longer handguard with **four** plates and ochre end plates; box with two brass bands and a louvred window. No glow.
- **MK-3:** blue-black gunmetal, **long split barrel** (two bars with slanted dark slots between, forked muzzle with ice-blue lights), three dark plates with ice-blue slot lights, toothed rail on the handguard, lights in the receiver panel, on the stock plate and on the box, box with three dark louvres.
- Highest point at most Z +0.200. The gun is at most 0.080 wide apart from the ammo box. Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get MK-1 right first.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at (0, -0.781, 0.105) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/division_heavy_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/division_heavy.py`: deterministic script that builds everything.
- `models/division_heavy_mkN.fbx` (objects `division_heavy_mkN` and `division_heavy_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/division_heavy_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for MK-3 also `textures/division_heavy_mk3_e.png` (black except the lights).
- `renders/division_heavy_views.png` (each mark: side, top, front three-quarter), `renders/division_heavy_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (barrel, brake, plates, belt), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing steel about 25 % darker, because the game's top light burns it out; diffuse under a light is dark blue and the emission is saturated ice-blue, not white; crisp edge highlights; no big empty panels.
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `division_heavy*` (and never `division_rifle_mk1*`), scratch in `art/xo_weapons_division/tmp/division_heavy/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
