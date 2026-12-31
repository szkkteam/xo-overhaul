# Codex look-and-improve pass: Fox armour battlefield textures

You are the texture reviewer and fixer. Read `AGENTS.md`. Stay in art/xo_armour_fox/.

What it is: Fox is our hazard-suit armour (hood, gas mask, hazmat green). In game it wears the vanilla Tactical body
(Combat body plus helmet with the extra armour module); only the albedo textures are ours. No new geometry, no head changes.
Attached: (1) the workshop picture of Fox, the design reference; (2) current renders (vanilla Tactical, Fox, Jackal = vanilla
Combat, Fox with extra armour; front/side/back/game camera).

Editor: art/xo_armour_fox/src/build.py (Pillow/numpy; paints the vanilla textures by colour class and by 3D position from
tmp/pos_*.npz). It writes mods/_xo_next/texture/groundcombat/actor/combatant/human/xo_fox/xo_fox_{tactical,combat}_clr.png.
Renders: `python art/xo_armour_fox/src/review.py --out <name>` -> art/xo_armour_fox/renders/<name>.png (several minutes).

Rules: keep UV layout, vanilla alpha, 2048 px; rubberised hazmat green, dark straps, sealed seams, taped cuffs, a few hazard
markings; no text; no plain hue shift; edit the vanilla texture, never generate a full atlas. If an image tool refuses a prompt,
do not reword it; edit by hand. Never touch the game install, reference/, mods (other than the two PNGs above, via build.py).

Task: 1. Look, rank the weaknesses (recognisable as Fox at game distance, distinct from Tactical and Jackal, material reads as
rubber, seams/bleeding, detail quality up close). 2. Improve build.py once, rebuild, render with `--out after_codex`, look, fix
regressions. 3. Final message under 150 words: critique, fixes, what is left. Do not write report files.
If Blender temp files are blocked, set TEMP/TMP to art/xo_armour_fox/tmp. If Blender cannot run in your sandbox, say so.
