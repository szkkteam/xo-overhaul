# Slice 7 "Air War": scout data (vanilla fighters, UFOs, air weapons, wave schedule)

Tags: **[R]** read in the file named (checked by script or by reading the JSON). **[G]** guessed or inferred, not verified in game. Paths are under `reference/vanilla/` unless marked `mods/_xo_next/`.

## 0. Answer in short
- Vanilla has 4 player fighters (Falcon, Angel, Phantom, Gemini; in-game Gemini key is "Fury" [R, `template/strategy/aircraft/profiles/xenonaut/interceptor_tier3.json` NameFormatter `XENONAUT_FURYS`]) and 3 dropships. No new fighter needs a new hangar, fuel or upkeep system: all of it is data on the profile.
- Air weapons: 4 cannon tiers, 4 missile tiers, 4 torpedo tiers, 3 lances (plus unused tier-4 and lance-2 items). Tier-4 cannon, missile, torpedo and lance-2 have **no research or engineering project that unlocks them** in vanilla [R, grep of `template/strategy/projects`].
- Aircraft build time = an engineering project with a `engineering_durationN` master; the aircraft is spawned by `StartBuildAircraftEffect` / `FinishBuildAircraftEffect` keyed by the string `AircraftType` (for example `"Phantom"`) [R, `projects/engineering/aircraft_interceptor_tier2.json` ProjectFSM].
- UFO escorts are not a component of a UFO. They are a list of producers in a mission definition's `Participants`; the first producer leads and the rest escort [R, `data/strategy/mission_definitions/air_superiority/air_superiority^interceptor_escorts2.json`, `data/strategy/template_producers/interceptor^psyon.json`, `interceptor^escort^psyon.json`].
- Waves are scheduled by timeline files plus `OddmentTableEffect` weighted picks, and by anomaly activities with `SpawnChance` [R, `template/strategy/timeline/starting_pool/timeline_invasion.json`; cadence per entry [G]].

## 1. Player aircraft (all Xenonaut profiles)

Source profiles: `template/strategy/aircraft/profiles/xenonaut/` and `profiles/local/falcon.json`. Master chain: `masters/aircraft/aircraft.json` -> `masters/aircraft/xenonaut.json` (interceptors) or `masters/aircraft/xenonaut_dropship.json` (dropships). Values not set in a profile are inherited from the master [R].

Master defaults [R]: `aircraft.json` Fuel 100, ACArmor 0, HitPointRegenerate 0.04, ACManeuverPermitted true, ACEvasiveRollAutoActivate false, ACBattlefieldSize 30. `xenonaut.json` HitPoints 200, Speed 72, ACSpeed 0.5 (min 0.2 max 0.5), ACTurnAcceleration 1000, ACTurnSpeed 0-90, FuelConsumptionRate 1.6, FuelRefillRate 10, Expense 25000, AircraftCapacity 3, EquipmentCapacity 4, SellPrice 50000, RushReplaceCost 100000, PowerGeneration 0 (max 1000). `xenonaut_dropship.json` HitPoints 100, Expense 100000 [R].

