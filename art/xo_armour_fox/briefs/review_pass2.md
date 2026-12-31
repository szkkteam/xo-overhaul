# Codex look-and-improve pass: Buzzard and Direwolf battlefield textures

You are the texture reviewer and fixer. Read `AGENTS.md`. Stay in art/xo_armour_fox/.

Buzzard wears vanilla Warden bodies, Direwolf vanilla Guardian bodies; only albedo textures are ours (no geometry, no head
changes, the jetpack keeps its vanilla texture). Design references: Buzzard = sand-coloured suit, dark harness, light grey
plates, small orange marks; Direwolf = dark steel plates, hydraulic braces, black sleeves.
Attached: the two workshop pictures, then the current sheets (vanilla rows and ours; male/female, extra armour, jetpack).

Editors: art/xo_armour_fox/src/build_buzzard.py and build_direwolf.py (helpers in paint.py; colour classes plus 3D position
from tmp/pos_*.npz). Each writes its PNG under mods/_xo_next/texture/groundcombat/actor/combatant/human/.
Renders: `python art/xo_armour_fox/src/review2.py --suffix _codex` -> renders/<armour>_vs_<body>_codex.png (several minutes).

Rules: keep UV layout, vanilla alpha, 2048 px; no text; no plain hue shift; edit the vanilla texture, never generate a full
atlas. If an image tool refuses a prompt, do not reword it; edit by hand. Never touch the game install, reference/, or any
file in mods/ other than the two PNGs (via the build scripts).

Task: 1. Look (also crop renders in tmp/shots up close), rank the weaknesses per armour (match to its picture, readability at
game distance, material, braces straight and continuous, paint bleeding or stray marks). 2. Improve the build scripts once,
rebuild, render, look, fix regressions. 3. Final message under 150 words. Do not write report files.
If Blender temp files are blocked, set TEMP/TMP to art/xo_armour_fox/tmp.
