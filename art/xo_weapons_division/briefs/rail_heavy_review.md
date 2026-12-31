# Codex review pass: Rail Machinegun MK-1, MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/rail_heavy.py`, original brief `art/xo_weapons_division/briefs/rail_heavy_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, our finished guns on a soldier, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/rail_heavy_v2.py` producing `models/rail_heavy_mkN_v2.{fbx,blend,json}`, `textures/rail_heavy_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/rail_heavy_v2_views.png`, `renders/rail_heavy_v2_vs_ref.png`, `renders/rail_heavy_v2_before_after.png` (same camera and scale) and `review_rail_heavy_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `rail_heavy*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/rail_heavy/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: - **Most important: the stock hangs like a drooping tail.** That came from a wrong height limit in the first brief; it is withdrawn. Rebuild the stock as in the icon: its top edge continues straight from the receiver, wedge underside, tall ribbed pad from Z -0.020 to +0.150. Only the length is limited: butt at Y +0.275 at most, pad at most 0.040 wide.
- Carry handle: its posts are too short, it lies on the receiver. Longer posts, top at Z +0.262, so daylight shows between bar and receiver. Its rear end stays in front of Y -0.030.
- The third lower clamp is cut to a stub by the under-rail. Move the clamp forward or let its jaw end cleanly at the rail, so it does not look like a mistake.
- Look at the finished `src/rail_rifle_v2.py` for the current look of the family (dark graphite, light steel sides, rim and seams of the hot rail) and match it.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
