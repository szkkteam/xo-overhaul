# Codex review pass: AntiMatter Heavy MK-1, MK-2, MK-3 and MK-4 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Under review: `art/xo_weapons_division/src/antimatter_heavy.py`, original brief `art/xo_weapons_division/briefs/antimatter_heavy_model.md` (its shape, hand and budget rules still hold, **6,500 tris per mark is a hard limit**).
Attached in order: views, comparison with the icons, posed renders on a soldier in the game engine, the vanilla quality target, our finished guns on a soldier, the icons.

1. **Look** and write a critique against vanilla Xenonauts 2 and the icons: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all marks: `src/antimatter_heavy_v2.py` producing `models/antimatter_heavy_mkN_v2.{fbx,blend,json}`, `textures/antimatter_heavy_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/antimatter_heavy_v2_views.png`, `renders/antimatter_heavy_v2_vs_ref.png`, `renders/antimatter_heavy_v2_before_after.png` (same camera and scale) and `review_antimatter_heavy_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `antimatter_heavy*v2*` (never `division_rifle_mk1*`) and the review file, scratch in `art/xo_weapons_division/tmp/antimatter_heavy/`. Other jobs run next to you: leave their files, `refs/`, `icons/`, `mods/` and `unity/` alone.

What the engineer saw: - Colours, grip, receiver and hands are right in the engine; keep them. Clean, near-black, menacing. Do not make anything lighter overall.
- **A class heavier than the AntiMatter Rifle:** from the battle camera the heavies look like the rifle with a handle. MK-1 most of all: tube 25 % thicker, second feed pipe, four massive clamps, broader muzzle ring. MK-2 to MK-4: broader muzzle block (up to 0.084), stepped casing shoulder in front of the core, ammunition cell clearly wider and deeper as in the icon (about 0.080 long in Y inside Y -0.182 to -0.090, 0.090 across the gun).
- **Carry handle** reads as a floating black dash on the bone plates. Give it two solid feet that grow out of the casing, a thicker grip bar with ribs and a narrow worn lead edge on top.
- **Core:** the octagonal cage disappears between dark parts. Let it stand 6-8 mm proud of casing and receiver on all sides, with one worn lighter lead edge around both outer faces.
- **MK-4:** its slit is the weakest light of the four at battle distance. Lit edges 10 mm wide on the sides, the top slit 25 % larger, same 10 mm edges.
- **Light tone:** emission 156,147,190 over the bands, inner line 204,197,230 (a little greyer than now), diffuse under every light stays 9,8,13.
- MK-3 and MK-4 plates: vary them a little (one chipped corner, one replaced darker plate), so that they do not look stamped.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
