# Codex look-and-improve pass (gpt-6.3-astra): mass guns, texture maps

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice5_units/guns/` (paths below are relative to it).

**What it is:** the alien Mass rifle and Mass LMG: the vanilla Fusion guns (white, green light) painted as heavy dark steel, light steel clamps bolted over the barrel, warm white light. Icons: top row of tmp/icons.png. Vanilla meshes, only the maps are ours. In a battle such a gun is about 40 px long.
**Attached:** `renders/review/mass_v1.png` (vanilla peer beside ours: both sides, battle angle, true size by day and night) and the icons.
**Editor:** `src/build_mass.py` (numpy/Pillow, tools in `src/common.py`; it paints the vanilla map by brightness, UV mask and 3D position). It writes `textures/`.
**Look:** `python art/xo_slice5_units/guns/src/shots.py mass --out mass_v2` from the repo root -> `renders/review/mass_v2.png` (one to three minutes; another job like yours runs at the same time).
Points: the bright dashes of wear along the frame look like stitching (make them few, broken and soft); body steel and black frame should separate better, as in the icon; the clamps should read as raised (lit upper edge, contact shadow); rifle and LMG must differ from each other at battle size (rifle: mid grey with three clamps and a thin light line; LMG: near black with two clamps at the muzzle and a big light window); chrome knobs on the LMG, only weakly lit. Never white like Fusion, no green.

**Rules:** keep the UV layout, the alpha channels, the file names and the sizes. Paint over vanilla's shading and lines, never generate an atlas with an image tool. No readable text. Edit ONLY `src/build_mass.py` and its textures. Never touch the game install, `reference/`, `mods/` or `unity/`, and never start Unity.

**Task**
1. Look, rank the weaknesses: recognition at true size, likeness to the icon, material quality, seams and bleeding.
2. Improve the script (one deterministic script), rebuild, render as `mass_v2`, look again, fix regressions; at most four rounds. Bold and simple beats busy.
3. Final message, max 100 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice5_units/guns/tmp`.
