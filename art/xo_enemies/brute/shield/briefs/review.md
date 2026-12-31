# Codex review pass: the Brute's energy shield (one look-and-improve round)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md` and the original brief `art/xo_enemies/brute/shield/briefs/model.md` (its look, hard constraints, budgets and write limits all still apply).

Model under review: `src/brute_shield_v1.py`, `models/brute_shield_v1.fbx`, `textures/brute_shield_v1_*` (in `art/xo_enemies/brute/shield/`).
Attached: v1 views, v1 poses, v1 poses damaged, the Brute in game with the old shield (his real colours and armour), and a vanilla alien gun.

1. **Look** and write a critique against vanilla Xenonauts 2 and the Brute's armour: silhouette, thickness and weight (seen edge-on, from above and from behind, which is how the player sees it most), plate shapes, grip and brackets, cell depth, colours next to the navy armour and the red and cyan pistol, texture quality, the damaged state, readability at 60 px. Rank fixes by impact.
   Seen by the art engineer already, treat as must-fix: (a) the two grip brackets look like thin pipes from the front view; make them heavy armoured struts or one forearm-width cradle on the plate side, without touching the fingers or forearm; (b) edge-on the plate reads as a flat board; give the frame bulkier, overlapping segments with stepped depth (within the 0.09 m limit); (c) all cells are the same flat bright cyan; add depth: darker deep-blue rim, bright core or arcs, and keep the emission below clipping, because the game adds bloom; (d) a bit less heraldic knight's shield, more of his spiked, segmented armour in the outline.
2. **Improve once** into new files: `src/brute_shield_v2.py`, `models/brute_shield_v2.fbx|.blend|.json`, `textures/brute_shield_v2_*` (same names and suffixes as v1). Keep v1. Same three objects `shield_undamaged`, `shield_damaged`, `grip`.
3. Run `check_fit.py` for `^shield_undamaged` and `^shield_damaged`: 0 body verts, 0 pistol verts in all key poses on both bodies, and the grip count no worse than v1.
4. Write `renders/brute_shield_v2_views.png`, `_poses.png`, `_poses_damaged.png` (same cameras as v1), `renders/brute_shield_before_after.png` (v1 above, v2 below, same camera and scale) and `review_brute_shield.md` (critique, what was fixed, what is left).

Set `TEMP` and `TMP` to `art/xo_enemies/brute/shield/tmp`. Write only inside `art/xo_enemies/brute/shield/`; do not edit check_fit.py, fitlib.py, pose_render.py or src/unity. No Unity.
Final message, max 150 words: top 5 critique points, fixes made, tris before and after, checker totals, paths.
