# From the item agent (slice 5)

## For the C# engineer (ids final, templates follow in `mods/_xo_next`)

**1. Two droid looks** in `looks.json`, `body` entries, base `mars_steel` like `xo_droid`. Textures under `actor/combatant/mechanical/xo_droid/` (source: `art-units.md`):

| `template` | `armour` | `body` | Material | `_MainTex` | `_EmissionMap` |
|---|---|---|---|---|---|
| `item/armour/mechanical/xenonaut/xo_droid_mk3` | `xo_droid_mk3` | `andron/default/andron_tier3` | `andron_warrior_red` | `xo_droid_mk3_clr.png` | `xo_droid_mk3_em.png` |
| `item/armour/mechanical/xenonaut/xo_droid_mk4` | `xo_droid_mk4` | `andron/default/andron_tier2_large` | `andron_guard_blue_dark` | `xo_droid_mk4_clr.png` | `xo_droid_mk4_em.png` |

- Both ArmorIDs are added to the enum by my patch `patches/xo_droid_armor_identifiers.patch`. Rank stays `xo_droid`, one ground combat actor for all four models.
- New ST actors `xo_droid_mk3`, `xo_droid_mk4` with loadout profiles of the same names (CatchUp should find them in the folder).

**2. MK4 repairs itself: no code needed.** `Auto Heal` is wrong (it heals neighbours that are `Healable`, never its owner). `Regenerate HP` (118) has no check for species or `Healable` [V code `RegenerateHitpointsAbility`, `DamageSystem.AdjustHpStunAndBleed`]. I put it on the MK4 shell through `Modifiers`, the way vanilla's `colossus^automed` gives it to its wearer [V]. It works at the **end** of the droid's own turn. [GAME] not seen yet.

