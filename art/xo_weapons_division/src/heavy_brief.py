"""Writes the model and review briefs for the Division minigun and cannon (one text, two items). python heavy_brief.py"""
from pathlib import Path
B = Path(__file__).resolve().parents[1] / 'briefs'
ITEMS = dict(
 minigun=dict(title='Division Minigun', budget='6,000-9,000 tris (vanilla `human_accelerated_lmg` has 9,601)',
  shape='''- **Six rotary barrels** around a hub, held by two clamp rings, each barrel a real cylinder with a dark open bore. Barrel axis at Z +0.120, barrel circle about 0.050 radius overall 0.060 (vanilla-size clearance over the left hand). The cluster is the front 35 % of the gun. This is the feature a player must see from the battle camera: make it chunky, with clear gaps between barrels.
- **Alloy shroud** behind the barrels: the same three slanted alien-alloy plates with a dark slot each as on the Division rifle, on a rounded octagonal body, with the thin ochre collar at its rear end.
- **Carry handle** on top of the shroud, a trapezoid loop with a visible opening. Highest point of the gun: at most Z +0.235.
- **Under-rail foregrip** below the shroud (the dark ribbed strip in the icon): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this.
- **Drum magazine** below the receiver, axis across the gun (X), radius 0.072, width 0.085, centre near Y -0.105, Z -0.030: it must stay between the trigger guard and the left hand (Y -0.180 to -0.030). A short **belt chute with visible brass rounds** climbs from the drum to the receiver on the right side, as in the icon. The drum and chute are the separate `_mag` object.
- **Receiver** with the inset side panel and small ochre marks; short stock with a slim neck and a triangular plate, as in the icon.''',
  size='total length 1.02 m: muzzle at Y -0.68, butt at Y +0.34', muzzle='(0, -0.68, 0.120) (centre of the barrel circle)',
  mk2='brass-ochre barrel clamp rings, shroud end collars and drum ring (see icon MK-2)', mk3='gunmetal turns blue-black, plates dark blue-black, small ice-blue lights in the three plate slots, on the clamp rings and on the drum face (see icon MK-3)'),
 cannon=dict(title='Division Cannon', budget='5,000-7,500 tris (vanilla `human_accelerated_lmg` has 9,601)',
  shape='''- **A shoulder-fired autocannon**: one long, thick barrel (outer radius about 0.020) with a stepped or fluted section, and a **large two-chamber slotted muzzle brake** (radius about 0.036, length about 0.15, real openings or deep recesses). It must read as a cannon beside the rifle: bigger bore (0.022-0.026 dark opening), fatter brake, heavier receiver.
- **Alloy handguard**: the same three slanted alien-alloy plates with a dark slot each as on the Division rifle, with the thin ochre collar at its rear end. Barrel axis at Z +0.110.
- **Under-rail foregrip** below the handguard (the dark ribbed strip in the icon): 0.050-0.060 wide, underside flat at Z +0.050 from Y -0.18 to Y -0.39. The left hand holds this.
- **Box magazine**, squat and wide for big shells: Y -0.170 to -0.050, down to about Z -0.085, 0.065 wide, with stamped ribs and a base plate. Separate `_mag` object.
- **Deep slab receiver** with an ejection port showing one large shell, inset side panel, small ochre mark, bolts; a low rear sight block on top. Highest point: at most Z +0.200.
- **Heavy skeleton stock** with the triangular plate and thick rubber butt pad, as in the icon.''',
  size='total length 1.12 m: muzzle at Y -0.78, butt at Y +0.34', muzzle='(0, -0.78, 0.110)',
  mk2='brass-ochre brake rings, handguard end collars, magazine base plate and under-rail edge (see icon MK-2)', mk3='gunmetal turns blue-black, plates dark blue-black, small ice-blue lights in the three plate slots, on the receiver panel and on the magazine side (see icon MK-3)'))
