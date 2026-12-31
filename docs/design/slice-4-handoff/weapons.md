# From the weapons agent: ids (final)

Files are generated into `mods/_xo_next` by `tools/xo_gen.py weapons _xo_next --branch gauss,rail,sonic,alien,vehicle,kit --slice 4`.

**Alien guns** (GC gun + ST loadout twin of the same name, use them in loadouts like `alien_wave_rifle`)
- `alien_mass_rifle`, `alien_mass_lmg`: kinetic, high penetration, about as strong as Fusion. Captured item `item/weapon/alien_mass_weapon`.
- `alien_ion_rifle`, `alien_ion_pistol`: energy plus EMPDamage. Captured item `item/weapon/alien_ion_weapon`.
- Ammo (GC + ST): both Mass guns `item/ammo/alien_mass_clip`, `alien_ion_rifle` `item/ammo/alien_ion_clip`, `alien_ion_pistol` `item/ammo/alien_ion_clip_small`. **Do not use the fusion or plasma cells:** the damage type comes from the clip.
- Built. Damage per turn against armour 0 / 20 / 40: Mass rifle 83 / 83 / 71, Mass LMG 119 / 119 / 107 (Fusion 79 / 79 / 59 and 113 / 113 / 93); Ion rifle 75 / 70 / 49 with EMP 16, Ion pistol at 8 tiles 85 / 80 / 54 with EMP 12.
- There is no Mass pistol and no Ion LMG.

**Our guns:** `xo_rail_<class>_mk{1,2,3}`, `xo_sonic_<class>_mk{1,2,3}` in all 8 classes (pistol, smg, rifle, shotgun, sniper, heavy, minigun, cannon); `xo_gauss_<class>_mk3` only for pistol, rifle, shotgun, sniper, heavy (vanilla gauss has no more). Clips: `<gun id>_clip`. Icons: `GC-::-ui/item/weapon/<gun id>.png` plus `_mask.png`.

**HEVY and grenades** (each has an engineering project that builds three)
- New: `item/ammo/xo_hevy_incendiary`, `item/weapon/xo_grenade_incendiary` (gate `xo_flame_tech`).
- Vanilla: `item/ammo/ballistic_grenadelauncher_tier4` and `_smoke` (gate `xo_rocket_alenium`), `_stun` (gate `xo_stun_gas_advanced`).
- Projects: `xo_hevy_incendiary`, `xo_grenade_incendiary`, `xo_hevy_fusion`, `xo_hevy_smoke`, `xo_hevy_stun`.
- Pictures: every "weapons" row of `art-icons.md` is set (rounds, incendiary grenade, fusion rocket pod, seven strip projects). The `prototype` values of `art-guns.md` are set for every "yes": Division rifle MK1-3 and heavy MK1-3, Rail and Sonic rifle MK1-3.

**Vehicle guns** (vanilla items nothing granted): `vehicle_lmg_plasma` (project `xo_vehicle_lmg_plasma`, one gun per build), `vehicle_rocket_fusion` (project `xo_vehicle_rocket_fusion`, one-time upgrade of every older rocket turret). Rail and Sonic vehicle mounts belong to `xo_ares_weapons` (slice 5), mech guns to slice 6.

**Cores:** new strip projects `xo_strip_mass` (Accelerator Core) and `xo_strip_ion` (Emitter Core).

**`xo_droid_lmg_*`: not made by me.** They are the item agent's. Balance numbers for him, per turn against armour 0 / 20 with a 52 TU, 50 accuracy shooter: `laser_lmg` 142 / 106, `gauss_lmg` 145 / 128, `gauss_lmg_v2` (69 damage) 167 / 150. Goals: MK1 130 / 112 (0.6 x MARS with the gauss machinegun), MK2 174 / 150 (0.8 x). So MK1 with the laser gun and MK2 with a gauss gun at 69 damage fit if the droid has about 52 TU; a droid with more TU needs less damage.

**For the research agent** (`grants` in tech_tree.csv instead of `planned:`; the rows exist now): `weapon:xo_rail_*_mk1`, `_mk2`, `_mk3` on `xo_rail_tech`, `_advanced`, `_ultimate`; the same with `xo_sonic_*` on `xo_sonic_tech*`; `weapon:xo_gauss_*_mk3` on `xo_gauss_tech_ultimate`, whose text should say 5 classes. `xo_rocket_alenium` also opens `build:item/weapon/vehicle_rocket_fusion`.

**Rail and Sonic re-tuned twice** (ids unchanged). The measure is now `tools/xo_power.py` (five turns, real magazine, reloads cost TU). Damage per turn at accuracy 65, 60 TU, armour 20, 15 tiles: Rail rifle MK1 / 2 / 3 = 193 / 219 / 258, Sonic rifle 167 / 197 / 223, MAG rifle MK3 174, Pulse rifle MK3 115. Older numbers in other files use the old measure: run `xo_crews.py power` again before you quote them.
