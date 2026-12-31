# One look-and-improve pass: seventeen item pictures (Xenonauts 2 mod, game art)

Look first at the attached sheet `art/xo_slice8_icons/renders/sheet.png`: yellow names are ours, grey names are the game's own (or already accepted) pictures. Ours must look as if the same artist painted them: grim military hardware, dense small parts, muted colours, thin soft seams, no toy look. They are shown at 112x112 pixels per cell, so shapes must read at that size and at a quarter of it.

They are rendered from small models: `art/xo_slice8_icons/src/models.py` (shapes, helpers in `kit.py`, coordinates in the docstring), `render.py` (cameras), `shots.py` (do not edit), `pictures.py` (paint).

| Model | What the player must recognise |
|---|---|
| marker_artillery, marker_battery, marker_strafe, marker_bomb | one family of thrown strike markers with amber lamps: one shell / three sticks, heavy / a line of lamps, plane fires along a line / falls like a bomb. Told apart at a glance by outline |
| beacon | alien device that calls a violet light lance down on a diamond of tiles |
| mortar, rocket_emp, rocket_chem | vehicle mounts: mortar with four rounds; three EMP rockets in a coil box; two chemical rockets like gas bottles |
| smoke_dense, smoke_thermal, grenade_chem | our grenades: thick black smoke; smoke that hides heat and puts to sleep; burning chemical |
| hevy_smoke, hevy_emp | grenade launcher rounds, dense smoke and EMP |
| alien_acid, alien_blood, alien_smoke | alien grenades: yellow acid, dark red gas, black smoke |
| whistle | sergeant's brass signal whistle on a cord |

Do ONE pass:
1. Name the five weakest points against the game's pictures.
2. Fix them in `src/models.py` with more and better real parts and, only if needed, in `src/pictures.py`. Keep: the outlines and their idea, dimensions within 10 percent, function names, file names in `icons/`, picture sizes.
3. Render what you changed: `python art/xo_slice8_icons/src/pictures.py <model> ... --render` (a few seconds each), then `python art/xo_slice8_icons/src/sheet.py`; look at the new sheet; correct once if something broke. The last line of sheet.py must say `bad 0`.

Weak points already seen (start with these): the three vehicle mounts have large empty plates and fewer panel lines, stencils and scuffs than vanilla's rocket pod, and slightly heavier seams; the eye of alien_smoke is a flat white disc and the piece looks like a cog wheel, not like an alien grenade; the red alien plates are plain, vanilla's have cut lines and lit slots; the lamps of marker_strafe are flat discs; marker_bomb and the whistle are clean and empty.

Write only under `art/xo_slice8_icons/`. Never write to `mods/`, `reference/` or the game install. Do not stop programs that you did not start. Answer with: the five points, what you changed, what is still weaker than the game's pictures. At most 200 words.
