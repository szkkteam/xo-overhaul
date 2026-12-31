# Codex look-and-improve pass (gpt-6.3-astra): Gundrone, body textures

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice4_units/`.

**What it is:** a dark, armed version of the white alien heavy cyberdrone: dark brown armour, deep red panels, red glow, with a twin gun under its chin. It must read as a different, more dangerous machine than the white cyberdrone with green lights, by day and by night.
The body is a vanilla model; only its maps are ours (vanilla material(s): cyberdrone_upper_heavy, cyberdrone_lower_heavy, cyberdrone_organic, cyberdrone_lower_emis, cyberdrone_engine_fx). No geometry changes.

**Attached:** the current review sheet `renders/gundrone_v1.png` (battle camera next to the vanilla units, true size, night light, poses, close-ups).

**Editor:** `src/build_gundrone.py` (numpy/Pillow, tools in `src/paint.py`). It paints the vanilla maps by colour class, by UV island and by 3D body position (`tmp/pos_*.npz`: Unity axes, y up, z front, metres), so paint runs cleanly over UV seams. It writes `textures/`: the xo_gundrone_*.png files.
**Look:** `python art/xo_slice4_units/src/shots.py gundrone --out gundrone_v2` -> `renders/gundrone_v2.png` (one to three minutes; other Blender jobs may run at the same time).

**Rules:** keep the UV layout, the vanilla alpha channel and 2048 px. Keep vanilla's shading, folds and bevel lines; paint over them, never generate an atlas with an image tool. No readable text. Do not edit `src/render.py`, `src/shots.py`, `src/geo.py`, `src/posmap.py`, `src/paint.py` or the other units' files. Never touch the game install, `reference/`, `mods/` or `unity/`.

**Task**
1. Look, then rank the weaknesses: recognition at true size by day and by night, colour balance, material quality, seams and bleeding, detail quality up close. The art engineer already sees: brown and red are close in value: red panels need clear shapes and cleaner borders; the mottling looks like rust, the aliens build smooth, well-kept shells; the whole drone may sink into dark ground, so keep lit bevel edges and strong red glow. The vanilla emission tint is green (0.54, 0.86, 0.29) and cannot be changed, so glow stays red to orange-red; no white or blue. Do not touch the gun.
2. Improve `src/build_gundrone.py` (keep it one deterministic script), rebuild, render as `gundrone_v2`, look again and fix regressions; at most four rounds. The approved colours stay. Bold and simple beats busy.
3. Final message, max 120 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice4_units/tmp`.
