# Codex look-and-improve pass (gpt-6.3-astra): ion guns, texture maps

You are the texture reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/STYLE.txt`. Work only inside `art/xo_slice5_units/guns/` (paths below are relative to it).

**What it is:** the alien Ion rifle and Ion pistol: the vanilla Plasma guns (red shell, cyan light) painted olive with dark metal muzzle and orange light. Icons: bottom row of tmp/icons.png. Vanilla meshes, only the maps are ours. In a battle such a gun is about 40 px long.
**Attached:** `renders/review/ion_v1.png` (vanilla peer beside ours: both sides, battle angle, true size by day and night) and the icons.
**Editor:** `src/build_ion.py` (numpy/Pillow, tools in `src/common.py`; it paints the vanilla map by brightness, UV mask and 3D position). It writes `textures/`.
**Look:** `python art/xo_slice5_units/guns/src/shots.py ion --out ion_v2` from the repo root -> `renders/review/ion_v2.png` (one to three minutes; another job like yours runs at the same time).
Points: a third map _spec (reflection colour, alpha = smoothness) exists because the red of the vanilla shell sits there; the light adds colour + reflection, so both must stay dark. Shell darker and greyer (icon: about RGB 105,106,82 in the lit view, now too yellow-green and light); muzzle dark metal; rifle: TOP cells white-hot cores with a clear orange rim, LOWER cells mostly dark metal tray with a faint orange seam (icon); round lights orange ring with pale core; pistol: top tubes silver metal with glowing orange seams, side oval orange with pale core. Orange, never yellow: watch the gain factors (rifle 1.5 and glowing part 0.9; pistol 3.68 and glowing part 1.5, on top of the lit colour). No red, no cyan.

**Rules:** keep the UV layout, the alpha channels, the file names and the sizes. Paint over vanilla's shading and lines, never generate an atlas with an image tool. No readable text. Edit ONLY `src/build_ion.py` and its textures. Never touch the game install, `reference/`, `mods/` or `unity/`, and never start Unity.

**Task**
1. Look, rank the weaknesses: recognition at true size, likeness to the icon, material quality, seams and bleeding.
2. Improve the script (one deterministic script), rebuild, render as `ion_v2`, look again, fix regressions; at most four rounds. Bold and simple beats busy.
3. Final message, max 100 words: critique, fixes, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice5_units/guns/tmp`.
