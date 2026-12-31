# Codex look-and-improve pass: Alphawolf battlefield textures

You are the texture reviewer and fixer. Read `AGENTS.md`. Stay in art/xo_armour_fox/. Another Codex run works on the other
armour in this folder at the same time: edit only src/build_alphawolf.py (not paint.py, render.py, review*.py).
Only albedo (and for Ripper the emission map) textures are ours: no geometry, no head changes, jetpack stays vanilla.
Editor: art/xo_armour_fox/src/build_alphawolf.py (helpers in paint.py; colour classes plus 3D position from tmp/pos_*.npz).
Renders: `python art/xo_armour_fox/src/review3.py --suffix _codex alphawolf` (several minutes).
Attached: the workshop picture (design reference), then the current sheet.
Alphawolf wears the vanilla Guardian bodies. It is: dark angular steel plates with white hazard ticks. It MUST be clearly
different at battle distance (the two right columns) from both vanilla Guardian (olive vest, white-grey limbs) and our
Direwolf (dark steel vest, black limbs, chrome hydraulic braces, orange marks), which the sheet shows too. This is the
main thing to judge.

Rules: keep UV layout and vanilla alpha; albedo 2048 px; no text; no plain hue shift; edit the vanilla texture, never
generate a full atlas. If an image tool refuses a prompt, do not reword it; edit by hand. Never touch the game install,
reference/, or any file in mods/ other than your PNGs (via your build script).
Task: 1. Look (crop tmp/shots up close too), rank the weaknesses. 2. Improve your build script once, rebuild, render, look,
fix regressions. 3. Final message under 100 words. Do not write report files.
If Blender temp files are blocked, set TEMP/TMP to art/xo_armour_fox/tmp.