**3. `mutations.json`, `eternal_flesh`:** seen, with your `regenerateStart` and `hitPointsPercent`. Please set `regenerateStart` to **10** (coordinator's decision; it is 6 now). My text says 10 Health at the start of each of his turns, and 10% less maximum Health.

## Built: ids and gates (final, files in `mods/_xo_next`)

| Engineering project | Gate (research) | Makes | Cost |
|---|---|---|---|
| `xo_droid_mk3` | `xo_droid_mk3` | actor `actor/combatant/mechanical/xenonauts/xo_droid_mk3`, shell, plasma gun, ammo | $240,000, 25 alloys, 18 alenium, 1 `corpse_xo_andron_elite` |
| `xo_droid_mk4` | `xo_droid_mk4` | `.../xo_droid_mk4`, shell, rail gun, ammo | $340,000, 40 alloys, 25 alenium, 1 `corpse_xo_andronx` |
| `xo_droid_mk3_wreckage`, `_mk4_wreckage` | same gates, plus one droid wreck of any model | the same droid | $165,000 / $255,000, no alien body |
| `xo_droid_lmg_plasma` | `xo_droid_mk3` | one gun for any droid, ammo | $80,000, 8 alloys, 10 alenium, 1 `xo_core_energy` |
| `xo_droid_lmg_rail` | `xo_droid_mk3` and `xo_rail_tech` | one gun for any droid, ammo | $110,000, 10 alloys, 12 alenium, 1 `xo_core_ballistic` |
| `xo_air_cannon_tier4`, `xo_air_missile_tier4`, `xo_air_torpedo_tier4` | `xo_air_plasma_weapons`, plus vanilla's tier 3 project | upgrades every weapon of that kind, once | $700,000 / $500,000 / $700,000 |
| `xo_air_reactor_plasma` | `xo_singularity_harness` | upgrades every Phantom H4 and Gemini H4, once | $900,000, 40 alloys, 80 alenium |
| `xo_serum_eternal_flesh` | `xo_genome_eternal` | 1 `item/xo_serum_eternal_flesh` | $40,000, 1 `corpse_eternal` |
| `xo_strip_dark` | `xo_antimatter_tech` | 1 `item/xo_core_anti` | 1 `item/weapon/alien_dark_weapon` |

**Augments are left out** (first on the cut list).

**Droids** (`tools/xo_power.py`, 15 tiles, armour 0 / 20 / 40, with their own gun). Measure: MARS with the plasma machinegun, 303 / 202 / 105.

| | HP | Shell | TU | Damage per turn | Mean of armour 0 and 20 against the MARS |
|---|---|---|---|---|---|
| MK3 | 160 | 32 | 62 | 263 / 234 / 161 | 1.0 x |
| MK4 | 200 | 40 | 62 | 309 / 309 / 270 | 1.2 x |

- 62 TU gives two **short** bursts with 8 TU left to turn or step. From 66 TU on a long and a short burst fit and the damage rises by about 26 %: do not raise it.
- MK4 repairs 20 HP at the end of each of its turns.
- MK4 is not unkillable. Turns until he falls, median, repair included (standing in the open at 15 tiles, attackers with elite stats, `xo_power.py` hit rates and the game's damage chain, offline): one Dark LMG 8 (without repair 5), one Mass LMG 10 to 12 (6), one Fusion rifle 15 (7), Dark LMG and Mass LMG together 4, one Dark LMG and two Dark rifles 2. Out of fire he is whole again after at most 10 turns; the shell is not repaired.

### For the tree agent
- `xo_droid_mk3` text: "two long bursts" is not true, please write "**two bursts** every turn". Add `build:item/weapon/xo_droid_lmg_plasma` and `xo_droid_lmg_rail` to its rewards (the rail gun also needs `xo_rail_tech`).
- `xo_singularity_harness`: change the grant to `build:item/aircraft_equipment/xo_reactor_plasma`. Text: "a Plasma Reactor for the Phantom H4 and Gemini H4: 20% more fuel, 7 more power, faster armour repair". "Power for heavier weapons" is not true: see the next section.
- Tier 4 missile and torpedo are now called **Heavy Fusion Missile** and **Heavy Fusion Torpedo**, because vanilla's tier 3 already has the names without "Heavy".
- Augments: take the row out, or leave it `planned:`.

### Why not vanilla's `reactor_plasma`
- The Reactor slot is `Hidden` and already holds `armor_passiveregen`, so the player cannot fit anything there [V]. It can only be changed by `UpgradeItemsEffect`, as vanilla does with the engines.
- `reactor_plasma` would take 25 points of armour and the armour repair away [V].
- +7 power alone does nothing: four Lances and full armour use exactly the 27 / 30 the H4 airframes have [V].
- So the two H4 airframes hold an item of their own (`xo_reactor_hp4`), and the project turns it into `xo_reactor_plasma`: fuel as the Fuel Pod, 3 armour every ten minutes, +7 power. The ordinary Phantom and Gemini are not touched.

### For the artists
Two pictures per droid are keyed by the new ArmorIDs and are on no list yet (copies of the `xo_droid` ones would do as a start):
- `texture/strategy/ui/paperdoll/armour/xo_droid_mk3^default^armour.png`, the same with `mk4`
- `texture/groundcombat/ui/item/corpse/mechanical^xenonaut^xo_droid_mk3^dead^default^default.png` and `^stunned^`, the same with `mk4`

## Final transporter

**Answer: 24 seats are safe on the endgame teleporter. Keep the crew factor 1.75.**

### One team or two
- `uoo_teleporter`: **the same seats twice, 16 soldiers, not 32.** Creating the team uses `TemplateRelationships`; `InventoryTemplate` is only the description of the inventory [V code `TemplateRelationshipsSystem`, `AlienGroundMission.CustomStrikeTeam.TryCreate`, `StrikeTeamSystem.GenerateStrikeTeamSlots`].
- The number of seats is the length of `StrikeTeamSlotPreferredPositions`, not `InventorySlotSize` [V code]. Always change both.
- **Trap:** `uoo_teleporter_endgame.json` has only the `InventoryTemplate` block. The block that counts comes from the parent `masters/strike_teams/default` (16) [V]. Patching the one visible block to 24 would change nothing. Do not patch the parent: base defence and the wreck site use it.

### How soldiers are placed [V code `GroundCombatInitialization`]
- One region per map, template `region/spawn/xenonauts/dropship`, `Number` 99. Each soldier stands at region position + seat position, also outside the region's tiles.
- The region accepts soldiers while one of its own free tiles is left. After that a soldier is **left out**: no other place, no error, only a hidden warning. His gear is lost and the result screen can throw (`NOTES.md`, "Big squads").
- Our DLL spawns seats outside the region first, so nobody is left out as long as the seats inside are not more than the tiles. No check for walls at the seat.

| Mission | Map | Region tiles | Free floor around it | 24 seats |
|---|---|---|---|---|
| UOO data raid | `uoo_dataraid_orbital_1`, `_2` | 4 x 4 = 16 | 5 x 6 | fit as 5 x 5 |
| UOO bridge | `wavedefence_uoo_bridge` | 4 x 4 = 16 | 5 x 6 | fit as 5 x 5 |
| Endgame part 1 | `endgame_surface` | 7 x 6 = 42 | open sand and road | **6 x 4, all inside** |
| Endgame part 2 | `endgame_underground` | random, see below | room of 6 x 7, empty | **6 x 4, all in the room** |

- Tiles and floor read from the map files in the game bundle (`map/groundcombat/authored/release/...json`) [V]: no wall, cover or alien spawn point on any of these cells.
- Part 2: the teleporter has no `DropshipID`, so the game picks one of None, Skyhawk, Dragonfly, Pegasus at random [V code]. None and Pegasus: 35 tiles; Skyhawk: 18; Dragonfly: 15. With a 6 x 4 block 20 / 18 / 15 seats are inside and 4 / 6 / 9 outside, always on the room's floor. This works in every case, with outside seats first.
- `endgame_teleporter_spawn.json` is only a floor tile with a picture. It does not decide the count.

### Launch screen
- The mission opens the **Armory list**, not the seat plan, the same screen the Pegasus uses with 24 seats [V code `AlienGroundMission.OnAssign`]. The rows hang in the screen's list with a `ScrollRect` [V code]; not looked at in game [?].
- The seat plan cannot be opened here: `ArmoryShowGoToAircraftEditor` is false [V]. Good, because the team's prefab `base_defence` has 15 places, against 20 and 42 on the Dragonfly and Pegasus prefabs [V]. Leave `StrikeTeamUIPrototype` alone.

### Part 1 to part 2 [V code `GroundCombatMission.MoveToNextMission`]
- The same team goes on, at once, with no screen between. Only survivors; seats of the dead stay empty. If nobody is left, part 2 does not start.
- **No healing:** current hit points become the maximum for part 2. Loadouts are refilled from what the team itself carries, not from the base. Half-empty magazines [?].

### Proposal
1. `uoo_teleporter_endgame.patch`, three changes:
   - `InventoryTemplate`, Crew slot: `InventorySlotSize` 24, positions x 0-5, z 0-3 (24 cells), `BoardParams` `[1, 6, 4, 1.0, 1.0]` (as on the dropships; the present 4 x 4 board is too small).
   - **add** a `TemplateRelationships` component with the same Crew and Cargo slots (copy its form from `uoo_teleporter.json`).
   - `StrikeTeamMechanicalMembersLimitPq.Limit` 16 -> 24 (rule "= seats"; `slice-5-spec.md` G still names vanilla's 4).
2. `balance/squads.csv`: a row for the 24 seats.
3. Reaches running campaigns too, unless the mission is already on the map: the team is created when the mission starts [V code].

| Normal | Vanilla | Now | 24 seats, x1.75 | 16 seats, x1.0 | 16 seats, x1.25 |
|---|---|---|---|---|---|
| Part 1, enemies / seats | 27/16 = 1.7 | 44/16 = 2.8 | **44/24 = 1.8** | 27/16 = 1.7 | 33/16 = 2.1 |
| Part 2 | 18/16 = 1.1 | 31/16 = 1.9 | **31/24 = 1.3** | 18/16 = 1.1 | 23/16 = 1.4 |

- With 24 seats the last fight is 9 % (part 1) and 15 % (part 2) denser than vanilla. Right for a finale.
- Fallback if 24 seats fail in game: 16 seats and factor **1.0** for `endgame_crew` and `endgame_crew_part2`. Totals Reduced / Normal / Increased / Excessive: 24 / 27 / 32 / 36 and 14 / 18 / 22 / 29. Factor 1.25 is the hard version: 29 / 33 / 39 / 44 and 18 / 23 / 28 / 37.

**Also worth a look, not asked:** the UOO missions are now denser than vanilla: data raid 27/16 = 1.7 (vanilla 16/12 = 1.3), bridge 29/16 = 1.8 (18/12 = 1.5). **20 seats** there (x 0-4, z 0-3, board `[1, 5, 4, 1.0, 1.0]`, both blocks) gives 1.35 and 1.45, vanilla's density. All 20 cells are free floor.

### Spawn points of the enemies (corrects scout-a, section 1: they can be read)
| Map | Points by target [V] |
|---|---|
| `endgame_surface` | General 244, Defender 271, Noncombatant 94, Spawner1-3 one each, Spawn1-3 three each |
| `endgame_underground` | General 74, Defender 46, CommanderGuard 14, Commander 5 |
| `wavedefence_uoo_bridge` | Patroller 55, General 29, Defender 16, CommanderNoncom 18, Commander 2, CommanderGuard 2, Spawner1-4 three each |
| `uoo_dataraid_orbital_1` / `_2` | General 88 / 81, Defender 55 / 49, Patroller 27 / 34, Commander 18 / 12, CommanderNoncom 18 / 14, Spawn1 8 / 8 |

Room for every crew of ours. The bridge has only two `CommanderGuard` points and no `Noncombatant`; the surface has no `Commander` and no `CommanderGuard`.

### In-game check (final test)
1. Operation Endgame: the soldier list shows 24 rows and scrolls.
2. Part 1: count 24 soldiers on the sand. Part 2: every survivor is in the start room.
