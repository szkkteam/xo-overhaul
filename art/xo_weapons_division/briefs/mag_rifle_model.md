# Brief for Codex (gpt-6.3-astra): model the MAG Rifle (MK-1, MK-2, MK-3) in headless Blender

You are the 3D modeller. Build the **MAG Rifle** at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
The idea: a human coil gun: two bare steel rails with an open gap, held by fat copper coils; hard edges, soot-dark receiver, bare steel plates. It must not look like the blue-white vanilla gauss family.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_advanced_rifle_views.png`: **quality target**, vanilla gauss, laser and plasma rifles in the game's own shading. Match their level of detail, crisp bevels, clear value contrast.
2. to 4. the approved design, MK-1 to MK-3, strict side view, muzzle left: `art/xo_weapons_division/refs/xo_mag_rifle_mk1_x3.png`, `_mk2_`, `_mk3_`. **The model's side view must match these pictures**: same parts, proportions, colours.
5. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our user-approved Division Rifle. Same grip and trigger guard; same bake quality.
Part table with sizes, widths and colours: `art/xo_weapons_division/briefs/rifle_shapes_mag_pulse.md` (exact outlines: function `mag_rifle` in `art/xo_weapons_division/src/mag_pulse.py`, read-only). Where this brief gives other numbers, this brief wins.
Working scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py`, `src/division_minigun.py`, `src/division_cannon.py`.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X. Icon to model: Y = (x - 392) x 0.0019, Z = 0.116 + (91 - y) x 0.0019; the barrel axis (icon y 91) is Z +0.116.
- Rails: two bars with a real open gap you can see through between the coils. Coils: rounded square blocks with modelled or strongly baked winding grooves and two steel flanges each; 0.075 wide, but the rearmost coil (above the left hand) only 0.060 wide.
- Under-rail foregrip (dark slotted strip below the rear coil): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.37. The left hand holds this. The cable loops from the receiver to the rear coil as in the picture.
- Magazine: Y -0.178 to -0.085, about 0.030 wide, down to about Z -0.055. Separate `_mag` object.
- Pistol grip and trigger as on the Division rifle, at the origin.
- MK-1: muzzle at Y -0.627, butt at Y +0.281; 2 coils, iron sight posts, 1 copper bar in the port, 1 copper band on the magazine; no glow.
- MK-2: muzzle at Y -0.688; 3 coils, the flat return yoke on top, box sight, 2 bars and 2 bands; no glow.
- MK-3: muzzle at Y -0.752; 4 coils, yoke, box sight, closed stock with the capacitor block, 3 bars and 3 bands; hot orange line in the rail gap and along the lower edge of each coil (emission map).
Write one script with one parameter table per mark, so the marks share receiver, grip, foregrip and texture painting. Get MK-1 right first; then MK-2 and MK-3 should mostly be parameters.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` (barrel axis at the front end of that mark) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/mag_rifle_mk1_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/mag_rifle.py`: deterministic script that builds everything.
- `models/mag_rifle_mkN.fbx` (objects `mag_rifle_mkN` and `mag_rifle_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/mag_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; `textures/mag_rifle_mkN_e.png` where the mark glows.
- `renders/mag_rifle_views.png`: for each mark side (muzzle left), top, front three-quarter, glow included.
- `renders/mag_rifle_vs_ref.png`: for each mark the design picture above and your side view below, same scale.
- `renders/mag_rifle_mkN_grip.png` from the tool.

## Budget and rules
- 4,500-6,500 tris per mark (vanilla rifles 3,000-6,500). No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments. One or two bevel segments on hard edges with weighted normals.
- **Look at your renders after every build**, compare with the vanilla sheet and the design. Iterate at least 3 times on MK-1.
- Write only inside `art/xo_weapons_division/`, only files named `mag_rifle*`, scratch in `art/xo_weapons_division/tmp/mag/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
