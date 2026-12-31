# Codex review pass: Sonic Rifle MK-1, MK-2 and MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/sonic_rifle.py`, original brief `art/xo_weapons_division/briefs/sonic_rifle_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, our finished guns on a soldier, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/sonic_rifle_v2.py` producing `models/sonic_rifle_mkN_v2.{fbx,blend,json}`, `textures/sonic_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/sonic_rifle_v2_views.png`, `renders/sonic_rifle_v2_vs_ref.png`, `renders/sonic_rifle_v2_before_after.png` (same camera and scale) and `review_sonic_rifle_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `sonic_rifle*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/sonic_rifle/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: - From above the upper steel lip is a blank, almost white square in the engine. Darken upward-facing steel by about 35 %, and give the lip plate a sunk panel, two slanted grooves and four bolts. The same for the small steel tab behind the vents, which is nearly white.
- The olive frame round the honeycomb is a bright yellow outline. In the icon it is a thin, dull olive edge with a dark inner line. Tone it down.
- The amber strip looks dull orange-brown in the engine. Make the emission core brighter (about 255,150,45) with a darker amber rim, and a black sunk frame around it.
- The side plates of head and resonator are one flat grey. Give them the vertical gradient of the icon (lighter top third, darker below), soot around the front lips, worn edges, and darker resonator grooves with a light lower edge.
- The vents behind the housing and the grooves of the resonator read well; keep them. The housing keeps its two olive values, but the lower half may be 10 % darker, as in the icon.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
