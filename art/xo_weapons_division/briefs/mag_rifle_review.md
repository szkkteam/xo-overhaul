# Codex review pass: MAG Rifle MK-1, MK-2, MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Models under review: `art/xo_weapons_division/src/mag_rifle.py`, original brief `art/xo_weapons_division/briefs/mag_rifle_model.md` (its shape, hand and budget rules still hold).
Attached in order: views, comparison with the design, posed renders on a soldier in the game engine, the vanilla quality target, then the **current** design pictures MK-1 to MK-3 (they gained surface detail while you were modelling; outlines are unchanged).

1. **Look** and write a critique against vanilla Xenonauts 2 and the design: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all three marks: `src/mag_rifle_v2.py` producing `models/mag_rifle_mkN_v2.{fbx,blend,json}`, `textures/mag_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/mag_rifle_v2_views.png`, `renders/mag_rifle_v2_vs_ref.png`, `renders/mag_rifle_v2_before_after.png` (same camera and scale) and `review_mag_rifle_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `mag_rifle*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/mag/`. Other jobs run next to you: leave their files, `refs/` and `icons/` alone.

What the engineer saw: Hands, sockets and hold are right in the engine: do not move them. (1) MK-2 and MK-3 still have the plain receiver plate: bring them to the current design like MK-1 (dark vent field with slanted slots, slotted top strip, rivets, ticks, teeth between the rails). (2) The design has far more contrast: soot parts near black-brown, steel clearly lighter, dark outlines in the seams. The model is an even mid-grey. (3) Under the game's top light the yoke, the rail tops and the coil flanges burn out to white: paint upward-facing steel about 25 % darker. (4) The copper is a flat orange: darker burnt copper in the grooves and at the lower half, a bright line only on the ridges. (5) Texture detail on receiver and magazine is slightly soft: give those faces more texture area.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