MODEL = '''# Brief for Codex (gpt-6.3-astra): model the {title} in headless Blender

You are the 3D modeller. Build one game-ready model of the **{title}** at **Xenonauts 2 vanilla quality**. It is shared by MK-1, MK-2 and MK-3, which differ only by texture. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.

## References (attached, in this order)
1. `art/_reference/renders/vanilla_lmg_views.png`: **quality target**, three vanilla machine guns in the game's own shading. Match this level of detail, chunky readable shapes, crisp bevels and value range (mid-grey gunmetal with near-black polymer, never a uniformly dark gun).
2. `art/xo_weapons_division/renders/compare_vanilla_vs_division_v2.png`: our finished, user-approved **Division Rifle**. The new gun belongs to this family: same alloy plates, same panel language, same ochre accents. Its script `art/xo_weapons_division/src/division_rifle_mk1_v2.py` is proven; reuse its approach (hull tables, UV packing, painted bake) by copying what you need into your own script.
3. to 5. the item's icons MK-1, MK-2, MK-3 (muzzle left): `art/xo_weapons_division/icons/xo_division_{k}_mk1.png`, `_mk2.png`, `_mk3.png`. **The model must be recognisable as the MK-1 icon.** Keep its layout and proportions, except where the hand measurements below require otherwise.

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip** (top of the grip, where the palm holds it), metres. Soldier's left is +X.
- Size: {size}.
{shape}
- **Pistol grip** at the origin like the Division rifle: same position, angle and size, trigger and guard included.

## Hands (measured on a vanilla soldier; not negotiable)
- Keep the space of the left hand empty: |X| < 0.06, Y -0.38 to -0.19, Z -0.05 to +0.047. Nothing may hang there.
- Sockets as empties in the FBX, named exactly `muzzle` at {muzzle} and `left_handler` at (0, -0.285, 0.050), both unrotated.
- Butt pad centre near Z +0.055, at the end given above, so it meets the shoulder.
- Check with the fixed tool (do not edit it) and **look at the sheet**:
  `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <fbx> --tex <diffuse> --out art/xo_weapons_division/renders/division_{k}_grip.png`
  It must print 0 vertices in the left-hand box. The left palm should touch the foregrip in both rows.

## Deliverables (all under `art/xo_weapons_division/`)
- `src/division_{k}.py`: deterministic script that builds everything from scratch.
- `models/division_{k}.fbx` (objects `division_{k}` and `division_{k}_mag`, one shared material, triangulated, weighted normals), `.blend`, `.json` (tris per object, dimensions, sockets in Blender and Unity axes, textures).
- Textures 1024x1024 on one non-overlapping UV layout, baked AO plus painted colours and wear per STYLE.txt:
  - `textures/division_{k}_mk1_d.png`
  - `textures/division_{k}_mk2_d.png`: {mk2}
  - `textures/division_{k}_mk3_d.png` and `textures/division_{k}_mk3_e.png` (emission: black except the lights): {mk3}
- `renders/division_{k}_views.png`: side (muzzle left), top, front three-quarter, for MK-1, plus one three-quarter each of MK-2 and MK-3.
- `renders/division_{k}_vs_vanilla.png`: vanilla `reference/assets/mesh/accelerated_lmg.obj` and yours, same scale and camera.
- `renders/division_{k}_grip.png` from the tool above.

## Budget and rules
- {budget}. No n-gons, no hidden interior faces, merged vertices. Cylinders at least 16 segments (barrels of a cluster at least 10). One or two bevel segments on hard edges with weighted normals.
- No text or logos copied from real weapons. No glowing parts on MK-1 and MK-2.
- **Look at your renders after every build** and compare them with the vanilla sheet and the icon. Iterate at least 3 times; fix whatever looks rough, boxy, out of proportion or unlike X2.
- Write only inside `art/xo_weapons_division/`, only files named `division_{k}*`, scratch in `art/xo_weapons_division/tmp/{k}/` (set TEMP and TMP there if Blender's temp files are blocked). Another job is building the other gun next to you: do not touch its files, `tools/`, `reference/` or `unity/`.

## Final message (at most 200 words)
Tris per object, dimensions, the tool's hand-box count, what each iteration fixed, honest remaining gaps, file paths.
'''
REVIEW = '''# Codex review pass: {title} (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Model under review: {title}, script `art/xo_weapons_division/src/division_{k}.py`, original brief `art/xo_weapons_division/briefs/division_{k}_model.md` (its shape, hand and budget rules still hold).
Attached in order: its views, its grip sheet, its comparison with vanilla, a posed render on a soldier in the game engine, the vanilla quality target (`art/_reference/renders/vanilla_lmg_views.png`), the Division Rifle it must match, the MK-1 icon.

1. **Look** at the attached images and write a critique against vanilla Xenonauts 2: silhouette, proportions, faceting or boxiness, missing details, overlaps and hidden faces, value range, texture sharpness, resemblance to the icon, readability from the battle camera (gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**: implement the top fixes in `src/division_{k}_v2.py` producing `models/division_{k}_v2.{{fbx,blend,json}}`, `textures/division_{k}_v2_mk1_d.png`, `_mk2_d.png`, `_mk3_d.png`, `_mk3_e.png`. Keep the first version. Sockets `muzzle` and `left_handler` stay where they are unless the critique shows they are wrong. Rebuild headless, run `src/grip_views.py` again (0 vertices in the hand box), and look again.
3. Write `renders/division_{k}_v2_views.png`, `renders/division_{k}_v2_grip.png`, `renders/division_{k}_v2_before_after.png` (before above, after below, same camera and scale) and `review_division_{k}_v2.md` (critique, fixed, left).

Write only inside `art/xo_weapons_division/`, only `division_{k}_v2*` and the review file, scratch in `art/xo_weapons_division/tmp/{k}/`. Another job works on the other gun: leave its files alone.

Author's notes and what the engineer saw: {notes}

Final message (at most 150 words): top five critique points, fixes made, tris before and after, paths.
'''
NOTES = dict(
 minigun="Hands, sockets and hold are right in the engine: do not move them. (1) From the side the six barrels show as two pairs with an uneven gap; try the cluster turned by 30 degrees so it shows three even rows, and judge both from the side and from the battle camera (about 45 degrees above). Clamp rings read thin: 10-20 % chunkier. (2) In the engine the receiver, carry handle and drum merge into one dark grey: vanilla separates steel, polymer and accents more clearly. Lift the steel by about 15 %, keep polymer near black, crisper edge highlights. (3) The drum rim shows its segments from the side: more segments or a smoother rim. (4) The receiver top and back are plain compared with vanilla. (5) MK-3 lights are fine; keep them.",
 cannon="Hands, sockets and hold are right in the engine: do not move them. (1) At battle camera size it reads as a second rifle: the muzzle brake and barrel should be clearly fatter (brake radius about 0.042, barrel about 0.024) and the receiver a little deeper, so it says cannon. (2) The brake is a plain can: give it angled baffles, a collar and a bigger dark bore. (3) Large flat areas on the receiver side and the magazine: break them up with panel steps, as vanilla does. (4) Steel and polymer sit close in value in the engine: lift steel by about 15 %, keep polymer near black, crisper edge highlights. (5) The MK-2 brass on the collars is good; keep the MK-3 lights.")
if __name__ == '__main__':
    for k, d in ITEMS.items():
        (B / f'division_{k}_model.md').write_text(MODEL.format(k=k, **d), encoding='utf-8')
        if NOTES[k]: (B / f'division_{k}_review.md').write_text(REVIEW.format(k=k, notes=NOTES[k], **d), encoding='utf-8')
