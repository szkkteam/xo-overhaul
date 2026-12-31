# Codex review pass: Division Machinegun MK-1, MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/division_heavy.py`, original brief `art/xo_weapons_division/briefs/division_heavy_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, the finished Division Rifle MK-1, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/division_heavy_v2.py` producing `models/division_heavy_mkN_v2.{fbx,blend,json}`, `textures/division_heavy_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/division_heavy_v2_views.png`, `renders/division_heavy_v2_vs_ref.png`, `renders/division_heavy_v2_before_after.png` (same camera and scale) and `review_division_heavy_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `division_heavy*v2*` (never `division_rifle_mk1*`) and the review file, scratch in `art/xo_weapons_division/tmp/division_heavy/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: The posed picture attached is the Division Rifle MK-2/MK-3 in the same engine and shading (the machinegun uses the same hold); its hands are right, keep all sockets and the hand space. (1) The folded bipod hardly reads: in the icon it is a clear tube with a hinge and round feet. Within the hand limits give it two visible round legs with a hinge block at the rear and chunky feet that end in front of the hand (Y beyond -0.39), where they may hang lower, down to Z +0.020. (2) MK-1 and MK-2 receivers are a light bluish grey; the icon is a neutral, darker, slightly warm gunmetal. Match the finished Division Rifle. (3) MK-3 is a mid slate blue; the icon is near-black gunmetal with a hint of blue and thin light edges. (4) MK-3 lights: ice-blue about 120,190,255 with a slightly lighter centre, like the finished MK-3 minigun (attached last), not saturated cyan. (5) MK-2 brass: darker ochre with worn edges, not flat yellow. (6) The long flat top cover is the face the battle camera sees most: add a feed-cover hinge, a latch and a panel step, paint it about 20 % darker. (7) The ammo box sides seen from the front are plain: add a latch or strap so the box reads as big and heavy.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