| Aircraft (profile file) | Tier / role line | HP | ACArmor | ACSpeed (combat) | Speed (geoscape) | Fuel use /tick | Expense | SellPrice | RushReplace | PowerGen | Cash (meaning [G]) | Hardpoints (default loadout) | Unlock (research -> engineering) | Build: engineering progress points | Prefab / icon | Seats |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Falcon `interceptor_tier0.json` (`local/falcon.json` = in-game "Local Falcon") | tier 0 / start | 100 | 0 (inherit) | 0.5 (inherit) | 72 (inherit) | 1.6 (inherit) | 25000 (inherit) | 50000 (inherit) | 100000 (inherit) | 0 (inherit) | 200000 | 1 Plating (empty), 1 Cannon (Autocannon), 2 Equipment (Sidewinder) [R; see section 4 caveat] | starting pool `aircraft/starting_pool/interceptor_starting1.json` [R] | n/a | prefab `aircombat/actor/xenonaut/interceptor_tier0.prefab` (inherited from `masters/aircraft/aircraft.json`) [R]; combat icon `ui/aircombat/combatants/falcon_grey.png` [R] | 1 crew slot, 1 cargo slot [R] |
| Angel `interceptor_tier1.json` | tier 1 | 100 | 0 | 0.6 (0.25-0.6) | 144 | 1.75 | 100000 | 250000 | 120000 | 11 | 600000 | 4 Weapon (Autocannon, 3 empty), 1 Equipment (armor_tier1), 3 Engine (afterburner_evasiveroll_angel, armor_passiveregen, engine_angel_tier1) [R] | engineering `projects/engineering/aircraft_interceptor_tier1.json` (Cash 500000, needs empty hangar) [R]; old research `research/deprecated/aircraft_interceptor_tier1.json` not active [R] | `engineering_duration6` = 1000 [R] | prefab `aircombat/actor/xenonaut/interceptor_tier1.prefab` [R]; combat icon inherited `ac_combatant_interceptor_tier1.png` [R]; armory portrait `ui/aircraft/portrait/normal/interceptor_tier1.png` [R] | 1 crew, 1 cargo [R] |
| Phantom `interceptor_tier2.json` (Name `interceptor_tier2`, GeoscapeIcon Phantom) | tier 2 | 150 | 5 | 0.9 (0.35-0.9) | 240 | 1.4 | 150000 | 400000 | 250000 | 13 | 1000 (odd value [G]) | 4 Weapon (2 Autocannon, 2 empty), 1 Equipment (armor_tier1), 2 Engine (afterburner_evasiveroll_phantom, engine_phantom_tier1), 1 Reactor (armor_passiveregen) [R] | research `research/aircraft_interceptor_tier2.json` (needs `abstract_ufo_hull_plating` and `building_alenium_generator`, Logic Unlocks) [R]; engineering `engineering/aircraft_interceptor_tier2.json` (Cash 750000, alloys, alenium) [R] | `engineering_duration7` = 1350 [R]; research `research_duration6` = 45000 [R] | prefab `interceptor_tier2` inherits? [G]: profile has Prototype block; path not extracted (no `.prefab` in its text) ; combat icon `ac_combatant_interceptor_tier2.png` [R] | 1 crew, 1 cargo [R] |
| Gemini `interceptor_tier3.json` (Name `gemini`, key `XENONAUT_FURYS`) | tier 3 | 200 (inherit) | 12 | 1.2 (0.4-1.2) | 320 | 1.2 | 200000 | 600000 | 500000 | 16 | 200000 | 4 Weapon (2 Autocannon, 2 empty), 2 Equipment (armor_tier1 x2), 2 Engine (afterburner_evasiveroll_gemini, engine_gemini), 1 Reactor (armor_passiveregen); turn accel 999, ACAcceleration 0.5 [R] | research `research/aircraft_interceptor_tier3.json` (needs `abstract_advanced_alloys` and `abstract_alien_electronics`) [R; Any/All not read]; engineering `engineering/aircraft_interceptor_tier3.json` (Cash 1200000, alloys, alenium) [R] | `engineering_duration9` = 3350 [R]; research `research_duration7` = 50000 [R] | combat icon `ac_combatant_interceptor_tier3.png` [R]; armory portrait `interceptor_tier3.png` [R]; prefab `aircombat/actor/xenonaut/interceptor_tier3.prefab` [R] | 1 crew, 1 cargo [R] |
| Skyhawk `dropship_tier1.json` | dropship 1 | 100 (inherit) | 0 | 1.5 (0.25-2.0) | 75 | 0.25 | 100000 (inherit) | 150000 | - | 0 | 500000 | none (no hardpoints); 8 crew slots [R] | engineering `engineering/aircraft_dropship_tier1.json` (Cash 300000) [R] | `engineering_duration6` = 1000 [R] | strike-team UI prefab `components/armory/strike_teams/dropship_tier1.prefab` [R] | 8 crew [R] |
| Dragonfly `dropship_tier2.json` | dropship 2 | 1000 | 0 | (inherit 0.5?) [G] | 160 | 0.25 | 150000 | 250000 | - | 0 | 600000 | none; 10 crew [R] | research `research/aircraft_dropship_tier2.json`; engineering `aircraft_dropship_tier2.json` (Cash 500000) [R] | `engineering_duration7` [R] | strike-team prefab `dropship_tier2.prefab` [R] | 10 [R] |
| Pegasus `dropship_tier3.json` | dropship 3 | 1000 | 0 | 1.5 | 200 | 0.25 | 200000 | 500000 | - | 0 | 1000000 | none; 12 crew [R] | research `research/aircraft_dropship_tier3.json` (name "valkyrie"); engineering `aircraft_dropship_tier3.json` (Cash 1000000) [R] | `engineering_duration10` [R] | prefab `dropship_tier3.prefab` [R] | 12 [R] |

Notes:
- "Cash" on a profile is not a purchase price [G]: its values do not follow the engineering project costs. Treat as unknown.
- Expense = per-aircraft upkeep: the funding category is `Expenses/Aircraft` with `BasicExpenseModel` [R, `masters/aircraft/xenonaut.json`].
- Fuel: `Fuel` 100 max, refill 10, consumption per profile [R]. Range formula not read [G].
- Gemini's in-game name is a key lookup; exact text not read [G].

## 2. UFOs (alien profiles)

Source: `template/strategy/aircraft/profiles/alien/*.json`, parent `masters/aircraft/ufo.json` (base HP 350, ACSpeed 0.45, ACTurnAcceleration 2, ACTurnSpeed 0-20, `ACManeuverPermitted` false) [R]. Each profile's combat prefab is `aircombat/actor/alien/<type>.prefab` [R]. Loadouts: first half of the slot list (see caveat in 4) [R; approximate].

