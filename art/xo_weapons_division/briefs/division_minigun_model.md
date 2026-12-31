# Brief for Codex (gpt-6.3-astra): model the Division Minigun in headless Blender

You are the 3D modeller. Build one game-ready model of the **Division Minigun** at **Xenonauts 2 vanilla quality**. It is shared by MK-1, MK-2 and MK-3, which differ only by texture. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, three vanilla machine guns in the game's own shading. Match this level of detail, chunky readable shapes, crisp bevels and value range (mid-grey gunmetal with near-black polymer, never a uniformly dark gun).
2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our finished, user-approved **Division Rifle**. The new gun belongs to this family: same alloy plates, same panel language, same ochre accents. Its script `art/xo_weapons_division/src/division_rifle_mk1_v2.py` is proven; reuse its approach (hull tables, UV packing, painted bake) by copying what you need into your own script.
3. to 5. the item's icons MK-1, MK-2, MK-3 (muzzle left): `art/xo_weapons_division/icons/xo_division_minigun_mk1.png`, `_mk2.png`, `_mk3.png`. **The model must be recognisable as the MK-1 icon.** Keep its layout and proportions, except where the hand measurements below require otherwise.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip** (top of the grip, where the palm holds it), metres. Soldier's left is +X.
- Size: total length 1.02 m: muzzle at Y -0.68, butt at Y +0.34.
- **Six rotary barrels** around a hub, held by two clamp rings, each barrel a real cylinder with a dark open bore. Barrel axis at Z +0.120, barrel circle about 0.050 radius overall 0.060 (vanilla-size clearance over the left hand). The cluster is the front 35 % of the gun. This is the feature a player must see from the battle camera: make it chunky, with clear gaps between barrels.
- **Alloy shroud** behind the barrels: the same three slanted alien-alloy plates with a dark slot each as on the Division rifle, on a rounded octagonal body, with the thin ochre collar at its rear end.
- **Carry handle** on top of the shroud, a trapezoid loop with a visible opening. Highest point of the gun: at most Z +0.235.
- **Under-rail foregrip** below the shroud (the dark ribbed strip in the icon): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this.
- **Drum magazine** below the receiver, axis across the gun (X), radius 0.072, width 0.085, centre near Y -0.105, Z -0.030: it must stay between the trigger guard and the left hand (Y -0.180 to -0.030). A short **belt chute with visible brass rounds** climbs from the drum to the receiver on the right side, as in the icon. The drum and chute are the separate `_mag` object.
- **Receiver** with the inset side panel and small ochre marks; short stock with a slim neck and a triangular plate, as in the icon.
- **Pistol grip** at the origin like the Division rifle: same position, angle and size, trigger and guard included.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047. Nothing may hang there.
- Sockets as empties in the FBX, named exactly `muzzle` at (0, -0.68, 0.120) (centre of the barrel circle) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Butt pad centre near Z +0.055, at the end given above, so it meets the shoulder.
- Check with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/division_minigun_grip.png`
  It must print 0 vertices in the left-hand box. The left palm should touch the foregrip in both rows.

## Deliverables (all under `art/xo_weapons_division/`)
- `src/division_minigun.py`: deterministic script that builds everything from scratch.
- `models/division_minigun.fbx` (objects `division_minigun` and `division_minigun_mag`, one shared material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets in Blender and Unity axes, textures).
- Textures 1024x1024 on one non-overlapping UV layout, baked AO plus painted colours and wear per STYLE.txt:
  - `textures/division_minigun_mk1_d.png`
  - `textures/division_minigun_mk2_d.png`: brass-ochre barrel clamp rings, shroud end collars and drum ring (see icon MK-2)
  - `textures/division_minigun_mk3_d.png` and `textures/division_minigun_mk3_e.png` (emission: black except the lights): gunmetal turns blue-black, plates dark blue-black, small ice-blue lights in the three plate slots, on the clamp rings and on the drum face (see icon MK-3)
- `renders/division_minigun_views.png`: side (muzzle left), top, front three-quarter, for MK-1, plus one three-quarter each of MK-2 and MK-3.
- `renders/division_minigun_vs_vanilla.png`: vanilla `reference/assets/mesh/accelerated_lmg.obj` and yours, same scale and camera.
- `renders/division_minigun_grip.png` from the tool above.

## Budget and rules
- 6,000-9,000 tris (vanilla `human_accelerated_lmg` has 9,601). No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments (barrels of a cluster at least 10). One or two bevel segments on hard edges with weighted normals.
- No text or logos copied from real weapons. No glowing parts on MK-1 and MK-2.
- **Look at your renders after every build** and compare them with the vanilla sheet and the icon. Iterate at least 3 times; fix whatever looks rough, boxy, out of proportion or unlike X2.
- Write only inside `art/xo_weapons_division/`, only files named `division_minigun*`, scratch in `art/xo_weapons_division/tmp/minigun/` (set TEMP and TMP there if Blender's temp files are blocked). Another job is building the other gun next to you: do not touch its files, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object, dimensions, the tool's hand-box count, what each iteration fixed, honest remaining gaps, file paths.
