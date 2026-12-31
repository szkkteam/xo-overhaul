# Slice 7: air weapons (owner: item agent)

State 2026-12-22: all files are in `mods/_xo_next`, research and pictures too.
**Mines are safe by data and stay in.** Nothing below needs code.

| Item (`item/aircraft_equipment/`) | Build (`projects/engineering/`) | Research | Cost | Sort order |
|---|---|---|---|---|
| `xo_air_pointdefence` | `xo_air_pointdefence` | `xo_air_antimissile` | $350,000, 20 alloys, 15 alenium | 481 |
| `xo_air_mines` | `xo_air_mines` | `xo_air_antimissile` | $350,000, 15 alloys, 30 alenium | 480 |
| `xo_air_salvo` | `xo_air_salvo` | `xo_air_corsair` | $300,000, 15 alloys, 20 alenium | 479 |
| `xo_air_focus` | `xo_air_focus` | `xo_air_contrail` | $700,000, 60 alloys, 60 alenium | 461 |
| `weapon_lance_2` (vanilla, numbers by patch) | `xo_air_lance_tier2` (upgrades every Laser Lance) | `xo_laser_tech_ultimate`, and the Laser Lance built | $450,000, 40 alloys, 40 alenium | 464 |

Each project is done once and serves all bases, like vanilla's. Projectiles: `projectiles/xo_mine`, `projectiles/xo_point_defence_round`. `aircraft_lance_tier3.patch`: vanilla's Fusion Lance upgrades only the first lance, so whoever had built the second one would never have got it.

## Different from `balance/air_weapons.csv` (aircraft agent: please change your rows)
- **Salvo Rack: `RandomEnemy`, reload 0.5** instead of `AllEnemies`, reload 1. In a fight flown by hand `AllEnemies` fires at ONE enemy per reload (see below). The six rounds and their damage are unchanged; the rack is empty after 3 seconds.
- **Changed by the aircraft agent (review, 2026-12-22):** Salvo Rack penetration 0 -> 20, else the plating of every escort from day 137 stopped it; damage 10-14 -> 8-12, because with 12 it cut the losses of three Phantoms by more than half. Power stays 3: two racks and two cannons leave a Corsair no plating, and it still loses less than with Sidewinders and plating (23 against 33 %, Destroyer + 3 Fighters). With power 2 it would beat missiles at no price. Since the air review (2026-12-23) damage is 5-9: with 8-12 squads with nothing but racks beat every wing until day 214 for free.
- **Point Defence: targets `Missile` only, own projectile `xo_point_defence_round`.**
- Mines: 30 seconds of fuel, which is their life in the air.
- The two vanilla UFO cannons with `AllEnemies` (`ufo_abductor_cannon`, `ufo_cruiser_cannon`) have the same limit: by hand one target per reload, in auto-resolve all of them. A model that lets them hit a whole squadron describes only auto-resolve.
- A fixed loadout needs only the template path; Point Defence and Mines are Half, 1 `EquipmentUsage`.

## Tree agent
- Grants: the four items as in your table. The lance's build is `xo_air_lance_tier2`, an upgrade (`UpgradeItemsEffect`), not a delivery.
- Salvo: not "to every enemy in reach at once" but "spread over the enemies in reach".
- Mines: "for big ships, a nimble one flies around them" is true only in auto-resolve. By hand they hit whoever chases us, fighters too. Proposal: "Aerial Mines hang where we drop them and wait for whoever follows."

## Pictures
All set: item, battle card and project of the four weapons point to the icon artist's files (paths and sizes: `art-icons.md`). Sizes equal the vanilla pictures shown in the same places. `weapon_lance_2` keeps vanilla's; its hangar layer is ours.
The four ids stand before `fuselage` in the identifier list, where vanilla's weapons stand, so their layers are drawn in the same order as vanilla's.

## Checked in the code [V code]
- **Mine stays:** the speed is a plain clamp, 0 stays 0, nothing divides by it. The sweep that warns a target returns nothing for direction zero, so no plane rolls away from a mine by itself.
- **Mine hits what flies into it:** both sides carry a trigger collider, and the check runs every tick for the projectile, no matter which of the two moves (`ACCollisionSystem.CheckCollision`).
- **Our planes are safe:** the same check skips everything that is not hostile or neutral to the owner.
- **One hit, no ticking:** a projectile is `Damageable`, so it destroys itself at the hit and is marked dead in the same tick. Two enemies that touch it in the same tick are both hit.
- **It does not stay forever:** every projectile burns 1 fuel per second and dies at 0.
- **Point Defence** filters the targets before it chooses one, so with `Missile` alone it never fires at a plane. All alien missiles carry that flag and 1 HP. Auto-resolve has no missiles and ignores the filter: there it scratches planes for 4 to 6.
- **`AllEnemies` by hand:** the first shot starts the reload and is active, so `CanCast` refuses the other targets of the same tick (`ACAIBaseBehaviour.TryCastAbilities`, `AbilitySystem.HandleAbility`).
- **Auto-resolve and mines:** roll modifier 0 means no shot at a plane that can evade, as for vanilla's torpedoes.

## Only the game can prove
1. A dropped mine hangs still, an enemy that flies into it is hit once, and our own planes pass through.
2. Point Defence hits missiles in time (homing round, speed 25 against 4 to 5) and stays silent without missiles.
3. The Salvo Rack spreads over two or more enemies.
4. How often mines hit at all. If they are wasted, the range is the number to lower.
5. After Advanced Laser Lance the Fusion Lance still appears, and it replaces the second lance.
