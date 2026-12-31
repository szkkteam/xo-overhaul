# Codex look-and-improve pass: Ripper battlefield textures

You are the texture reviewer and fixer. Read `AGENTS.md`. Stay in art/xo_armour_fox/. Another Codex run works on the other
armour in this folder at the same time: edit only src/build_ripper.py (not paint.py, render.py, review*.py).
Only albedo (and for Ripper the emission map) textures are ours: no geometry, no head changes, jetpack stays vanilla.
Editor: art/xo_armour_fox/src/build_ripper.py (helpers in paint.py; colour classes plus 3D position from tmp/pos_*.npz).
Renders: `python art/xo_armour_fox/src/review3.py --suffix _codex ripper` (several minutes).
Attached: the workshop picture (design reference), then the current sheet.
Ripper wears the vanilla Colossus: rust-brown heavy plates, amber visor (albedo and emission), yellow stripes. Judge match
to the picture, material (rusted heavy steel, not camouflage dots), stripes, and unwanted bleeding or repeats.

Rules: keep UV layout and vanilla alpha; albedo 2048 px; no text; no plain hue shift; edit the vanilla texture, never
generate a full atlas. If an image tool refuses a prompt, do not reword it; edit by hand. Never touch the game install,
reference/, or any file in mods/ other than your PNGs (via your build script).
Task: 1. Look (crop tmp/shots up close too), rank the weaknesses. 2. Improve your build script once, rebuild, render, look,
fix regressions. 3. Final message under 100 words. Do not write report files.
If Blender temp files are blocked, set TEMP/TMP to art/xo_armour_fox/tmp.
