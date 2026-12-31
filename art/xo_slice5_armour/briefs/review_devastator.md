# Codex look-and-improve pass: devastator battlefield texture

You are the texture reviewer and fixer. Read `AGENTS.md`. Stay in art/xo_slice5_armour/. Write nothing under mods/.
Other Codex runs work on the other suits in this folder at the same time: edit only src/build_devastator.py (never exo_base.py,
review5.py, s5.py or anything in art/xo_armour_fox).

Devastator wears the vanilla Colossus body: dark gunmetal with red markings, bolted extra plates, the heaviest-looking suit we have. Accepted by the lead as it is: polish, do not redesign. It must read apart from vanilla Colossus (blue-grey), Ripper (rust brown) and the all-red alien Chieftain.
The lead's taste: a soldier's kit beside vanilla's muted palette, not a superhero: low saturation, clean material
separation, edge wear, a little dirt at boots and knees, no speckle noise. No gold, no violet, no real glow (painted only).
Only the albedo is ours: no geometry. The exosuit line is also judged with a steel-grey and with the vanilla khaki jetpack
(pack texture is not yours).

Editor: src/build_devastator.py (exo helpers in src/exo_base.py; classes by colour plus 3D position from tmp/pos_*.npz).
Render: `python art/xo_slice5_armour/src/review5.py devastator` -> renders/pass_devastator.png (vanilla row first, then ours).
Attached: the current overall sheet (bottom row: friend or foe at battle distance).

Rules: keep UV layout and vanilla alpha, 2048 px; no text; no plain hue shift; edit the vanilla texture, never generate a
full atlas. If an image tool refuses a prompt, do not reword it; edit by hand. Never touch the game install or reference/.
Task: 1. Look (crop tmp/shots up close too), rank the weaknesses. 2. Improve your script once, rebuild, render, look, fix
regressions. 3. Final message under 60 words. Do not write report files.
If Blender temp files are blocked, set TEMP/TMP to art/xo_slice5_armour/tmp.
