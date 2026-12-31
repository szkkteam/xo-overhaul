# Brief for Codex (gpt-6.3-astra): model the Pulse Rifle (MK-1, MK-2, MK-3) in headless Blender

You are the 3D modeller. Build the **Pulse Rifle** at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
The idea: a human energy weapon grown from alien parts: a vaned, glowing emitter like stacked rings, a soft-edged dark plum shell with titanium plates, upright glowing violet cells. Rounded where the MAG is hard. It must not look like the red vanilla laser or the white-cyan plasma.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_advanced_rifle_views.png`: **quality target**, vanilla gauss, laser and plasma rifles in the game's own shading. Match their level of detail, crisp bevels, clear value contrast.
2. to 4. the approved design, MK-1 to MK-3, strict side view, muzzle left: `art/xo_weapons_division/refs/xo_pulse_rifle_mk1_x3.png`, `_mk2_`, `_mk3_`. **The model's side view must match these pictures**: same parts, proportions, colours.
5. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our user-approved Division Rifle. Same grip and trigger guard; same bake quality.
Part table with sizes, widths and colours: `art/xo_weapons_division/briefs/rifle_shapes_mag_pulse.md` (exact outlines: function `pulse_rifle` in `art/xo_weapons_division/src/mag_pulse.py`, read-only). Where this brief gives other numbers, this brief wins.
Working scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py`, `src/division_minigun.py`, `src/division_cannon.py`.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X. Icon to model: Y = (x - 392) x 0.0019, Z = 0.105 + (91 - y) x 0.0019; the barrel axis (icon y 91) is Z +0.105.
- Vanes: thin separate discs on a glowing core, radius growing towards the muzzle, gaps deep enough that the core shows as violet bands from the side. Bell: flared ring with a recessed lens.
- Housing: at least two bevel segments on every long edge so it reads soft, 0.055 wide, narrowing to 0.055 or less at the underside, which is flat at Z +0.050 to +0.055 from Y -0.19 to Y -0.37. The left hand holds this.
- Cells: glass cylinders with titanium caps in a tray below the receiver, all inside Y -0.185 to -0.062 (three cells need a radius of about 0.018), down to about Z -0.060. This is tighter than the icon because the left hand sits right in front of them. Cells and tray are the separate `_mag` object.
- Emission maps for all three marks (cells, core, lights): bright violet with a paler centre, everything else black. The diffuse under a light stays a mid violet so the gun still reads when emission is weak.
- Pistol grip and trigger as on the Division rifle, at the origin.
- MK-1: bell front at Y -0.612, butt at Y +0.281; 7 vanes, 1 cell, 1 side light, iron sight posts, open loop stock.
- MK-2: bell front at Y -0.673; 10 vanes, 2 cells, 2 side lights, tube sight, open loop stock.
- MK-3: bell front at Y -0.714 with the crown ring 0.030 in front of it on 2 bars; 11 vanes, 3 cells, 3 side lights, tube sight, closed stock with a light line on its side and a light line under the housing.
Write one script with one parameter table per mark, so the marks share receiver, grip, foregrip and texture painting. Get MK-1 right first; then MK-2 and MK-3 should mostly be parameters.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` (barrel axis at the front end of that mark) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/pulse_rifle_mk1_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/pulse_rifle.py`: deterministic script that builds everything.
- `models/pulse_rifle_mkN.fbx` (objects `pulse_rifle_mkN` and `pulse_rifle_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/pulse_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; `textures/pulse_rifle_mkN_e.png` where the mark glows.
- `renders/pulse_rifle_views.png`: for each mark side (muzzle left), top, front three-quarter, glow included.
- `renders/pulse_rifle_vs_ref.png`: for each mark the design picture above and your side view below, same scale.
- `renders/pulse_rifle_mkN_grip.png` from the tool.

## Budget and rules
- 5,000-7,000 tris per mark (vanilla rifles 3,000-6,500). No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments. One or two bevel segments on hard edges with weighted normals.
- **Look at your renders after every build**, compare with the vanilla sheet and the design. Iterate at least 3 times on MK-1.
- Write only inside `art/xo_weapons_division/`, only files named `pulse_rifle*`, scratch in `art/xo_weapons_division/tmp/pulse/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
