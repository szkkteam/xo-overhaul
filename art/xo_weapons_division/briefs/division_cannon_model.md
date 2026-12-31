# Brief for Codex (gpt-6.3-astra): model the Division Cannon in headless Blender

You are the 3D modeller. Build one game-ready model of the **Division Cannon** at **Xenonauts 2 vanilla quality**. It is shared by MK-1, MK-2 and MK-3, which differ only by texture. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, three vanilla machine guns in the game's own shading. Match this level of detail, chunky readable shapes, crisp bevels and value range (mid-grey gunmetal with near-black polymer, never a uniformly dark gun).
2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our finished, user-approved **Division Rifle**. The new gun belongs to this family: same alloy plates, same panel language, same ochre accents. Its script `art/xo_weapons_division/src/division_rifle_mk1_v2.py` is proven; reuse its approach (hull tables, UV packing, painted bake) by copying what you need into your own script.
3. to 5. the item's icons MK-1, MK-2, MK-3 (muzzle left): `art/xo_weapons_division/icons/xo_division_cannon_mk1.png`, `_mk2.png`, `_mk3.png`. **The model must be recognisable as the MK-1 icon.** Keep its layout and proportions, except where the hand measurements below require otherwise.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip** (top of the grip, where the palm holds it), metres. Soldier's left is +X.
- Size: total length 1.12 m: muzzle at Y -0.78, butt at Y +0.34.
- **A shoulder-fired autocannon**: one long, thick barrel (outer radius about 0.020) with a stepped or fluted section, and a **large two-chamber slotted muzzle brake** (radius about 0.036, length about 0.15, real openings or deep recesses). It must read as a cannon beside the rifle: bigger bore (0.022-0.026 dark opening), fatter brake, heavier receiver.
- **Alloy handguard**: the same three slanted alien-alloy plates with a dark slot each as on the Division rifle, with the thin ochre collar at its rear end. Barrel axis at Z +0.110.
- **Under-rail foregrip** below the handguard (the dark ribbed strip in the icon): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this.
- **Box magazine**, squat and wide for big shells: Y -0.170 to -0.050, down to about Z -0.085, 0.065 wide, with stamped ribs and a base plate. Separate `_mag` object.
- **Deep slab receiver** with an ejection port showing one large shell, inset side panel, small ochre mark, bolts; a low rear sight block on top. Highest point: at most Z +0.200.
- **Heavy skeleton stock** with the triangular plate and thick rubber butt pad, as in the icon.
- **Pistol grip** at the origin like the Division rifle: same position, angle and size, trigger and guard included.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047. Nothing may hang there.
- Sockets as empties in the FBX, named exactly `muzzle` at (0, -0.78, 0.110) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Butt pad centre near Z +0.055, at the end given above, so it meets the shoulder.
- Check with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/division_cannon_grip.png`
  It must print 0 vertices in the left-hand box. The left palm should touch the foregrip in both rows.

## Deliverables (all under `art/xo_weapons_division/`)
- `src/division_cannon.py`: deterministic script that builds everything from scratch.
- `models/division_cannon.fbx` (objects `division_cannon` and `division_cannon_mag`, one shared material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets in Blender and Unity axes, textures).
- Textures 1024x1024 on one non-overlapping UV layout, baked AO plus painted colours and wear per STYLE.txt:
  - `textures/division_cannon_mk1_d.png`
  - `textures/division_cannon_mk2_d.png`: brass-ochre brake rings, handguard end collars, magazine base plate and under-rail edge (see icon MK-2)
  - `textures/division_cannon_mk3_d.png` and `textures/division_cannon_mk3_e.png` (emission: black except the lights): gunmetal turns blue-black, plates dark blue-black, small ice-blue lights in the three plate slots, on the receiver panel and on the magazine side (see icon MK-3)
- `renders/division_cannon_views.png`: side (muzzle left), top, front three-quarter, for MK-1, plus one three-quarter each of MK-2 and MK-3.
- `renders/division_cannon_vs_vanilla.png`: vanilla `reference/assets/mesh/accelerated_lmg.obj` and yours, same scale and camera.
- `renders/division_cannon_grip.png` from the tool above.

## Budget and rules
- 5,000-7,500 tris (vanilla `human_accelerated_lmg` has 9,601). No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments (barrels of a cluster at least 10). One or two bevel segments on hard edges with weighted normals.
- No text or logos copied from real weapons. No glowing parts on MK-1 and MK-2.
- **Look at your renders after every build** and compare them with the vanilla sheet and the icon. Iterate at least 3 times; fix whatever looks rough, boxy, out of proportion or unlike X2.
- Write only inside `art/xo_weapons_division/`, only files named `division_cannon*`, scratch in `art/xo_weapons_division/tmp/cannon/` (set TEMP and TMP there if Blender's temp files are blocked). Another job is building the other gun next to you: do not touch its files, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object, dimensions, the tool's hand-box count, what each iteration fixed, honest remaining gaps, file paths.
