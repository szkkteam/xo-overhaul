"""Writes model and review briefs for Division Rifle MK-2/3 and Division Machinegun MK-1..3 (one own mesh per mark). python marks_brief.py"""
from pathlib import Path
B = Path(__file__).resolve().parents[1] / 'briefs'
ITEMS = dict(
 division_rifle_b=dict(stem='division_rifle', title='Division Rifle MK-2 and MK-3', marks='2, 3', first='MK-2', legacy='The MK-1 model exists and is finished: `models/division_rifle_mk1_v2.fbx`, script `src/division_rifle_mk1_v2.py`. Reuse its receiver, grip, trigger, magazine, stock and painting; what changes is listed below. Do not touch its files.',
  refs='''2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: the finished, user-approved Division Rifle MK-1. MK-2 and MK-3 are clearly the same gun, upgraded.
3. to 4. the icons MK-2 and MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_division_rifle_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them.**''',
  map='Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - 383) x 0.00205, Z = 0.090 + (84 - y) x 0.00205. Barrel axis Z +0.090. Total length 1.009 m as MK-1: muzzle at Y -0.717, butt at Y +0.292.',
  shape='''- **MK-2:** barrel shorter and clearly fatter (radius about 0.020) with a big slotted brake between brass-ochre rings; handguard about 40 mm longer than MK-1 with **four** slanted alloy plates and ochre end plates front and rear; a **brass tube with end caps** under the handguard; two brass bands and a brass base on the magazine; scope as MK-1. No glow.
- **MK-3:** blue-black gunmetal. Barrel is a **long split barrel**: two bars with a row of slanted dark slots between them, open fork at the muzzle with small ice-blue lights; three dark plates with ice-blue slot lights, toothed rail on top of the handguard, dark slotted strip below it, ochre end plates; three lights in the receiver port; a **smooth block sight** with an ice-blue front lens instead of the scope; one light on the stock plate.
- The brass tube (MK-2) and the slotted strip (MK-3) are what the left hand holds: underside at Z +0.050, 0.050-0.060 wide including the handguard edge above it, from Y -0.18 to Y -0.37. That is higher than in the icon because the hand is there.
- Magazine as on MK-1, Y -0.180 to -0.080. Leave out the "D-01" lettering.''',
  muzzle='(0, -0.717, 0.090)', width='The gun is at most 0.075 wide.'),
 division_heavy=dict(stem='division_heavy', title='Division Machinegun MK-1, MK-2 and MK-3', marks='1, 2, 3', first='MK-1', legacy='Scripts to copy from (do not edit): `src/division_rifle_mk1_v2.py`, `src/division_minigun_v2.py`, `src/division_cannon_v2.py`.',
  refs='''2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: the finished, user-approved Division Rifle MK-1. The machinegun is its bigger brother: same alloy plates, panel language, ochre accents.
3. to 5. the icons MK-1 to MK-3 (muzzle left): `art/xo_weapons_division/refs/xo_division_heavy_mk1_x3.png`, `_mk2_x3.png`, `_mk3_x3.png`. **The side view must match them**, except where the hand measurements say otherwise.''',
  map='Icon to model (pictures are 3x the icon): icon x = picture x / 3, Y = (x - 388) x 0.0021, Z = 0.105 + (83 - y) x 0.0021. Barrel axis Z +0.105. Total length 1.094 m for all marks: muzzle at Y -0.781, butt at Y +0.313.',
  shape='''- **All marks:** deep slab receiver with a sloped top cover, rear sight, inset side panel with bolts; open feed window on the right side with **a short belt of brass rounds** going down into the ammo box; heavy triangular stock with a thick butt pad; folded bipod under the handguard.
- **Ammo box** (separate `_mag` object): in the icon it reaches into the space of the left hand. In the model it must stay inside Y -0.182 to -0.078, so make it wider across the gun instead (0.095-0.105) and down to about Z -0.125, so it still reads as a big belt box.
- **Folded bipod:** the two legs lie side by side in an under-rail and form the grip surface: underside flat at Z +0.050, 0.050-0.060 wide, from Y -0.18 to Y -0.39; the feet end in front of the hand.
- **MK-1:** slim ribbed barrel with a small flash hider and front sight post; three alloy plates; plain box with a bolted panel. No glow.
- **MK-2:** fat barrel, big slotted brake with brass-ochre rings, front sight; longer handguard with **four** plates and ochre end plates; box with two brass bands and a louvred window. No glow.
- **MK-3:** blue-black gunmetal, **long split barrel** (two bars with slanted dark slots between, forked muzzle with ice-blue lights), three dark plates with ice-blue slot lights, toothed rail on the handguard, lights in the receiver panel, on the stock plate and on the box, box with three dark louvres.''',
  muzzle='(0, -0.781, 0.105)', width='Highest point at most Z +0.200. The gun is at most 0.080 wide apart from the ammo box.'))
