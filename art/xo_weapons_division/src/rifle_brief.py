"""Writes the model and review briefs for the MAG and Pulse rifles. python rifle_brief.py"""
from pathlib import Path
from heavy_brief import REVIEW, B
ITEMS = dict(
 mag=dict(title='MAG Rifle', peer='human_gauss_rifle', idea='a human coil gun: two bare steel rails with an open gap, held by fat copper coils; hard edges, soot-dark receiver, bare steel plates. It must not look like the blue-white vanilla gauss family.',
  budget='4,500-6,500 tris', axis='0.116',
  mk1='muzzle at Y -0.627, butt at Y +0.281; 2 coils, iron sight posts, 1 copper bar in the port, 1 copper band on the magazine; no glow',
  mk2='muzzle at Y -0.688; 3 coils, the flat return yoke on top, box sight, 2 bars and 2 bands; no glow',
  mk3='muzzle at Y -0.752; 4 coils, yoke, box sight, closed stock with the capacitor block, 3 bars and 3 bands; hot orange line in the rail gap and along the lower edge of each coil (emission map)',
  rules='''- Rails: two bars with a real open gap you can see through between the coils. Coils: rounded square blocks with modelled or strongly baked winding grooves and two steel flanges each; 0.075 wide, but the rearmost coil (above the left hand) only 0.060 wide.
- Under-rail foregrip (dark slotted strip below the rear coil): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.37. The left hand holds this. The cable loops from the receiver to the rear coil as in the picture.
- Magazine: Y -0.178 to -0.085, about 0.030 wide, down to about Z -0.055. Separate `_mag` object.'''),
 pulse=dict(title='Pulse Rifle', peer='human_laser_rifle', idea='a human energy weapon grown from alien parts: a vaned, glowing emitter like stacked rings, a soft-edged dark plum shell with titanium plates, upright glowing violet cells. Rounded where the MAG is hard. It must not look like the red vanilla laser or the white-cyan plasma.',
  budget='5,000-7,000 tris', axis='0.105',
  mk1='bell front at Y -0.612, butt at Y +0.281; 7 vanes, 1 cell, 1 side light, iron sight posts, open loop stock',
  mk2='bell front at Y -0.673; 10 vanes, 2 cells, 2 side lights, tube sight, open loop stock',
  mk3='bell front at Y -0.714 with the crown ring 0.030 in front of it on 2 bars; 11 vanes, 3 cells, 3 side lights, tube sight, closed stock with a light line on its side and a light line under the housing',
  rules='''- Vanes: thin separate discs on a glowing core, radius growing towards the muzzle, gaps deep enough that the core shows as violet bands from the side. Bell: flared ring with a recessed lens.
- Housing: at least two bevel segments on every long edge so it reads soft, 0.055 wide, narrowing to 0.055 or less at the underside, which is flat at Z +0.050 to +0.055 from Y -0.19 to Y -0.37. The left hand holds this.
- Cells: glass cylinders with titanium caps in a tray below the receiver, all inside Y -0.185 to -0.062 (three cells need a radius of about 0.018), down to about Z -0.060. This is tighter than the icon because the left hand sits right in front of them. Cells and tray are the separate `_mag` object.
- Emission maps for all three marks (cells, core, lights): bright violet with a paler centre, everything else black. The diffuse under a light stays a mid violet so the gun still reads when emission is weak.'''))
MODEL = '''# Brief for Codex (gpt-6.3-astra): model the {title} (MK-1, MK-2, MK-3) in headless Blender

You are the 3D modeller. Build the **{title}** at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
The idea: {idea}

## References (attached, in this order)
1. `art/_reference/renders/vanilla_advanced_rifle_views.png`: **quality target**, vanilla gauss, laser and plasma rifles in the game's own shading. Match their level of detail, crisp bevels, clear value contrast.
2. to 4. the approved design, MK-1 to MK-3, strict side view, muzzle left: `art/xo_weapons_division/refs/xo_{k}_rifle_mk1_x3.png`, `_mk2_`, `_mk3_`. **The model's side view must match these pictures**: same parts, proportions, colours.
5. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our user-approved Division Rifle. Same grip and trigger guard; same bake quality.
Part table with sizes, widths and colours: `art/xo_weapons_division/briefs/rifle_shapes_mag_pulse.md` (exact outlines: function `{k}_rifle` in `art/xo_weapons_division/src/mag_pulse.py`, read-only). Where this brief gives other numbers, this brief wins.
Working scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py`, `src/division_minigun.py`, `src/division_cannon.py`.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X. Icon to model: Y = (x - 392) x 0.0019, Z = {axis} + (91 - y) x 0.0019; the barrel axis (icon y 91) is Z +{axis}.
{rules}
- Pistol grip and trigger as on the Division rifle, at the origin.
- MK-1: {mk1}.
- MK-2: {mk2}.
- MK-3: {mk3}.
Write one script with one parameter table per mark, so the marks share receiver, grip, foregrip and texture painting. Get MK-1 right first; then MK-2 and MK-3 should mostly be parameters.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` (barrel axis at the front end of that mark) and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/{k}_rifle_mk1_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.

## Deliverables (all under `art/xo_weapons_division/`; N = 1, 2, 3)
- `src/{k}_rifle.py`: deterministic script that builds everything.
- `models/{k}_rifle_mkN.fbx` (objects `{k}_rifle_mkN` and `{k}_rifle_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/{k}_rifle_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; `textures/{k}_rifle_mkN_e.png` where the mark glows.
- `renders/{k}_rifle_views.png`: for each mark side (muzzle left), top, front three-quarter, glow included.
- `renders/{k}_rifle_vs_ref.png`: for each mark the design picture above and your side view below, same scale.
- `renders/{k}_rifle_mkN_grip.png` from the tool.

## Budget and rules
- {budget} per mark (vanilla rifles 3,000-6,500). No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments. One or two bevel segments on hard edges with weighted normals.
- **Look at your renders after every build**, compare with the vanilla sheet and the design. Iterate at least 3 times on MK-1.
- Write only inside `art/xo_weapons_division/`, only files named `{k}_rifle*`, scratch in `art/xo_weapons_division/tmp/{k}/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
'''
if __name__ == '__main__':
    for k, d in ITEMS.items(): (B / f'{k}_rifle_model.md').write_text(MODEL.format(k=k, **d), encoding='utf-8')
