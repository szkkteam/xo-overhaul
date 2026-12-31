# Codex review pass (template; rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Model under review: Division Rifle MK-1 (Codex-made, 4,483 + 202 tris, 512² diffuse) — X-Division ballistic-upgrade line: human ballistic rifle rebuilt with alien-alloy parts
- Spec / script: `art/xo_weapons_division/src/division_rifle_mk1.py` (original brief: `art/xo_weapons_division/briefs/division_rifle_model.md`)
- Current renders (attached): `art/xo_weapons_division/renders/division_rifle_mk1_views.png`, `art/xo_weapons_division/renders/compare_vanilla_vs_division.png`
- Vanilla quality reference (attached): `art/_reference/renders/vanilla_ballistic_rifle_views.png`, `art/_reference/renders/rifle_zoom.png`, `art/_reference/renders/vanilla_weapon_textures.png`; meshes in `reference/assets/mesh/` (read-only)

1. **Look** at the attached renders and write a critique against vanilla Xenonauts 2: silhouette, proportions, roughness (faceting, boxiness), missing details, part overlaps/interior faces, readability at icon size. Rank the fixes by impact.
2. **Improve once**: implement the top fixes into `art/xo_weapons_division/src/division_rifle_mk1_v2.py` producing `models/division_rifle_mk1_v2.{fbx,blend,json}` and `textures/division_rifle_mk1_v2_d.png` (new file: keep the previous version), rebuild headless with Blender 5.3 (`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python ...`), re-render, and look again.
3. Write `art/xo_weapons_division/renders/division_rifle_mk1_v2_before_after.png` (before above, after below; same camera and scale) and `art/xo_weapons_division/review_division_rifle_mk1_v2.md` (critique, what was fixed, what is left).
Write only to: `art/xo_weapons_division/` only. If Blender's temp files are blocked, set TEMP/TMP to `art/xo_weapons_division/tmp`.
Final message ≤150 words: the critique (top 5), the fixes made, tri count before and after, and the paths.

Known gaps from the author: vents are painted not modelled, alloy plates slightly brighter than vanilla's value range, the optic is tall (293 mm overall height vs vanilla ~255 mm with magazine) — check whether the scope dominates the silhouette at icon size; Unity orientation untested.
