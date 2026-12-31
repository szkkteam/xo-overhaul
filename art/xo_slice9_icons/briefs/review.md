# One look-and-improve pass: eight pictures of the singularity weapons (Xenonauts 2 mod, game art)

Look first at the attached sheet `art/xo_slice9_icons/renders/sheet.png`: yellow names are the new ones, grey names are the game's own or already accepted pictures. The new ones must look as if the same artist painted them: grim military hardware, dense small parts, muted colours, thin soft seams, no toy look. Idea: the last step of the weapon line, a dark core that bends light, held in a heavy forged frame; few colours (forged grey, bare steel, dark red). It must be told apart from AntiMatter (bone plates, violet slit) and Dark (violet ring) at first sight.

| Picture | Source | Must read as |
|---|---|---|
| xo_mech_gun_singularity (+ mask), xo_mech_cell_singularity | `src/drawn.py` `gun()`, `cell()` | weapon of the biggest mech, two jaws round the core; its power cell |
| xo_ursa_plate_full (+ project) | `src/drawn.py` `plate()` | the mech's green armour plate, now forged and with a core |
| xo_air_singularity (item, card, project) | `src/models.py`, `src/pictures.py` | heavy torpedo built round a caged core |

`src/hole.py` paints the core. Do ONE pass:
1. Name the five weakest points against the neighbours on the sheet.
2. Fix them in the files above with more and better real parts. Keep: outlines within 10 percent, function names, file names in `icons/`, picture sizes.
3. Rebuild: `python art/xo_slice9_icons/src/drawn.py [gun] [cell] [plate]`, `python art/xo_slice9_icons/src/pictures.py --render`, then `python art/xo_slice9_icons/src/sheet.py`; look at the new sheet; correct once if something broke. The last line of sheet.py must say `bad 0`.

Weak points already seen (start with these): a longeron crosses the core of the torpedo, the core should be free to the viewer; the core is a very regular ring like a sign, light round a black hole is uneven, brighter on one side, with fine threads; large plain areas on the back plate, the jaws and the torpedo's nose; the torpedo is paler and flatter than the gun.

Write only under `art/xo_slice9_icons/`. Never write to `mods/`, `reference/`, other `art/` folders or the game install. Do not stop programs that you did not start. Answer with: the five points, what you changed, what is still weaker. At most 200 words.
