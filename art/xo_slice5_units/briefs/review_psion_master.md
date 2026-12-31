# Codex look-and-improve pass (gpt-6.3-astra): Psion Master (enemy), body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice5_units/`.

**What it is:** the oldest and most dangerous Psyon: a mind controller in old white power armour with deep violet panels. He must look older and more dangerous than the red Praetorian, never cleaner.
The body is a vanilla model; only its maps are ours. No geometry changes. In a battle it is about 80 px tall.

**Attached:** the current sheet `renders/review/psion_master_v1.png` (battle camera beside its peers, true size by day and night, four sides, close-ups).

**Editor:** `src/build_psion_master.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla map by colour class, by UV island and by 3D body position (`Atlas('psyp')`: bind pose, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: xo_psion_master_suit_clr.png and xo_psion_master_body_clr.png.
**Look:** `python art/xo_slice5_units/src/shots.py psion_master --out psion_master_v2` -> `renders/review/psion_master_v2.png` (one to three minutes; six other jobs like yours run at the same time). Its colours match the game.

**Colours and points to work on:** Fixed: worn white armour, dark deep violet (not neon), bone-white head.  The violet is still a little too bright and even in the sun, and the back of the head burns out. The materials cannot glow. Improve: age and menace (scratches and grime that follow the plates, not random noise), edge shading of the violet like the vanilla Leader, eyes and mouth of the head, one bold sign of rank visible from above.

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Whites must not burn out in the battle view. Edit ONLY `src/build_psion_master.py` and its own textures: `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` and the other units' files belong to others. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size, colour balance, material quality, seams and bleeding, detail up close.
2. Improve `src/build_psion_master.py` (keep it one deterministic script), rebuild, render as `psion_master_v2`, look again and fix regressions; at most four rounds. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice5_units/tmp`.
