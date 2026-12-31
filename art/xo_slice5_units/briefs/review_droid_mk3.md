# Codex look-and-improve pass (gpt-6.3-astra): Combat droid MK3 (player), body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice5_units/`.

**What it is:** a captured Andron body on our side, third model. It must look clearly different from our white MK1/MK2 and from every enemy.
The body is a vanilla model; only its maps are ours. No geometry changes. In a battle it is about 80 px tall.

**Attached:** the current sheet `renders/review/droid_mk3_v1.png` (battle camera beside its peers, true size by day and night, four sides, close-ups).

**Editor:** `src/build_droid_mk3.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla map by colour class, by UV island and by 3D body position (`Atlas('andron3')`: bind pose, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: xo_droid_mk3_clr.png and xo_droid_mk3_em.png.
**Look:** `python art/xo_slice5_units/src/shots.py droid_mk3 --out droid_mk3_v2` -> `renders/review/droid_mk3_v2.png` (one to three minutes; six other jobs like yours run at the same time). Its colours match the game.

**Colours and points to work on:** Fixed: graphite and dark blue-grey plates, white ONLY on the head and the left shoulder, orange stripes, the same round badge, cyan lights. Improve: value steps between graphite plates (now a little flat), stripe placement, clean panel lines, light wear.

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Whites must not burn out in the battle view. Edit ONLY `src/build_droid_mk3.py` and its own textures: `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` and the other units' files belong to others. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size, colour balance, material quality, seams and bleeding, detail up close.
2. Improve `src/build_droid_mk3.py` (keep it one deterministic script), rebuild, render as `droid_mk3_v2`, look again and fix regressions; at most four rounds. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice5_units/tmp`.
