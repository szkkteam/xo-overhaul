# Codex review pass: Sonic Machinegun MK-1, MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/sonic_heavy.py`, original brief `art/xo_weapons_division/briefs/sonic_heavy_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, our finished guns on a soldier, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/sonic_heavy_v2.py` producing `models/sonic_heavy_mkN_v2.{fbx,blend,json}`, `textures/sonic_heavy_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/sonic_heavy_v2_views.png`, `renders/sonic_heavy_v2_vs_ref.png`, `renders/sonic_heavy_v2_before_after.png` (same camera and scale) and `review_sonic_heavy_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `sonic_heavy*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/sonic_heavy/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: - **Most important: the stock hangs like a drooping tail.** That came from a wrong height limit in the first brief; it is withdrawn. Rebuild the stock as in the icon: its top edge continues straight from the receiver, wedge underside, tall ribbed pad from Z -0.020 to +0.150. Only the length is limited: butt at Y +0.275 at most, pad at most 0.040 wide.
- Carry handle: posts are too short. Longer posts, top at Z +0.262, daylight between bar and receiver, rear end in front of Y -0.030.
- The steel tab behind the vents is nearly white; darken it by 40 %. Housing, head and resonator are lighter than in the icon: olive about 12 % and gunmetal about 18 % darker.
- MK-3 has lost the depth of the icon under the resonator; its under-rail may be 10 mm deeper towards the front, outside the hand space.
- Look at the finished `src/sonic_rifle_v2.py` for the current look of the family (lip plate with panel and grooves, amber strip in a black frame, dull olive frame) and match it.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