REVIEW3 = '''# Codex review pass: {title} MK-1, MK-2, MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Models under review: `art/xo_weapons_division/src/{k}_rifle.py`, original brief `art/xo_weapons_division/briefs/{k}_rifle_model.md` (its shape, hand and budget rules still hold).
Attached in order: views, comparison with the design, posed renders on a soldier in the game engine, the vanilla quality target, then the **current** design pictures MK-1 to MK-3 (they gained surface detail while you were modelling; outlines are unchanged).

1. **Look** and write a critique against vanilla Xenonauts 2 and the design: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all three marks: `src/{k}_rifle_v2.py` producing `models/{k}_rifle_mkN_v2.{{fbx,blend,json}}`, `textures/{k}_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/{k}_rifle_v2_views.png`, `renders/{k}_rifle_v2_vs_ref.png`, `renders/{k}_rifle_v2_before_after.png` (same camera and scale) and `review_{k}_rifle_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `{k}_rifle*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/{k}/`. Other jobs run next to you: leave their files, `refs/` and `icons/` alone.

What the engineer saw: {notes}

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
'''
NOTES3 = dict(
 mag="Hands, sockets and hold are right in the engine: do not move them. (1) MK-2 and MK-3 still have the plain receiver plate: bring them to the current design like MK-1 (dark vent field with slanted slots, slotted top strip, rivets, ticks, teeth between the rails). (2) The design has far more contrast: soot parts near black-brown, steel clearly lighter, dark outlines in the seams. The model is an even mid-grey. (3) Under the game's top light the yoke, the rail tops and the coil flanges burn out to white: paint upward-facing steel about 25 % darker. (4) The copper is a flat orange: darker burnt copper in the grooves and at the lower half, a bright line only on the ridges. (5) Texture detail on receiver and magazine is slightly soft: give those faces more texture area.",
 pulse="Hands, sockets and hold are right in the engine: do not move them. (1) In the engine the glow is diffuse plus emission, and the cells, core and lens wash out to near white. Paint the diffuse under every light a dark violet (about 60,20,110) and keep the emission saturated violet (about 150,66,240), pale only in a narrow centre line. (2) The shell is one flat purple-grey: the current design has a near-black plum lower half, a darker vent field with black slots, a lighter violet edge along the top, dark seams. Match that contrast. (3) Vanes: all the same light grey; the design has dark steel vanes with a light rim, so the glowing gaps read. The core is thinner in the design. (4) Bring all marks to the current design detail: rivets, slotted side plate with dark inset, slotted cell bands, cell tray groove, oval rubber butt pad, ribbed grip. Remove the lettering P-01 to P-03, it is not in the design. (5) Grip: shorter and more upright in the design (it ends about 0.012 higher); the trigger housing above it is a plain block. (6) From above the spine strip alternates pure white and black: tone the white down by about 30 %. (7) MK-3: the short pale rod inside the crown is not wanted; leave the crown empty with the lens behind it.")
if __name__ == '__main__':
    for k, d in ITEMS.items():
        if NOTES3[k]: (B / f'{k}_rifle_review.md').write_text(REVIEW3.format(k=k, title=d['title'], notes=NOTES3[k]), encoding='utf-8')