| UFO (profile) | UFOType / Name | HP | ACArmor | ACSpeed | TurnAccel / TurnMax | Size (GeoIcon) | Weapons (loadout, read) | Escort? |
|---|---|---|---|---|---|---|---|---|
| Fighter `fighter.json` | Fighter | 120 | 0 | 0.5 (0.25-0.75) | 30 / 60 | Very Small | Light Blaster (`ufo_fighter_beam`, 5 dmg, arc 8, range 3); Plasma Missiles (`ufo_fighter_missiles`, 25 dmg (20-30), arc 30, range 12, ammo 2, reload 5, AD 7); evasive roll; passive regen | leads or escorts (`template_producers/fighter^psyon.json`, `fighter^escort^psyon.json`) |
| Interceptor `interceptor.json` | Interceptor | 180 | 20 | 0.75 (0.5-1.15) | 1000 / 100 | Very Small | Heavy Blaster (`ufo_interceptor_beam`, 6 dmg, arc 15, range 3.5); Fusion Missiles (`ufo_interceptor_missiles`, 35 dmg (30-40), arc 30, range 12, ammo 2, reload 5, AD 10); evasive roll; passive regen | yes: `interceptor^psyon.json`, `interceptor^escort^psyon.json` |
| Defender `defender.json` (Name field says "fighter" [R]) | Defender | 160 | 15 | 0.6 (0.2-0.6) | 25 / 50 | Very Small | Defender Lance (`ufo_defender_antimissile`, 28 dmg, arc 40, range 6, reload 4, AD 9, anti-missile) ; passive regen | yes: `defender^escort^psyon.json` |
| Abductor `abductor.json` | Abductor | 350 (master, inherited) [R] | 45 | 0.9 | 0.35 accel | Medium | Medium Beam (`ufo_abductor_beam`, 10 dmg, arc 12, range 6); hunter-killer x3 (`ufo_hk_missiles_3ammo`) | no escort producer found [G] |
| Bomber `bomber.json` | Bomber | 400 | 20 | 0.85 | 1.5 / 12 | Large | Point Defense Beam (`ufo_bomber_beam`, 8 dmg, range 5); Fusion Artillery (`ufo_bomber_cannon`, 14 dmg (10-18), range 10, reload 3) | bomber escorts via mission defs (see section 5) |
| Cruiser `cruiser.json` | Cruiser | 500 | 40 | 0.8 | 0.5 / 15 | Large | Heavy Lance (`ufo_cruiser_beam`, 20-30 dmg, arc 5, range 12); Repeater Cannon (`ufo_cruiser_cannon`, 15 dmg, range 4.5) | yes (mission `ground_attack_cruiser_escorts`) |
| Destroyer `destroyer.json` | Destroyer | 160 | 20 | 0.4 | 1.5 / 15 | Medium | Light Cannon (`ufo_destroyer_beam`, 11 dmg, range 10); Light Beam (`ufo_destroyer_cannon`, 4 dmg, range 2.75) | - |
| Battleship `battleship.json` | Battleship | 850 | 100 | 1.05 | 0.35 / - | Enormous | Battleship Beam (`ufo_battleship_beam`, 24 dmg, range 15); heavy cannon (`ufo_battleship_heavy_cannon`, 19 dmg, range 9.5); swarm (`ufo_adv_hk_missiles_swarm`) | - |
| Harvester `harvester.json` | Harvester | 550 | 75 | 1.0 | 0.4 / 14 | Large | Wide Beam (`ufo_harvester_beam_shortrange`); Heavy Lance (`ufo_harvester_beam`); Advanced HK drones (`ufo_adv_hk_missiles`) | - |
| Observer `observer.json` | Observer | 250 | 15 | 0.75 | 0.2 / 15 | (none read) | Cutter Beam (`ufo_observer_beam_front`); HK drones (`ufo_hk_missiles`) | - |
| Scout `scout.json` | Scout | 120 | 10 | 0.45 (inherit) | 4.5 / 20 | (none read) | Cutter Beam (`ufo_scout_beam`, 8 dmg, range 7) | - |
| Mimic / Probe `mimic.json` (Name "Probe") | Probe | 100 | 0 | 0.45 (inherit) | 15 / 30 | Very Small | Probe Beam (`ufo_mimic_beam`, 6 dmg, range 4, RandomEnemy) | `mimic^default.json` |

Unchecked [G]: exact GeoscapeIconID for Abductor, Bomber, Cruiser, Destroyer, Battleship, Harvester (read as Medium/Large/Enormous from the listing above; not all double-checked).

Tutorial only: `alien/scout_tutorial.json` (HP 90, ACSpeed 0.45) with `ufo_scout_beam_tutorial`; referenced only by tutorial spawn tables [R].

## 3. Air weapons (vanilla + staging)

Damage/armour fields: `ACWeaponDamage`, `ArmourDestruction`, `ArmourPenetration` / `ACArmorPenetration`, `ACWeaponRange`, `ACWeaponArc`, `ACAmmo`, `ACWeaponReloadTime`, `ACMinWeaponRange`, `ACLockRange`. Projectile speed comes from `template/strategy/projectiles/*.json` `ACSpeed` (read).

Order of one hit [R, `docs/modding-format.md:151`, V code]: resistance by damage type, then armour minus penetration, then EMP. The armour loses `ArmourDestruction` after that hit.

