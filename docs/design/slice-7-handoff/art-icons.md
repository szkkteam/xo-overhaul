# Slice 7: weapon and project pictures (icon artist)

Pictures in `art/xo_slice7_icons/icons/`, installed in `mods/_xo_next`; nothing seen in game. Look: `art/xo_slice7_icons/renders/sheet.png` (yellow = ours, grey = vanilla).
Install again after a change: `python art/xo_slice7_icons/src/install.py mods/_xo_next [--dry] [--only layer]`. It replaces only files it installed itself (`installed.json`); `--list` prints file and path.

`<id>` = `xo_air_pointdefence`, `xo_air_mines`, `xo_air_salvo`, `xo_air_focus`.
| Picture | Path under `ST-::-` | Size |
|---|---|---|
| Hangar layer, found by the equipment identifier | `ui/aircraft/equipment/<id>^default^default.png` | 400x120 |
| Item (`Portrait`) | `ui/aircraft_weapons/<id>.png` | 300x280, Focus 640x280 |
| Battle card (`ACUIPortrait`) | `ui/aircombat/weapons/<id>.png` | 100x34, Focus 251x44 |
| Project (`Portrait` of the build) | `ui/engineering/<id>.png` | 248x165 |
| Xenopedia entry, optional | `ui/research/xo_air_antimissile.png` (Point Defence and Mines), `xo_air_salvo.png`, `xo_air_focus.png` | 1500x1750 |

## Weapons owner: please set
- `Portrait` and `ACUIPortrait` of the four items and `Portrait` of the four builds to the paths above. The layers need no field.
- Sizes follow the vanilla file each weapon stands beside: missiles and torpedoes 300x280 and 100x34, lances 640x280 and 251x44. Your table said 560x224 for all items; no weapon vanilla uses has that size.

## Advanced Laser Lance (`weapon_lance_2`)
Item, card and project picture exist in vanilla and fit. Its hangar layer does not: vanilla's `lance_tier2^default^default.png` is, pixel for pixel, the white layer of the Fusion Lance. Ours has the same name and replaces it with the black and red lance of the item picture. Only `weapon_lance_2` uses that name.

## Tree agent
Vanilla's 1500x1750 pictures in `ui/research/` belong to Xenopedia entries, not to research projects. If you write an entry for these weapons, ours are ready; the entries of the Corsair and the Contrail should show the planes.

## How they are made
Own small models (`src/models.py`, `src/kit.py`), so item, layer, card and project show the same object: `python art/xo_slice7_icons/src/pictures.py [name ...]` (`--finish` = without a new render), then `src/sheet.py` (sheet, size and alpha check). The mine in flight keeps vanilla's torpedo sprite: it is a prefab, not a picture.
