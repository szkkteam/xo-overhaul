# Codex look-and-improve pass (gpt-6.3-astra): Combat droid, body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice4_units/`.

**What it is:** the player's own combat robot, a captured alien Andron rebuilt by the Xenonauts: white shells, blue-grey frame, orange marks, cyan visor. The player must never confuse him with an enemy Andron (green, aqua, navy or red) at battle-camera size (about 80 px tall), by day or by night.
The body is a vanilla model; only its maps are ours (vanilla material(s): andron_warrior_red). No geometry changes.

**Attached:** the current review sheet `renders/droid_v1.png` (battle camera next to the vanilla units, true size, night light, poses, close-ups).

**Editor:** `src/build_droid.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla maps by colour class, by UV island and by 3D body position (`tmp/pos_*.npz`: Unity axes, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: xo_droid_clr.png and xo_droid_em.png.
**Look:** `python art/xo_slice4_units/src/shots.py droid --out droid_v2` -> `renders/droid_v2.png` (one to three minutes; other Blender jobs may run at the same time).

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Do not edit `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` or the other units' files. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size by day and by night, colour balance, material quality, seams and bleeding, detail quality up close. The art engineer already sees: the shoulder roundels are cut by the dark lens under them, move or resize them; legs and arms are one flat blue, give them panel breaks, lighter edges and small functional marks; the collar has an abrupt blue patch at the front; he should look like human military engineering (hazard ticks, access panels, unit bars) but with no readable lettering.
2. Improve `src/build_droid.py` (keep it one deterministic script), rebuild, render as `droid_v2`, look again and fix regressions; at most four rounds. The approved colours stay. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice4_units/tmp`.