| Weapon (item file) | Class | Damage (range) | AD | AP | Range | Arc | Ammo | Reload | Speed (projectile) | Who carries (default loadout) | Unlock (engineering project, research prereq, duration) | Sell |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Autocannon `cannon_tier1.json` | cannon (starting) | 4 | 0.5 | 1 | 3.0 | 20 | 200 | 0.25 | 10 (`xenonaut_bullet`) | Falcon, Angel, Phantom, Gemini [R] | starting | 12500 |
| Accelerated Cannon `cannon_tier2.json` | cannon | 6 | 1.0 | 5 | 3.0 | 20 | 200 | 0.25 | 10 | not default; loadout by project [G] | `aircraft_cannon_tier2` (Cash 250000, alloys; research `alien_weapons_magnetic`; dur3=460) [R] | 50000 |
| Gauss Blaster `cannon_tier3.json` | cannon | 10 | 1.5 | 10 | 3.0 | 20 | 200 | 0.25 | 10 | - | `aircraft_cannon_tier3` (Cash 500000; research `weapon_gauss_heavy`; dur4=600) [R] | 75000 |
| Fusion Cannon `cannon_tier4.json` (not renamed by staging) | cannon | 25 | 4.0 (0-4) | 5 (inherit tier2) | 3.0 | 20 | 200 | 0.25 | 10 | - | **none in vanilla** (no project references it) [R] | 0 [G] |
| Sidewinder `missile_tier1.json` | missile (light) | 20 (15-25) | 1 | 0 | 12 | 75 | 2 | 3 | 3 (`xenonaut_missile_light`) | Falcon default (2 in Equipment slots) [R] | `aircraft_missiles_all_tier1` (Cash 250000; research `aircraft_aerial_warfare`; dur2=325) [R] | 10000 |
| Alenium Missile `missile_tier2.json` | missile | 28 (24-32) | 2 | 0 | 12 | 75 | 2 | 3 | 3 | - | `aircraft_missiles_all_tier2` (Cash 350000; research `weapon_explosives_alenium`; dur5=760) [R] | 40000 |
| Fusion Missile `missile_tier3.json` | missile | 40 (35-45) | 3 | 0 | 12 | 75 | 2 | 3 | 3 | - | `aircraft_missiles_all_tier3` (Cash 750000; research `weapon_explosives_plasma`; dur6=1000) [R] | 60000 |
| Fusion Missile tier 4 `missile_tier4.json` | missile | 50 (46-55) | 4 | 0 | 12 | 75 | 2 | 3 | 3 | - | **none in vanilla** [R]. Staging renames it "Heavy Fusion Missile" [R, `mods/_xo_next/.../missile_tier4.patch`] | 0 |
| Skylance Torpedo `torpedo_tier1.json` | torpedo (heavy) | 45 (35-55) | 10 (5-15) | 15 (10-20) | 12 | 75 | 1 (inherit weapon.json) | 1.0 (inherit) | 4 (`xenonaut_missile_heavy`) | - | in `aircraft_missiles_all_tier1` [R] | 10000 |
| Alenium Torpedo tier 2 | torpedo | 68 (60-76) | 20 (15-25) | 25 (20-30) | 12 | 75 | - | - | 4 | - | `aircraft_missiles_all_tier2` [R] | 40000 |
| Fusion Torpedo tier 3 | torpedo | 90 (82-100) | 35 (30-40) | 35 (30-40) | 12 | 75 | - | - | 4 | - | `aircraft_missiles_all_tier3` [R] | 60000 |
| Fusion Torpedo tier 4 `torpedo_tier4.json` | torpedo | 140 (125-155) | 40 (35-45) | 45 (40-50) | 12 | 75 | - | - | 4 | - | **none in vanilla** [R]. Staging renames "Heavy Fusion Torpedo" [R] | 0 |
| Laser Lance `weapon_lance_1.json` | lance (beam) | 15 (12-18) | 3 | - | 6 (inherit lance) | 12 | 100 | - | none (beam) | - | `aircraft_lance_tier1` (Cash 300000; research `weapon_lasers_heavy`; dur2) [R] | - |
| Advanced Laser Lance `weapon_lance_2.json` | lance | 15 (inherit) | 3 | - | 6 | 12 | 100 | - | - | - | **none in vanilla** [R] | - |
| Fusion Lance `weapon_lance_3.json` | lance | 40 (35-45) | 8 | - | 6 | 12 | 100 | - | - | - | `aircraft_lance_tier3` (research `weapon_plasmas_heavy`; dur3) [R] | - |

Staging `mods/_xo_next` air weapons [R]: `cannon_tier4.patch`, `missile_tier4.patch`, `torpedo_tier4.patch`, `fuel_pod.patch` change only names, Portrait and an added ACUIPortrait. **No damage, armour or range value is changed by the staging air weapon patches.** Staging adds `xo_reactor_hp4.json` (child of `armor_passiveregen`) and `xo_reactor_plasma.json` (PowerGeneration 7, fuel +20 modifier, ArmorRepair) [R].

UFO weapons (alien side; fire arc/range read): see table in section 2. Key ones: Plasma Missiles (fighter) 25 dmg range 12; Fusion Missiles (interceptor) 35 dmg range 12, AD 10; Hunter Killer drones x6 (`ufo_hk_missiles`) 32 dmg range 10, AD 15, ammo 6.

Armour handling: plating items are `armor_tier1..4` (Ablative, Alloy, Reinforced, Shielded) with `ArmorRepair` on tiers 2-4 [R]; the per-aircraft armour is `ACArmor` on the profile [R].

