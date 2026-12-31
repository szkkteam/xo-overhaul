# Codex review pass: Division Minigun (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Model under review: Division Minigun, script `art/xo_weapons_division/src/division_minigun.py`, original brief `art/xo_weapons_division/briefs/division_minigun_model.md` (its shape, hand and budget rules still hold).
Attached in order: its views, its grip sheet, its comparison with vanilla, a posed render on a soldier in the game engine, the vanilla quality target (`art/_reference/renders/vanilla_lmg_views.png`), the Division Rifle it must match, the MK-1 icon.

1. **Look** at the attached images and write a critique against vanilla Xenonauts 2: silhouette, proportions, faceting or boxiness, missing details, overlaps and hidden faces, value range, texture sharpness, resemblance to the icon, readability from the battle camera (gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**: implement the top fixes in `src/division_minigun_v2.py` producing `models/division_minigun_v2.{fbx,blend,json}`, `textures/division_minigun_v2_mk1_d.png`, `_mk2_d.png`, `_mk3_d.png`, `_mk3_e.png`. Keep the first version. Sockets `muzzle` and `left_handler` stay where they are unless the critique shows they are wrong. Rebuild headless, run `src/grip_views.py` again (0 vertices in the hand box), and look again.
3. Write `renders/division_minigun_v2_views.png`, `renders/division_minigun_v2_grip.png`, `renders/division_minigun_v2_before_after.png` (before above, after below, same camera and scale) and `review_division_minigun_v2.md` (critique, fixed, left).

Write only inside `art/xo_weapons_division/`, only `division_minigun_v2*` and the review file, scratch in `art/xo_weapons_division/tmp/minigun/`. Another job works on the other gun: leave its files alone.

Author's notes and what the engineer saw: Hands, sockets and hold are right in the engine: do not move them. (1) From the side the six barrels show as two pairs with an uneven gap; try the cluster turned by 30 degrees so it shows three even rows, and judge both from the side and from the battle camera (about 45 degrees above). Clamp rings read thin: 10-20 % chunkier. (2) In the engine the receiver, carry handle and drum merge into one dark grey: vanilla separates steel, polymer and accents more clearly. Lift the steel by about 15 %, keep polymer near black, crisper edge highlights. (3) The drum rim shows its segments from the side: more segments or a smoother rim. (4) The receiver top and back are plain compared with vanilla. (5) MK-3 lights are fine; keep them.

Final message (at most 150 words): top five critique points, fixes made, tris before and after, paths.
