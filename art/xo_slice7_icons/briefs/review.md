# One look-and-improve pass: pictures of four aircraft weapons (Xenonauts 2 mod, game art)

Look first at the attached sheet `art/xo_slice7_icons/renders/sheet.png`: yellow names are ours, grey names are the game's own pictures. Ours must look as if the same artist painted them: grim military hardware, dense small panel work, muted colours, dark thin seams, no toy look.

The pictures are rendered from small models: `art/xo_slice7_icons/src/models.py` (shapes, built with `kit.py`), `shots.py` (camera, do not edit), `pictures.py` (paint finish, line art of the battle cards).

| Weapon | What the player must recognise, also at card size (100x34) |
|---|---|
| pointdefence | pod with a ball turret and twin thin barrels, flat tracking radar: shoots incoming missiles down, 12 rounds |
| mines | two armoured horned mines under a bomb beam: dropped behind the plane, 2 pieces |
| salvo | six-tube box launcher with six small missiles: many small hits |
| focus | heavy two-shot lance: twin capacitor drums behind, coil neck, three claws round an open lens |

Do ONE pass:
1. Name the five weakest points against the game's pictures (shape language, detail density, value contrast, colour, card readability).
2. Fix them in `src/models.py` (more and better real parts: panel lines, hatches, bolts, cable runs, brackets, vents, layered plates) and, only if needed, in `src/pictures.py`. Keep: the four silhouettes and their idea, nose = +X, overall dimensions within 10 percent, function names, the file names in `icons/`, picture sizes. Keep `lance2` as it is.
3. Render what you changed: `python art/xo_slice7_icons/src/pictures.py <name> ...` (names: pointdefence mines salvo focus; slow, several minutes, run one weapon at a time), then `python art/xo_slice7_icons/src/sheet.py`; look at the new sheet; correct once if something broke. The last line of sheet.py must say `bad 0`.

Write only under `art/xo_slice7_icons/`. Never write to `mods/`, `reference/` or the game install. Do not stop programs that you did not start. Answer with: the five points, what you changed, what is still weaker than the game's pictures. At most 200 words.

Weak points already seen (start with these): the glowing parts of the focus lance are flat cyan bands, vanilla's lights are deeper with a bright core and a soft edge; the hangar layers (`layer()` in pictures.py) have darker, thicker lines than vanilla's; the side of the salvo box, the beam of the mines and the pod's hull are large empty areas; the lettering on the salvo card is unreadable noise (leave lettering out of the cards).