Who can carry: slots are typed (`Weapon`, `Equipment`, `Engine`, `Reactor`, `Plating`, `Cannon`, `Beam`). Items declare `HardpointType` ("Weapon" inherited from `masters/items/aircraft/weapon.json` for Autocannon and missiles, `Beam` for all UFO weapons) [R]. **Open:** Falcon has missiles in `Equipment` slots, but missiles inherit HardpointType `Weapon`. The rule that lets a missile sit in an Equipment slot is not read [G/unresolved].

## 4. How a new aircraft is defined end to end

Smallest clone of an interceptor (vanilla example: **Angel**, `interceptor_tier1`) [R]:

1. `template/strategy/aircraft/profiles/xenonaut/<new>.json` — Parent `ST-::-masters/aircraft/xenonaut.json`; sets `XenonautAircraftType` (in-game name key), `NameFormatter` (`{XenonautAircraftType}-{XENONAUT_...}`), `GeoscapeIconID`, `Expense`, `FuelConsumptionRate`, `HitPoints`, `ACArmor`, `ACSpeed`, `Speed`, `PowerGeneration`, `Portrait`, `ACUIPortrait`, `InventoryTemplate` (16 hardpoint slot entries, the first 8 with the default loadout), `AircraftFSM`, `UnlockedFSM`. [R]
2. Item files used in the loadout: `item/aircraft_equipment/cannon_tier1.json`, `armor_tier1.json`, `afterburner_evasiveroll_angel.json`, `armor_passiveregen.json`, `engine_angel_tier1.json`. [R]
3. Engineering project `template/strategy/projects/engineering/aircraft_interceptor_tier1.json` — its `ProjectFSM` InProgress/Finished effects `StartBuildAircraftEffect` / `FinishBuildAircraftEffect` with `AircraftType` string = `"Angel"` [R, pattern read on tier2]. Also `Prerequisites`, `Portrait` `ST-::-ui/engineering/interceptor_tier1.png`, `SortCategoriesReference`. Duration `masters/projects/engineering/engineering_durationN.json`. [R]
4. Research project if gated: `template/strategy/projects/research/aircraft_interceptor_tierN.json` (Prerequisites only, `research_durationN`). [R]
5. Icon / portraits (loose PNG, not bundle): combat `ui/aircombat/combatants/ac_combatant_*.png`; armory portrait `ui/aircraft/portrait/normal/*.png`; building `ui/aircraft/building/normal/*_hangar_h.png` + `_v.png` and `cons/` variants; engineering `ui/engineering/*.png`. [R]
6. Combat model: `aircombat/actor/xenonaut/<name>.prefab` — a Unity prefab, **not** a template. It comes only from an AssetBundle built in Unity 2022.3.62f2, or a reuse of an existing prefab path. [R for path; bundle rule per CLAUDE.md]
7. Strike team / hangar UI: `components/armory/strike_teams/interceptor_tierN.prefab` (`StrikeTeamUIPrototype`) and `StrikeTeamIcon` (optional on Angel). [R]
8. Sounds: aircraft launch `sfx/launch_aircraft.ogg`, disband `sfx/decomission_aircraft.ogg`, destruction `sfx/aircombat/explosion/explosion_distant.ogg` (from `masters/aircraft/aircraft.json`); weapon fire `sfx/aircombat/fire/aircombat_cannon_t1_burst_01..10.ogg` (cannon_tier1). [R]
9. Localization: `Name`/`Description` plain or `LocalizableGUID` (ours: plain). Xenopedia entry `common/xenopedia_entries/xenopedia_interceptor_tierN.json` [R, file exists].
10. Starting or purchase pool: `strategy/aircraft/starting_pool/interceptor_starting1.json` [R]. Not needed for a buildable clone.

Caveat: the slot list shows 16 entries per interceptor profile; the second 8 have no item. Read as a duplicate prototype block [G].

## 5. How UFO waves are scheduled, and where to add an escort wing or a UFO type

Schedule files [R]:
- `template/strategy/timeline/starting_pool/timeline_invasion.json`: one top-level `Timeline` event (Tock clock, Offset 00:00:00, interval effectively never), whose `OddmentTableEffect` tables pick missions by weight. 881 `CreateMissionEffect` entries in total; the escort missions appear in tables with weight 1.0 each [R]. Cadence per table [G].
- `template/strategy/timeline/timeline_phase5_pre_endless.json`: 6 fixed `PqClockStepEffect`s at day offsets 6.04 (ground_attack_harvester), 15.07, 26.02, 26.03, 37.17, 37.17:50 (ground_attack_battleship), then an endless-war flag at 48.12:50 [R].
- `template/strategy/timeline/endless_war_pool/endless_war.json`: six `ADelegateEffect`s at offsets 0, 10, 20, 30, 40, 50 (minutes-form strings) with 2 escort missions in the first ([R]: interceptor_escorts2, battleship at 0; infiltration_harvester_escorts at 20). Unit of the offset [G].
- Anomaly activities (air superiority / bombing / ground attack sightings): `template/strategy/masters/activities/anomalies/airsuperiority.json` and `activities/anomalies/airsuperiority_*.json` with `SpawnChance` 0.979, `CapSpawns` 10 [R].

