# Codex review pass (one look-and-improve round): twin gun of the Gundrone

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md` and the original brief `art/xo_slice4_units/gun/briefs/model.md` (look, hard constraints, budgets and write limits still apply).
Under review: `gun/src/twin_gun_v1.py`, `gun/models/twin_gun_v1.fbx`, `gun/textures/twin_gun_v1_*`. Attached: v1 views, the drone sheet with v1, a vanilla alien magnetic gun.

1. **Look** and rank the weaknesses against vanilla: silhouette and thickness from the battle camera, material quality, panel tone, joint to the hull, muzzles, value contrast next to the dark brown drone. The art engineer already sees, treat as must-fix: (a) the shells have random rectangular dark patches that look like a checkerboard: replace them with deliberate panel lines, soft gradients and edge wear; (b) the barrels are nearly white at battle size and pull the eye away from the drone: bring them to a mid blue-grey (sRGB about 85-115) with light edges only; (c) red glow in the rail slots should have a darker rim and brighter core, saturated, not pink; (d) brown yoke darker (sRGB about 80, 60, 45), so that it belongs to the hull.
2. **Improve once** into new files `src/twin_gun_v2.py`, `models/twin_gun_v2.fbx|.blend|.json`, `textures/twin_gun_v2_*` (same suffixes). Keep v1. Same mesh object `twin_gun`; also export **an empty named `muzzle`** at X 0, Z of the barrel axes, Y = 1 cm in front of the muzzle faces (rotation zero, no parent).
3. Write `renders/twin_gun_v2_views.png` (same cameras as v1) and `renders/twin_gun_before_after.png` (v1 above, v2 below, same cameras, incl. the battle camera on the drone and 60 px per metre).

Write only inside `art/xo_slice4_units/gun/`; other agents change the drone textures at the same time, so do not touch them. `TEMP`/`TMP` = `art/xo_slice4_units/gun/tmp`. No Unity, nothing in `mods/`.
Final message, max 120 words: top critique points, fixes, tris before and after, muzzle position, paths.
