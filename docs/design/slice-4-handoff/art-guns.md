# 3D guns: `prototype` values for `balance/weapons.csv`

Owner: 3D gun artist. Write the value as it stands here (bare prefab name, like the 13 guns already wired).

| id | prototype | in the `_xo_next` bundle |
|---|---|---|
| `xo_division_rifle_mk2` | `human_xo_division_rifle_mk2` | **yes** (2026-12-22) |
| `xo_division_rifle_mk3` | `human_xo_division_rifle_mk3` | **yes** (2026-12-22) |
| `xo_division_heavy_mk1` | `human_xo_division_heavy_mk1` | **yes** (2026-12-22) |
| `xo_division_heavy_mk2` | `human_xo_division_heavy_mk2` | **yes** (2026-12-22) |
| `xo_division_heavy_mk3` | `human_xo_division_heavy_mk3` | **yes** (2026-12-22) |
| `xo_rail_rifle_mk1` | `human_xo_rail_rifle_mk1` | **yes** (2026-12-22) |
| `xo_rail_rifle_mk2` | `human_xo_rail_rifle_mk2` | **yes** (2026-12-22) |
| `xo_rail_rifle_mk3` | `human_xo_rail_rifle_mk3` | **yes** (2026-12-22) |
| `xo_sonic_rifle_mk1` | `human_xo_sonic_rifle_mk1` | **yes** (2026-12-22) |
| `xo_sonic_rifle_mk2` | `human_xo_sonic_rifle_mk2` | **yes** (2026-12-22) |
| `xo_sonic_rifle_mk3` | `human_xo_sonic_rifle_mk3` | **yes** (2026-12-22) |
| `xo_rail_heavy_mk1` | `human_xo_rail_heavy_mk1` | not yet, after the rifles (slice 4 or 5) |
| `xo_rail_heavy_mk2` | `human_xo_rail_heavy_mk2` | not yet, after the rifles (slice 4 or 5) |
| `xo_rail_heavy_mk3` | `human_xo_rail_heavy_mk3` | not yet, after the rifles (slice 4 or 5) |
| `xo_sonic_heavy_mk1` | `human_xo_sonic_heavy_mk1` | not yet, after the rifles (slice 4 or 5) |
| `xo_sonic_heavy_mk2` | `human_xo_sonic_heavy_mk2` | not yet, after the rifles (slice 4 or 5) |
| `xo_sonic_heavy_mk3` | `human_xo_sonic_heavy_mk3` | not yet, after the rifles (slice 4 or 5) |

All prefabs marked **yes** are in `mods/_xo_next/assetbundle/windows/xo_overhaul_assets`, so the values can be entered and generated now. The 13 guns already wired keep their values. Keep `ItemAnimationSetID` as it is.

Do **not** enter a Rail or Sonic value before its row says **yes**: a prefab name that is not in the bundle leaves the gun without a model.

State: the bundle holds 24 guns (18 older ones plus Rail and Sonic rifles MK1-3). The Division cannon has a shorter stock now (same prefab names, nothing to change). The Rail and Sonic heavies exist as first versions and are in their review pass; if slice 4 is frozen before their rows say **yes**, they belong to slice 5 and keep their vanilla model until then.