Escort mechanics [R]: mission definitions live in `reference/vanilla/data/strategy/mission_definitions/<family>/<name>.json`. Their `Participants` is a list keyed by side (`"alien"`); each element carries `value`: a list of `ar_ITemplateProducer` references, first = lead, rest = escort. `interceptor_escorts2` = `interceptor^psyon` + 2 x `interceptor^escort^psyon`. Each producer (`data/strategy/template_producers/*.json`) holds `templateRef` (an alien profile), `quantity`, and a crew block (species `psyon`, `combatantMeta` FullRecover,NoExperienceGain,NoMedalGain) [R].

Where to add an escort wing: add a producer JSON in `data/strategy/template_producers/` (clone `interceptor^escort^psyon.json`), then list it in a mission definition's `Participants` (new file under `data/strategy/mission_definitions/air_superiority/`), then add the new mission to an `OddmentTableEffect` in `timeline_invasion.json` (or to `endless_war.json`), and/or add an anomaly activity. [R for the structure; the exact override path in the mod is [G]]

Where to add a new UFO type: clone `template/strategy/aircraft/profiles/alien/<type>.json` (Parent `masters/aircraft/ufo.json`, set `UFOType`, `ACArmor`, `HitPoints`, loadout), add a producer, reference it from a mission definition, and add a `CrashSiteMissionDefinition` (`crash_site/crash_site^<type>.json`, not extracted [G]). A ground blueprint for landing exists in `template/groundcombat/blueprints/common/ufos/exports/` (for ufo_abductor, battleship, cruiser, gunboat, harvester, observer, scout) [R, folder list].

## 6. Unused in vanilla that fits

Zero references in vanilla (`template/` + `data/`) [R, reference scan]:
- Items: `cannon_tier4` (Fusion Cannon, dmg 25), `missile_tier4`, `torpedo_tier4` (Fusion Missile 50 / Fusion Torpedo 140), `weapon_lance_2` (Advanced Laser Lance), `engine_tier2`, `reactor_alenium`, `reactor_basic`, `reactor_plasma`, `ufo_harvester_beam_turret`, `ufo_hk_missiles_double`.
- Profiles: `profiles/xenonaut/testing/interceptor_tier1_cannonmissiles.json` (Angel with cannon + missiles, testing only), `research/deprecated/aircraft_interceptor_tier1.json` (old Angel research).
- Projectiles: none unused (all 10 referenced by items) [R].

Partially used: `engine_phantom_tier2` (only in `aircraft_engineupgrade_phantom.json`) [R]; `missile_tier1_tutorial` (tutorial only); `ufo_scout_beam_tutorial`; `interceptor_tutorial` (tutorial only).

Not read: sprites and prefabs (`ui/aircombat/weapons/*`, `aircombat/actor/*`, `aircombat/ac_projectile_*`) are not in the template extract; they live in bundles [G for "unused in art"]. Check the texture folder for unused `ac_combatant_*` PNGs before ordering new art [not done].

## 7. Caveats and open questions
- Build cost in engineering projects is `Cash` plus item costs; per-item buy price in the armoury/store was not read [G].
- `ProgressPoints` of `engineering_durationN` converts to days through the engineering rate (not read) [G].
- Phantom profile has `Cash` 1000 and `Expense` 150000: odd values, meaning unknown [G].
- Falcon's "Equipment" slots hold missiles while missiles inherit `Weapon` HardpointType; rule unresolved [G].
- Slot list counts: first-half approximation for alien profiles [G].
- Escort composition for `ground_attack_cruiser_escorts` and `bombing_run_bomber_interceptors` was not traced producer by producer (9 and 3 producer refs in the file) [G].
- Scout did not read the existing `docs/design/slice-7-handoff/scout-xdivision.md`; not needed for vanilla facts.

## 8. Follow-up from the coordinator (questions 3-6 and the escort table)

### Q3. Which rule lets a missile sit in the Falcon's Equipment slot?
- **Read, decompiled code:** the move/fit check is `CanAddToSlotCommon` in `reference/decompiled/Assembly-CSharp/Xenonauts.Common.Systems/InventorySystem.cs:~455-490`. It tests only two things: (a) `InventorySlotType` overlap (lines 477-481); (b) `HardpointType` overlap, but only if both sides are non-null (lines 477-485). `Overlaps` is a bitset intersection (`Common.Util/DataLoadedEnum.cs:269-272`).
- Falcon's slots are `HardpointType` = `Equipment` [R, `interceptor_tier0.json`]. Missiles inherit `HardpointType` = `Weapon` from `masters/items/aircraft/weapon.json` [R]. `Weapon` ∩ `Equipment` = ∅, so a player move of a missile into that slot is **rejected**.
- Why the Falcon still holds one: the vanilla loadout is written into the template as a pre-filled `InventoryLink`. That path does not run the move check [G, not traced in code].
- Net rule: a missile fits only a slot whose `HardpointType` includes `Weapon`. The Falcon's two missile slots are therefore a template exception, not a fit. Do not copy that pattern for a new airframe.

