# Codex look-and-improve pass (gpt-6.3-astra): Praetor, body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice4_units/`.

**What it is:** the boss Brute of the alien crews: heavy commander in ivory lacquer, black under-armour and gold. He stands between dozens of navy Brute Elites and red Chieftains and must be recognised as *the* boss at once, at battle-camera size (about 90 px tall) by day and by night.
The body is a vanilla model; only its maps are ours (vanilla material(s): brute_armoured). No geometry changes.

**Attached:** the current review sheet `renders/praetor_v1.png` (battle camera next to the vanilla units, true size, night light, poses, close-ups).

**Editor:** `src/build_praetor.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla maps by colour class, by UV island and by 3D body position (`tmp/pos_*.npz`: Unity axes, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: xo_praetor_clr.png and xo_praetor_em.png.
**Look:** `python art/xo_slice4_units/src/shots.py praetor --out praetor_v2` -> `renders/praetor_v2.png` (one to three minutes; other Blender jobs may run at the same time).

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Do not edit `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` or the other units' files. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size by day and by night, colour balance, material quality, seams and bleeding, detail quality up close. The art engineer already sees: gold reads as brown in shadow and as thin worms on black parts; the back chevrons are plain; the shoulders need one bold, simple sign of rank that is visible from above; the skin and the crimson crest must stay a natural lizard; ivory must not look like dirty plaster (smooth lacquer, clean value steps, few scratches at the edges).
2. Improve `src/build_praetor.py` (keep it one deterministic script), rebuild, render as `praetor_v2`, look again and fix regressions; at most four rounds. The approved colours stay. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice4_units/tmp`.
