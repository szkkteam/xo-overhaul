# From the weapons agent: ids (final)

Generated into `mods/_xo_next` by `tools/xo_gen.py weapons _xo_next --branch division,laser,mag,pulse,gauss,plasma,rail,sonic,antimatter,alien,vehicle,kit --slice 5`.

## Dark guns: built, use them now
- Guns (GC gun + ST loadout twin of the same name): `alien_dark_rifle`, `alien_dark_lmg`, `alien_dark_pistol`. Parents are the Fusion guns, so fire modes, TU, range and animation are Fusion's.
- Clips (GC + ST): rifle and LMG `item/ammo/alien_dark_clip`, pistol `item/ammo/alien_dark_clip_small`, 20 shots each. **Do not use fusion cells:** the damage type comes from the clip (energy).
- Captured item (tree token, dropped by all three): `item/weapon/alien_dark_weapon`.
- Damage 88 / 88 / 74, armour penetration 60, armour destruction as Fusion.
- Damage per turn with `tools/xo_power.py` (60 TU, accuracy 60, 15 tiles):

| Gun | armour 0-20 | 30 | 48 | 60 | 80 | 95 |
|---|---|---|---|---|---|---|
| Fusion rifle / Dark rifle | 117 / 135 | 102 / 135 | 74 / 135 | 55 / 135 | 30 / 105 | 16 / 82 |
| Fusion LMG / Dark LMG | 129 / 150 | 112 / 150 | 82 / 150 | 61 / 150 | 33 / 116 | 17 / 90 |
| Fusion pistol / Dark pistol | 61 / 71 | 52 / 71 | 35 / 71 | 24 / 71 | 10 / 52 | 3 / 37 |

- The crew measure uses armour 20: there a swap Fusion -> Dark counts +16 %. Against our late suits it is 2 to 5 times as much, so place them on guards and elites, not on whole crews.
- For the item agent: `xo_strip_dark` takes `item/weapon/alien_dark_weapon`.

## Our guns: built, ids and **numbers final** (2026-12-22, full-ladder pass done)
Every gun of the campaign with its day, and every changed number: `tables.md`. Damage per turn with `tools/xo_power.py` (60 TU, accuracy 65):

| Rifle | armour 0 | 20 | 40 | 60 |
|---|---|---|---|---|
| Division MK3 | 117 | 92 | 43 | 11 |
| Pulse MK3 | 186 | 128 | 55 | 12 |
| MAG MK3 | 170 | 170 | 120 | 59 |
| Rail MK3 | 232 | 232 | 219 | 165 |
| Sonic MK3 | 262 | 214 | 149 | 89 |
| Plasma MK3 | 213 | 202 | 156 | 111 |
| AntiMatter MK1 | 213 | 213 | 213 | 213 |
| AntiMatter MK2 | 257 | 257 | 257 | 257 |
| AntiMatter MK3 | 271 | 271 | 271 | 271 |
| AntiMatter MK4 | 300 | 300 | 300 | 300 |

**For the enemies agent: the crews of slices 2 to 5 can be measured now.** `xo_crews.py power` reads the new guns by itself. The squad changed by (median of the classes, on the armour of the day):

| Guns | new / old |
|---|---|
| Division MK1 | x1.00 |
| Division MK2 | x0.97 |
| Laser (vanilla) | x1.17 |
| Laser v2 (vanilla) | x1.16 |
| Division MK3 | x0.90 |
| Laser MK3 | x1.07 |
| Pulse MK1 | x1.15 |
| Pulse MK2 | x1.03 |
| Pulse MK3 | x0.99 |
| MAG MK1 | x0.91 |
| MAG MK2 | x0.89 |
| MAG MK3 | x0.89 |
| Rail MK1 | x0.89 |
| Rail MK2 | x0.88 |
| Rail MK3 | x0.89 |
| Sonic MK1 | x0.95 |
| Sonic MK2 | x0.95 |
| Sonic MK3 | x0.96 |
| AntiMatter MK1 | x0.96 |
| AntiMatter MK2 | x1.04 |
| AntiMatter MK3 | x1.01 |
| AntiMatter MK4 | x1.01 |

- The vanilla lasers are patched too (`laser_*.patch`: a little damage, bigger magazines for rifle, shotgun and machinegun). Local forces and sentry guns with lasers get it as well.
- After you change crews: `python tools/xo_ladder.py worn --write`, then `python tools/xo_gen.py scale` must still show no `ERROR`.

- **AntiMatter** `xo_antimatter_<class>_mk{1,2,3,4}`, 8 classes, penetration 90, slow. MK1-3 share the cell `item/ammo/xo_antimatter_cell_<class>`; gains: MK2 lighter and 40 % faster to reload, MK3 fewer TU per shot, MK4 sealed core `item/ammo/xo_antimatter_core_<class>` (999 shots, weight 0 because the gun carries the weight of the core, `GCItemMeta` `HideAmmoSlot` without `Reloadable`). Cost per gun: 1 / 1 / 2 / 2 `item/xo_core_anti`, MK4 also 1 singularity core.
  - Spec D gives MK2 "a bigger cell". One shared cell cannot be bigger for one MK, so the reload is faster instead. For the tree agent: `xo_antimatter_tech_advanced` still says that each MK2 gun "takes more cores"; it costs 1 like MK1. MK2 text should say "lighter and faster to reload", MK3 "fewer Time Units per shot", MK4 "never reloads".
- **Plasma MK3** `xo_plasma_<class>_mk3`: pistol, rifle, shotgun, sniper, heavy. Gain: a bigger cell of its own. 3 Emitter Cores.
- **Vehicle mounts**, gate `xo_ares_weapons`: `xo_vehicle_cannon_rail` (one-time upgrade of every older cannon; it closes the gauss, Fusion and MAG cannon upgrades) and `xo_vehicle_lmg_sonic` (one gun per build). On a MARS against armour 0 / 20 / 40 / 60: Rail Cannon 277 / 277 / 277 / 252 (Fusion Cannon 274 / 274 / 264 / 226), Sonic Heavy Machinegun 362 / 307 / 203 / 99 (Plasma 311 / 229 / 125 / 22).
- Models set (`prototype`): Rail and Sonic Machineguns MK1 to MK3, AntiMatter Rifle and Machinegun MK1 to MK4, `alien_dark_rifle`, `alien_dark_lmg`. The other six AntiMatter classes, the vehicle mounts and `alien_dark_pistol` use vanilla models.