### Q4. Can one weapon fire at two targets by data?
- **Yes, by `ACAttackMode` = `AllEnemies`** [R, `ACSimulator.cs:536-578`]. Targets = every enemy in range that `CanTarget`. `SimulateProjectileAttack` runs for each target. `TargetOrClosestEnemy` and `TargetEnemy` give one target; `RandomEnemy` picks one at random (`RandomlyPick(1)`).
- Each target costs ammo: `DeltaAirCombatAmmo(-1)` runs per shot, and the shot count is `Min(ability.Shots, ammo)` per target call. So AllEnemies spends ammo once per target, and ammo is not re-checked between targets [R, lines 556-570; observed behaviour, not game-tested].
- The AI pilot path uses the same branches (`ACAIBaseBehaviour.cs:157-190`) [R].
- Caveat: `ACSimulator` is the auto-resolve path. The live fight was not traced.
- Vanilla users of AllEnemies (read from the item files): `ufo_abductor_cannon` (Medium Beam) and `ufo_cruiser_cannon` (Point Defense Cannon). `ufo_mimic_beam` uses RandomEnemy [R].

### Q5. Does a shot-down escort leave a crash site, and which field stops it?
- **Only the squadron leader creates a site** [R, `Xenonauts.Strategy.Systems/AlienSquadronSystem.cs:81-120`]. The handler runs when the squadron enters `Crashed` (registered at line 45). It reads `squadronLeader.AircraftMeta()` only. Non-leader members (escorts) are never tested. Their cargo goes into the leader's site (line 90-98) or into the wreckage (line 115-130).
- Field that decides: `AircraftMeta` on the leader's profile. `GenerateCrashSite` gives a crash site (copy of `CrashSiteMissionDefinition`, line 98-106). `GenerateWreckageSite` gives a wreckage site (line 115+). Neither flag gives nothing.
- Ocean biome stops both (`squadron.Biome().Overlaps(Biome.Ocean())`, line 85).
- Retaliation strips the crash flag: `RetaliationMission.cs:216-218` removes `GenerateCrashSite` and adds `GenerateWreckageSite` [R].
- An escort killed alone (not the leader): the code path for a lone escort was not traced [G].

### Q6. Are mission definitions and aircraft profiles read fresh on load, or copied into the save?
- **Saves hold instances, not templates.** `SaveGame` stores `worldData` (the ECS world as `fsData`), `activeContentPacks` and `assetsCommitHash` [R, `Common.Content.DataStructures/SaveGame.cs:54-62`]. Existing aircraft, squadrons, timeline state and fired PQs are therefore saved copies.
- **Definitions are resolved from content at use.** Crash sites call `CrashSiteMissionDefinition().Get().Copy()` at the moment of the crash (`AlienSquadronSystem.cs:~95`). Timeline `CreateMissionEffect` holds a `DefinitionRef` path, so a new definition file applies when the effect next fires [R].
- Template-to-entity expansion (`TemplateRelationshipsSystem.cs:28-45`) runs when relations are set up. Whether it re-runs on load is not confirmed [G].
- Docs agree: `mods/_xo_next/README.md:108` says a running campaign gets new entries on load, and "other changes to things the campaign already has reach it only in part" [R, docs]. Consistent with: changed profile values reach existing aircraft only through what the save copies; new definitions reach it fully.

### Escort-bearing mission definitions (all 65 in `reference/vanilla/data/strategy/mission_definitions/`)
Counts per wing = escort aircraft per leader variant (Participants list has one element per species: psyon, sebillian, wraith; leader names repeat). Timeline: **T** = `timeline_invasion.json` odds table (Tock clock, weight 1.0; no fixed day in the file); **E** = `endless_war.json` (fixed offset, 0-50 min strings); **N** = not in the three timelines read; reached by another path (anomaly or UFO-mission type) [G]. "Day" is not derivable from the file for T entries; the gates parsed as 0.01-0.03 units are not reliable. Treat T as "available from the campaign start, odds-weighted" [G].

