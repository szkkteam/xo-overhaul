# Codex look-and-improve pass (gpt-6.3-astra): Combat droid MK4 (player), body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice5_units/`.

**What it is:** our best droid, on the same body as the enemy Andronx (black and green-teal). Friend and foe must be clear at a glance, by night too.
The body is a vanilla model; only its maps are ours. No geometry changes. In a battle it is about 80 px tall.

**Attached:** the current sheet `renders/review/droid_mk4_v1.png` (battle camera beside its peers, true size by day and night, four sides, close-ups).

**Editor:** `src/build_droid_mk4.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla map by colour class, by UV island and by 3D body position (`Atlas('androl')`: bind pose, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: xo_droid_mk4_clr.png and xo_droid_mk4_em.png.
**Look:** `python art/xo_slice5_units/src/shots.py droid_mk4 --out droid_mk4_v2` -> `renders/review/droid_mk4_v2.png` (one to three minutes; six other jobs like yours run at the same time). Its colours match the game.

**Colours and points to work on:** Fixed: white and orange, badge on both shoulders and the back, cyan lights around the shoulder glass and on the back. Improve: the back light sits hard on the badge (give it a housing like MK1), the badge glass, the abrupt orange hands, a chest light bar that reads at night, small technical details like on MK1.

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Whites must not burn out in the battle view. Edit ONLY `src/build_droid_mk4.py` and its own textures: `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` and the other units' files belong to others. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size, colour balance, material quality, seams and bleeding, detail up close.
2. Improve `src/build_droid_mk4.py` (keep it one deterministic script), rebuild, render as `droid_mk4_v2`, look again and fix regressions; at most four rounds. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice5_units/tmp`.
