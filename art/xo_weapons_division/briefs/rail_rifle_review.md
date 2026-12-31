# Codex review pass: Rail Rifle MK-1, MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/rail_rifle.py`, original brief `art/xo_weapons_division/briefs/rail_rifle_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, our finished guns on a soldier, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/rail_rifle_v2.py` producing `models/rail_rifle_mkN_v2.{fbx,blend,json}`, `textures/rail_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/rail_rifle_v2_views.png`, `renders/rail_rifle_v2_vs_ref.png`, `renders/rail_rifle_v2_before_after.png` (same camera and scale) and `review_rail_rifle_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `rail_rifle*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/rail_rifle/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: - In the engine the steel clamps and the cheek plate sink to the same mid grey as the graphite; in the icon they stand out clearly. Make the graphite and polymer about 25 % darker and the steel sides about 15 % lighter with a crisp light edge. The upward-facing steel keeps its present value.
- The hot rail is one flat white area. Keep the core white-hot, add the warm-grey rim (about 1.5 mm at top and bottom), a faint seam every 60-70 mm in the emission map, and a slightly darker tip facet, so it has form. Also give the beam faces next to it a thin painted warm light spill in the DIFFUSE only, not in the emission map.
- The rail changes its height by a visible step where it enters the receiver slot. The icon shows one straight line; align core and rim.
- From above (the game camera looks down at 45 to 60 degrees) the receiver and the upper beam of MK-1 are plain bars: add a sunk centre groove, two cross seams, bolts, and edge highlights there, painted or as shallow bevels.
- Foregrip slots are half hidden below the lower beam; move them down so all are whole.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
