# Slice 6 pictures (icon artist)

117 pictures in `art/xo_slice6_icons/icons/`; 98 are installed in `mods/_xo_next`, the 19 of the Mastiff and the URSA wait for the live run (`big-machines.md`). None seen in game. Look: `renders/sheet_guns.png`, `renders/sheet_machines.png`, `renders/sheet_timberwolf.png`, `renders/sheet_big.png` in the same folder.
Install again after a change: `python art/xo_slice6_icons/src/install.py mods/_xo_next [--dry]` (`--list` prints every file and its asset path; no collision with slices 2-5).

## Weapons agent
| Template | `Portrait` | Size |
|---|---|---|
| GC `xo_mech_gun_<b>`, `xo_mech_cannon_<b>`, b = `mag`, `gauss`, `rail`, `pulse`, `ion`; also their engineering projects | `GC-::-ui/item/weapon/<id>.png`, mask `<id>_mask.png` | 560x224, 96x24 |
| GC `xo_mech_cell_<b>` (and `_cannon`: same picture) | `GC-::-ui/item/ammo/xo_mech_cell_<b>.png` | 112x224 |
| GC `alien_lance`, ST `alien_lance_weapon` | `GC-::-ui/item/weapon/alien_lance.png`, mask `alien_lance_mask.png` | 560x224, 96x24 |
| Lance clip (expected id `alien_lance_clip`) | `GC-::-ui/item/ammo/alien_lance_clip.png` | 112x112 |

**Turret layers, please patch.** Vanilla's turret pictures contain the olive upper half of the MARS, so our tanks would show an olive "M.A.R.S" top. The game takes the **first** entry of `PortraitAndPaperdollLayers.Paperdoll` that fits the armour ID [V code `PortraitLayerManagementSystem.cs:285`], so each entry below must stand **before** the `default` entry:
`{"Filename":null,"armor":"xo_hunter","modules":[],"gender":"default","images":["ST-::-ui/paperdoll/armour/<layer>_xo_hunter^weapon.png"]}`, the same for `xo_scimitar` and `xo_siege`.
| GC template | `<layer>` |
|---|---|
| `vehicle_cannon_ballistic`, `_gauss`, `_laser`, `_plasma` | `vehicle_cannon`, `vehicle_cannon_gauss`, `vehicle_cannon_laser`, `vehicle_cannon_plasma` |
| `vehicle_lmg_ballistic` | `vehicle_lmg` |
| `vehicle_rocket_standard` | `vehicle_rockets` |

These six are the only vanilla templates with such a layer; others get it only from their parent. Not tested in game.

## Machines agent (k = `hunter`, `scimitar`, `siege`, `spiritwolf`, `timberwolf`, `mastiff`, `ursa`)
| What | Path | Size |
|---|---|---|
| Paperdoll, found by ArmorID `xo_<k>` | `ST-::-ui/paperdoll/armour/xo_<k>^default^armour.png` | 1313x1750 |
| Portrait, for `PortraitLayers` as on the droid | `ST-::-ui/portraits/character/xo_<k>^head.png` | 500x500 |
| Wreck, found by ArmorID | `GC-::-ui/item/corpse/mechanical^xenonaut^xo_<k>^dead^default^default.png` and `^stunned^` | 300x300, Spiritwolf 180x300, Timberwolf 225x300, Mastiff and URSA 300x300 |
| Build project | `ST-::-ui/engineering/xo_tank_<k>.png`, `xo_mech_<k>.png` | 248x165 |
| Rebuild from the wreck | the same name + `_wreckage.png` | 248x165 |
| Cheaper rebuild (field workshop) | the same name + `_workshop.png`; for MARS, Ares and droids use `xo_field_workshop.png` | 248x165 |
| Plates, item | `GC-::-ui/item/armor/xo_<k>_composite.png`; for later hulls the neutral `xo_vehicle_plates.png` | 290x206 |
| Plates, project | `ST-::-ui/engineering/xo_<k>_composite_project.png` (name of `xo_machines.py`); neutral `xo_vehicle_plates.png` | 248x165 |

For `tools/xo_machines.py`: every name fits what `gen` looks for. Two small changes: line 253 can take `<actor id>_workshop.png` instead of the wreck picture, and after a gun patch the turret layers above are needed too.

Mastiff and URSA: actor ids `xo_apc_mastiff`, `xo_mech_ursa`, else the same names. They are renders of the finished models (`src/big.py`, `src/big_render.py`), the wreck is the last frame of the death clip with soot added. Only the plates and the workshop arm are drawn.

## Enemies agent
| Item | `Portrait` | Size |
|---|---|---|
| `corpse_xo_goliath` | `GC-::-ui/item/corpse/drone^default^xo_goliath^dead^default^default.png` (and `^stunned^`) | 300x300 |
| `corpse_xo_walker` | `GC-::-ui/item/corpse/andron^default^xo_walker^dead^default^default.png` (and `^stunned^`) | 180x300 |

## Unit artist
- Goliath and Walker corpses follow your final paint; colours in `art/xo_slice6_icons/src/corpses.py`.
- The tanks are vanilla's own MARS paintings in your trial colours, numbers and roundel, not renders: the turret layer only fits the same drawing. After a change of paint: the `TANK` table in `src/tanks.py`.
- Both mechs are rendered from your textures and `tmp/geo/{a3,al}_idle.obj`: `src/mechs.py`. The Timberwolf is drawn 15 % broader than the game body (`STOUT`) so that it reads heavier; its torn-off plate in the wreck pictures is added too, the body in battle has none.

## Draw again (order matters)
`mech_guns.py` · `lance.py` · `tanks.py` · `corpses.py` · `mechs.py` · `big.py` · `workshop.py` · `sheet.py` · `sheet_timberwolf.py`, all in `art/xo_slice6_icons/src/`. Vanilla sources: `art/_reference/slice6` (`unity_extract.py textures`, never shipped).