RULES = '''## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047.
- Sockets as empties in each FBX, named exactly `muzzle` at {muzzle} and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Check each mark with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/{stem}_mkN_grip.png`
  It must print 0 vertices in the left-hand box, and the left palm should touch the underside in both rows.
'''
MODEL = '''# Brief for Codex (gpt-6.3-astra): model the {title} in headless Blender

You are the 3D modeller. Build one game-ready mesh per mark at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.
{legacy}

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, vanilla guns in the game's own shading. Match level of detail, crisp bevels and clear value contrast.
{refs}

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, soldier's left is +X.
{map}
{shape}
- {width} Pistol grip and trigger at the origin exactly like the Division Rifle MK-1.
Write one script with one parameter table per mark, so the marks share parts and painting. Get {first} right first.

''' + RULES + '''
## Deliverables (all under `art/xo_weapons_division/`; N = {marks})
- `src/{key}.py`: deterministic script that builds everything.
- `models/{stem}_mkN.fbx` (objects `{stem}_mkN` and `{stem}_mkN_mag`, one material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets, textures).
- `textures/{stem}_mkN_d.png` 1024x1024, non-overlapping UVs, baked AO plus painted colours and wear per STYLE.txt; for MK-3 also `textures/{stem}_mk3_e.png` (black except the lights).
- `renders/{key}_views.png` (each mark: side, top, front three-quarter), `renders/{key}_vs_ref.png` (each mark: icon above, side view below, same scale), the grip sheets.

## Budget and rules
- **Hard limit 6,500 tris per mark, magazine included.** Aim for 5,000-6,200. Spend them on the silhouette (barrel, brake, plates, belt), paint small details. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments, small ones at least 10.
- Learned on the last guns, do it right at once: steel clearly lighter than polymer (polymer near black); upward-facing steel about 25 % darker, because the game's top light burns it out; diffuse under a light is dark blue and the emission is saturated ice-blue, not white; crisp edge highlights; no big empty panels.
- No lettering or logos. **Look at your renders after every build**, compare with the vanilla sheet and the icon. Iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `{stem}*` (and never `division_rifle_mk1*`), scratch in `art/xo_weapons_division/tmp/{key}/` (set TEMP and TMP there if Blender's temp files are blocked). Other jobs run next to you: do not touch their files, `icons/`, `refs/`, `tools/`, `reference/`, `mods/` or `unity/`.

## Final message (at most 200 words)
Tris per object and mark, dimensions, the tool's hand-box counts, what each iteration fixed, honest remaining gaps, file paths.
'''
REVIEW = '''# Codex review pass: {title} (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/{key}.py`, original brief `art/xo_weapons_division/briefs/{key}_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, the finished Division Rifle MK-1, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/{key}_v2.py` producing `models/{stem}_mkN_v2.{{fbx,blend,json}}`, `textures/{stem}_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/{key}_v2_views.png`, `renders/{key}_v2_vs_ref.png`, `renders/{key}_v2_before_after.png` (same camera and scale) and `review_{key}_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `{stem}*v2*` (never `division_rifle_mk1*`) and the review file, scratch in `art/xo_weapons_division/tmp/{key}/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: {notes}

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
'''
NOTES = dict(
 division_rifle_b="Hands, sockets and hold are right in the engine: do not move them. The shapes are right too; this pass is mostly surface. (1) MK-3 is a light slate blue; the icon is near-black gunmetal with only a hint of blue. Darken body, plates, sight and magazine clearly, keep thin light edges so the parts still separate. (2) MK-3 lights are saturated cyan; the family colour (finished MK-3 minigun, attached last) is a paler ice-blue, about 120,190,255, with a slightly lighter centre. They must not turn turquoise or white. (3) Brass on MK-2 is a flat bright yellow that jumps out in the engine: use the darker ochre-brass of the icon, with a dark lower half, worn edges and a seam line. (4) The seam between front plate and handguard and the split barrel of MK-3 read soft: deepen the dark slots. (5) The block sight of MK-3 is a plain brick: add a bevel step and a top cap line as in the icon. (6) The magazine foot of MK-2 is thinner than in the icon.",
 division_heavy="The posed picture attached is the Division Rifle MK-2/MK-3 in the same engine and shading (the machinegun uses the same hold); its hands are right, keep all sockets and the hand space. (1) The folded bipod hardly reads: in the icon it is a clear tube with a hinge and round feet. Within the hand limits give it two visible round legs with a hinge block at the rear and chunky feet that end in front of the hand (Y beyond -0.39), where they may hang lower, down to Z +0.020. (2) MK-1 and MK-2 receivers are a light bluish grey; the icon is a neutral, darker, slightly warm gunmetal. Match the finished Division Rifle. (3) MK-3 is a mid slate blue; the icon is near-black gunmetal with a hint of blue and thin light edges. (4) MK-3 lights: ice-blue about 120,190,255 with a slightly lighter centre, like the finished MK-3 minigun (attached last), not saturated cyan. (5) MK-2 brass: darker ochre with worn edges, not flat yellow. (6) The long flat top cover is the face the battle camera sees most: add a feed-cover hinge, a latch and a panel step, paint it about 20 % darker. (7) The ammo box sides seen from the front are plain: add a latch or strap so the box reads as big and heavy.")
if __name__ == '__main__':
    for k, d in ITEMS.items():
        (B / f'{k}_model.md').write_text(MODEL.format(key=k, **d), encoding='utf-8')
        if NOTES[k]: (B / f'{k}_review.md').write_text(REVIEW.format(key=k, notes=NOTES[k], **d), encoding='utf-8')
