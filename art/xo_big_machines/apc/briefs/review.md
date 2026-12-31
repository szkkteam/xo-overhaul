# Codex look-and-improve pass (gpt-6.3-astra): Mastiff troop carrier, paint and small details

You are the reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md`, `art/xo_big_machines/BRIEF.md` (shared rules, APC section) and `art/xo_big_machines/PALETTE.txt`. Work only inside `art/xo_big_machines/apc/` (paths below are relative to it).

**What it is:** our own armoured troop carrier: long low wedge, four big sunken wheels, turret with a main gun and a rotary gun, ramp with hatch at the rear, side door. 3 x 3 tiles, mostly seen from the battle camera (`game.png`).
**The user has approved the shape.** `approved_v1/` is the approved copy: never write there. No redesign: silhouette, proportions, turret, wheels, interior, moving parts, pivots and part names stay. You refine paint and small surface details of the same vehicle. A change that looks worse beside the "before" pictures is dropped.
**Attached:** the present state (`renders/review/before_*.png`: three-quarter left and right, rear, battle camera beside vanilla soldiers and a M.A.R.S., interior).
**Editors:** `src/paint.py` (numpy; paints the 2048 atlas by 3D position, material and part; about 2 minutes) is the main one. `src/build_apc.py` (geometry) only for small raised or cut details; stay below 20,500 triangles (`src/rig.py` prints the number).
**Look** (from the repo root, sh = Git Bash):
- paint only: `python art/xo_big_machines/apc/src/paint.py`, then `sh art/xo_big_machines/apc/src/bl.sh stage.py <absolute path of apc>/tmp/look_codex q,ql,qb,game,inside 900` (about 1 minute)
- after a geometry change first: `sh art/xo_big_machines/apc/src/bl.sh atlas.py` (new UVs and occlusion, about 6 minutes; use it at most twice)

Known weak points: the large side and nose surfaces are still plain (panel lines, a few stencilled service marks, better graded grime); the mud on the ram edge and lower hull is blurry; the light armour plates look pale and flat; tyres and hub discs need more separation; the cabin should glow warm and inviting when the ramp is open; everything must stay calm from the battle camera, big shapes first.

**Rules:** follow PALETTE.txt; median of the olive stays near 62 67 42 (the family value of the mech URSA). No real or film logos, names or insignia: only the orange X roundel, "12", "XC-12", "MASTIFF", "XO" and neutral service marks. No downloaded or generated pictures. Keep file names, sizes, the metallic/smoothness layout and the emission map. Never touch the game install, `reference/`, `mods/`, `unity/` or the `mech/` folder, and never start Unity. Never stop programs you did not start.

**Task**
1. Look at the pictures and rank the weaknesses.
2. Improve the scripts (deterministic), rebuild, render into `tmp/look_codex`, compare with the "before" pictures, fix regressions; at most four rounds.
3. Final message, at most 120 words: critique, what you changed, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_big_machines/apc/tmp`.
