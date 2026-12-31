# Codex review pass: Division Rifle MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/division_rifle_b.py`, original brief `art/xo_weapons_division/briefs/division_rifle_b_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, the finished Division Rifle MK-1, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/division_rifle_b_v2.py` producing `models/division_rifle_mkN_v2.{fbx,blend,json}`, `textures/division_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/division_rifle_b_v2_views.png`, `renders/division_rifle_b_v2_vs_ref.png`, `renders/division_rifle_b_v2_before_after.png` (same camera and scale) and `review_division_rifle_b_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `division_rifle*v2*` (never `division_rifle_mk1*`) and the review file, scratch in `art/xo_weapons_division/tmp/division_rifle_b/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: Hands, sockets and hold are right in the engine: do not move them. The shapes are right too; this pass is mostly surface. (1) MK-3 is a light slate blue; the icon is near-black gunmetal with only a hint of blue. Darken body, plates, sight and magazine clearly, keep thin light edges so the parts still separate. (2) MK-3 lights are saturated cyan; the family colour (finished MK-3 minigun, attached last) is a paler ice-blue, about 120,190,255, with a slightly lighter centre. They must not turn turquoise or white. (3) Brass on MK-2 is a flat bright yellow that jumps out in the engine: use the darker ochre-brass of the icon, with a dark lower half, worn edges and a seam line. (4) The seam between front plate and handguard and the split barrel of MK-3 read soft: deepen the dark slots. (5) The block sight of MK-3 is a plain brick: add a bevel step and a top cap line as in the icon. (6) The magazine foot of MK-2 is thinner than in the icon.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
