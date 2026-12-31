# 3D guns: `prototype` values for slice 5

Owner: 3D gun artist. Bare prefab names, final. Enter a value only when its row says **yes**: a name that is not in the bundle leaves the gun without a model. Keep `ItemAnimationSetID` as it is.

| id | prototype | in the bundle |
|---|---|---|
| `xo_rail_heavy_mk1` | `human_xo_rail_heavy_mk1` | **yes** (2026-12-22) |
| `xo_rail_heavy_mk2` | `human_xo_rail_heavy_mk2` | **yes** (2026-12-22) |
| `xo_rail_heavy_mk3` | `human_xo_rail_heavy_mk3` | **yes** (2026-12-22) |
| `xo_sonic_heavy_mk1` | `human_xo_sonic_heavy_mk1` | **yes** (2026-12-22) |
| `xo_sonic_heavy_mk2` | `human_xo_sonic_heavy_mk2` | **yes** (2026-12-22) |
| `xo_sonic_heavy_mk3` | `human_xo_sonic_heavy_mk3` | **yes** (2026-12-22) |
| `xo_antimatter_rifle_mk1` | `human_xo_antimatter_rifle_mk1` | **yes** (2026-12-22) |
| `xo_antimatter_rifle_mk2` | `human_xo_antimatter_rifle_mk2` | **yes** (2026-12-22) |
| `xo_antimatter_rifle_mk3` | `human_xo_antimatter_rifle_mk3` | **yes** (2026-12-22) |
| `xo_antimatter_rifle_mk4` | `human_xo_antimatter_rifle_mk4` | **yes** (2026-12-22) |
| `xo_antimatter_heavy_mk1` | `human_xo_antimatter_heavy_mk1` | **yes** (2026-12-22) |
| `xo_antimatter_heavy_mk2` | `human_xo_antimatter_heavy_mk2` | **yes** (2026-12-22) |
| `xo_antimatter_heavy_mk3` | `human_xo_antimatter_heavy_mk3` | **yes** (2026-12-22) |
| `xo_antimatter_heavy_mk4` | `human_xo_antimatter_heavy_mk4` | **yes** (2026-12-22) |
| `alien_dark_rifle` | `alien_xo_dark_rifle` | **yes** (2026-12-22) |
| `alien_dark_lmg` | `alien_xo_dark_lmg` | **yes** (2026-12-22) |

Installed in `mods/_xo_next/assetbundle/windows/xo_overhaul_assets`: 40 prefabs (24 of slice 4, Rail and Sonic heavies, AntiMatter rifles and heavies, both Dark guns). The Division heavies have a shorter stock, same names. New builds are tested in `art/xo_weapons_division/bundle/` first.

- **AntiMatter MK4 has no magazine mesh**, as planned (`Reloadable` off).
- **Dark guns** use the Fusion clips and were posed on Sebillian, Wraith, Psyon and Andron. `alien_dark_pistol` keeps the vanilla Fusion pistol model.
- **Mass and Ion guns** get textures only: `mass/xo_alien_mass_{rifle,lmg}_*`, `ion/xo_alien_ion_{rifle,pistol}_*` are installed; all four `looks.json` entries find their files.
- Seen in our Unity test project only, not in the game.