| Mission (family/name) | UFO class (leader) | Escorts per wing | Escort types | Timeline |
|---|---|---|---|---|
| air_superiority/defender_escorts | Defender | 2 | Fighter (escort) | T |
| air_superiority/fighter_1defender | Fighter | 1 | Defender (escort) | T |
| air_superiority/fighter_1mimic | Fighter | 1 | Mimic | N |
| air_superiority/fighter_2mimic | Fighter | 2 | Mimic | T |
| air_superiority/fighter_escorts | Fighter | 2 | Fighter (escort) | T |
| air_superiority/fighter_escorts2 | Fighter | 1 | Fighter (escort) | T |
| air_superiority/interceptor_1defender | Interceptor | 1 | Defender (escort) | N |
| air_superiority/interceptor_2fighters | Interceptor | 2 | Fighter (escort) | T |
| air_superiority/interceptor_2mimic | Interceptor | 2 | Mimic | T |
| air_superiority/interceptor_escorts | Interceptor | 1 | Interceptor (escort) | T |
| air_superiority/interceptor_escorts2 | Interceptor | 2 | Interceptor (escort) | T and E (E at 0 min) |
| air_terror/destroyer_tier3_2mimic | Destroyer | 2 | Mimic | N |
| air_terror/destroyer_tier3_fighter_defender | Destroyer | 2 | Defender, Fighter (escorts) | T |
| air_terror/destroyer_tier4 | Destroyer | 2 | Defender | N |
| retaliation/battleship_escorts | Battleship (retaliation) | 2 | Interceptor | N |
| retaliation/cruiser_escorts | Cruiser (retaliation) | 2 | Interceptor | T |
| retaliation/destroyer_escorts | Destroyer (retaliation) | 2 | Fighter, Mimic | T |
| ufo/bombing_run_bomber_1defender | Bomber | 1 | Defender | T |
| ufo/bombing_run_bomber_1fighter | Bomber | 1 | Fighter | N |
| ufo/bombing_run_bomber_1interceptor | Bomber | 1 | Interceptor | T |
| ufo/bombing_run_bomber_1mimic | Bomber | 1 | Mimic | N |
| ufo/bombing_run_bomber_2defender | Bomber | 2 | Defender | T |
| ufo/bombing_run_bomber_2mimic | Bomber | 2 | Mimic | N |
| ufo/bombing_run_bomber_escorts | Bomber | 2 | Fighter | T |
| ufo/bombing_run_bomber_interceptors | Bomber | 2 | Interceptor | T |
| ufo/ground_attack_battleship_2interceptor | Battleship | 2 | Interceptor | N |
| ufo/ground_attack_cruiser_1fighter | Cruiser | 1 | Fighter | T |
| ufo/ground_attack_cruiser_1interceptor1defender | Cruiser | 2 | Interceptor, Defender | N |
| ufo/ground_attack_cruiser_2defender | Cruiser | 2 | Defender | T |
| ufo/ground_attack_cruiser_2fighter | Cruiser | 2 | Fighter | T |
| ufo/ground_attack_cruiser_escort | Cruiser | 1 | Interceptor | T |
| ufo/ground_attack_cruiser_escorts | Cruiser | 2 | Interceptor | T |
| ufo/ground_attack_destroyer_1defender | Destroyer | 1 | Defender | T |
| ufo/ground_attack_destroyer_1fighter | Destroyer | 1 | Fighter | T |
| ufo/ground_attack_destroyer_1mimic | Destroyer | 1 | Mimic | T |
| ufo/ground_attack_destroyer_2fighter | Destroyer | 2 | Fighter | T |
| ufo/ground_attack_destroyer_2mimic | Destroyer | 2 | Mimic | T |
| ufo/infiltration_abductor_1defender | Abductor | 1 | Defender | N |
| ufo/infiltration_abductor_1fighter | Abductor | 1 | Fighter | T |
| ufo/infiltration_abductor_1interceptor | Abductor | 1 | Interceptor | N |
| ufo/infiltration_abductor_2defender | Abductor | 2 | Defender | T |
| ufo/infiltration_abductor_2fighter | Abductor | 2 | Fighter | N |
| ufo/infiltration_abductor_2interceptor | Abductor | 2 | Interceptor | T |
| ufo/infiltration_harvester_2defender | Harvester | 2 | Defender | T and E |
| ufo/infiltration_harvester_escorts | Harvester | 2 | Interceptor | E (20 min) |
| ufo/infiltration_observer_1defender | Observer | 1 | Defender | T |
| ufo/infiltration_scout_escorts | Scout | 2 | Fighter | N |
| ufo/research_mimic_escort | Mimic (lead) | 2 | Mimic | T |
| ufo/research_mimic_escorts | Mimic (lead) | 3 | Mimic | T |
| ufo/research_observer_1defender | Observer | 1 | Defender | N |
| ufo/research_observer_1fighter | Observer | 1 | Fighter | T |
| ufo/research_observer_1interceptor | Observer | 1 | Interceptor | T |
| ufo/research_observer_1mimic | Observer | 1 | Mimic | N |
| ufo/research_observer_2defender | Observer | 2 | Defender | T |
| ufo/research_observer_2fighter | Observer | 2 | Fighter | T |
| ufo/research_observer_2mimic | Observer | 2 | Mimic | N |
| ufo/research_observer_escorts | Observer | 2 | Interceptor | T |
| ufo/scouting_scout_1defender | Scout | 1 | Defender | T |
| ufo/scouting_scout_1mimic | Scout | 1 | Mimic | N |
| ufo/scouting_scout_2mimic | Scout | 2 | Mimic | N |

Notes:
- "Mimic" is a UFO class (Probe), not a fighter. Counted as an escort here; drop it if the spec means only fighter-class escorts.
- Missions with **no** escort are excluded (for example `air_superiority/fighter`, `ufo/research_mimic`); the list is escort-bearing only.
- Rows marked N may still spawn through the anomaly path; that path was not traced [G].
- Section E of the spec should patch the **T** and **E** rows first (those are what the timeline draws).

### Summary for the spec
- Q3: fit = InventorySlotType overlap AND HardpointType bitset overlap; missile in Equipment is a pre-filled template exception (InventorySystem.cs:477-485).
- Q4: AllEnemies = multi-target, ammo spent per target (ACSimulator.cs:536-578).
- Q5: only the leader's AircraftMeta decides a site; Ocean and missing flags stop it (AlienSquadronSystem.cs:81-120).
- Q6: saves hold instances (SaveGame.worldData); definitions and profiles are read from content when used (AlienSquadronSystem.cs `.Get().Copy()`).
