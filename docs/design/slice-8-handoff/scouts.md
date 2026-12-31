# Slice 8: answers to the scout questions

One section per question, `## <number>`: answer in one line, then evidence with file:line, then what it means for the build. Append only your own sections.

# From the C# reviewer (1, 4, 6, 10), 2026-12-22, by reading

Paths: D = `C:/workspace/xenonauts-mods/reference/decompiled/Assembly-CSharp/`, V = `C:/workspace/xenonauts-mods/reference/vanilla/template/groundcombat/`

## 1
**The spawned effect is the attacker; the thrower is lost.**
- Spawning passes on only position, footprint and damage type (D`Xenonauts.GroundCombat.Abilities/ExplosionDamage.cs:423-429`). The damage then uses `Origin ?? effect` (D`Xenonauts.GroundCombat.Systems/DamageEnvironmentEffect.cs:49`). Only the delayed and proximity grenades set `Origin`, in code (`DelayedGrenadeAbility.cs:57`, `ProximityGrenadeAbility.cs:62`).
- Kill credit: an attacker without a team is Neutral (D`Common.Mechanics.Factions/FactionEntityExtensions.cs:37-44`), so no kill or XP (D`Xenonauts.GroundCombat.Systems/GCExperienceSystem.cs:122-142`) and no friendly-fire mark (`:143-156`).
- Morale: comrades and enemies react to the death as usual (D`GroundCombat.Systems/MoraleSystem.cs:280-295`); only the killer's own bonus is missing (`:299-338`).
- Civilians: the result counts dead civilians without asking who killed them (D`Xenonauts.GroundCombat/GroundCombatOutcome.cs:135-137`; abduction: D`Xenonauts.Strategy.Data.Missions/AbductionMission.cs:59-66`). I did not trace the terror mission's own penalty.
- The effect deletes itself before the death is processed. The conflict keeps the old reference (D`Xenonauts.GroundCombat/BaseConflict.cs:46-57`). I found no crash by reading, but no vanilla effect I read kills and deletes itself: put it on the test list.
- Build: accept "no kill for the caller" and say so in the item text. Credit would need code that carries `Origin` through every step.

## 4
**No. The field is never applied.**
- `SingleTargetDamage.Apply` (D`Xenonauts.GroundCombat.Abilities/SingleTargetDamage.cs:90-305`) handles direct, stun, suppression, EMP and armour, never `morale`. Only AI scoring reads it (`:362`, D`Xenonauts.GroundCombat.AI.Layers/HazardLayer.cs:142`). All 66 vanilla values are 0.
- What changes morale: events (`MoraleSystem.cs:478-485`), Focus Mind +30 (D`Common.Boards.System/FocusMindAct.cs:76`), Mesmerize (`MesmerizeAbility.cs:142`). Each HP lost costs 1 point, each HP healed gives 1 (`IReceivedDamage` / `IReceivedHealing` in the player master).
- Panic is one moment. The check runs at the end of the owner's TurnBegin when morale is below 50 (`MoraleSystem.cs:98-185`). Panic sets TU to 0 and gives the free +30 (D`Common.Boards.System/PanicAct.cs:42,61-65`). TU return at the next TurnBegin (D`Xenonauts.GroundCombat/GroundCombatLogicSystem.cs:443-456`).
- Flee makes the player's soldiers drop their weapon (`FleeAct.cs:73-86`). Odds flee : panic : berserk are 1 : 2 : 1 (`GroundCombatConstants.cs:1993`).
- Whistle: code gives morale and some TU back. To know who broke this turn, note it when PanicAct or FleeAct runs.
- Blood cloud: `suppression` works as data. Real morale loss needs code. Untested data route: `AddComponentEnvironmentEffect` with a fixed `Morale`; it overwrites the value, no vanilla file uses it, and with trigger `Enter` it would also hit tiles.

## 6
**Yes, two ways.**
- `ExplosionVector.SpawnOnExplosion` on the ammo (D`Xenonauts.GroundCombat.Components/DamageVectorComponent.cs:96-119`): use this for the mortar. Models: V`item/ammo/vehicle_smokelauncher.json` with V`item/weapon/vehicle_smokelauncher.json` (arc trajectory).
- `SingleTargetVector.SpawnOnImpact` (`:24-57`): V`item/ammo/alien_biter_clip.json`. It spawns nothing if the thing hit takes no damage (`SingleTargetDamage.cs:94-97`).
- Do not put `spawnOnImpact` inside an explosion's inner damage: it would spawn once per object hit (`ExplosionDamage.cs:126-156`).
- `Quantity`: the first tile of the list is always taken, the rest are random (`:296-310`). Blocked or occupied tiles are then dropped (`:339-346`, `:353-369`), so N is a maximum. `SpawnAsGas` avoids the "occupied" filter.

## 10
**Fighting costs the time, not the number of aliens. No single setting.**
- Logs, alien phase, "normal speed": 29 aliens 15 s, 31 aliens 20 s; 34 aliens in a fight 172 s, 42 aliens 110 s, 44 aliens 92 s. Turns with one living alien listed: 10-65 s (`player_xo_enemies.log:1070-1506`, `1908-2277`).
- The number is real seconds x 3 (`mods/xo_autotest/src/AutoTest.cs:411`, `Crews.cs`, `TurnEnds`). Computing does not speed up with `timeScale`, so its share is counted three times.
- Already skipped when unseen: steps (D`Common.Boards.System/MovementAct.cs:482-489`, `MoveAnimationAct.cs:349-363`) and crouching (`CrouchAct.cs:47,81-88`).
- Not skipped: shots play their full animation (`FirearmAbility.cs:255-276`); turning takes 0.05 s per 45 degrees (`TurnAct.cs:21,185`).
- Shown on purpose: 2 s per visible death, 1 + 2 s per delayed grenade, 1 + 1.5 s per morale break (`GroundCombatConstants.cs:155-208`).
- Computing in contact: every reachable tile x attack x known enemy (`AttackLayer.cs:201-315`), and an attack search after each step, seen or not (`CombatantAttackAIBehavior.cs:131-143,403-417`). Its share is not measured.
- Smallest place, if wanted: one code switch that raises `Time.timeScale` in the alien turn and returns to 1 on `TrackingHiddenActionEvent.Started`. Deaths and reaction fire do not send that event and need their own reset. The harness already plays turns at 3x. The gain is small, because unseen turns are already short.
- When live tests resume: play one saved fight at speed 1 and at 3. That separates computing from animation and decides what slice 9 should do.

# From the enemies agent (7), 2026-12-22, by reading

Paths as above; S = `C:/workspace/xenonauts-mods/reference/vanilla/template/strategy/`

## 7
**Number and loadout stand in C# code, not in data. Only terror sites change with the war, and by finished research plus 30 days, not by date. Kills of locals are nobody's of ours.**
- Table: D`Xenonauts.Strategy.Data/TemplateProducers.cs:127` (`LOCAL_FORCES_PRODUCER`). The first matching row wins (`ConditionalTemplateProducer.cs:33`), biome rows stand before mission rows.
| Site | Soldiers | Loadout `human^local_forces^soldier^…` |
|---|---|---|
| abduction, VIP, capture resources, alien base, orbital, **our own base** | 0 | - |
| arid, desert (every mission type there) | 1 | `civilian_rifle_soviet`, `civilian_pistol` |
| dockyard, boreal, tropical (every mission type there) | 2 | civilian rifle, shotgun, pistol, one of each of two |
| other crash sites and raids | 1 | `civilian_shotgun`, to the end of the war |
| terror, western or soviet town | 2-3 rifles + 1 machine gun = 3-4 | `weapon1_armour1_*` ballistic |
| the same, 30 days after `weapon_gauss` is finished | same | `weapon2_armour1_*` **laser** |
| the same, 30 days after `weapon_plasmas` is finished | same | `weapon3_armour1_*` **gauss** |
- **Corrected the same day:** the table's upper number is never reached. `RandomInt` calls `Next(min, max)`, which leaves out `max` (D`Common/RangeExtensions.cs:108`, D`RandomGenerators/MersenneTwister.cs:156-166`). A row "2 to 4" gives 2 or 3, "1 to 2" gives 1. The same holds for civilians: terror sites 8-9.
- Too few spawn places: the soldier is left out with a log warning, no crash (D`Xenonauts.GroundCombat/GroundCombatInitialization.cs`, `SpawnActorsForPlayer`).
- Delay: D`Xenonauts.Strategy/StrategyConstants.cs:1638`; project names `:899-900`. In our tree `weapon_gauss` opens on day 194 and `weapon_plasmas` on day 274 (`xo_tree.py show`), so laser comes after day 224 and gauss after day 304, plus research time.
- Files for `weapon4_*` (plasma) and for `armour2`, `armour3` exist in S`loadout/combatant/`. No row of the table names them.
- AI: the actor brings its own weights, `default` / `range_retreat` / `flee`, and the tactic `never_patrol` (V`masters/actor/combatant/human/local_forces/local_forces.json`). They shoot like aliens and do not wander. No squad ids, so no groups. 40 HP, accuracy 40, 60 TU.
- Aliens value a hit on them at 0.75 of a hit on us, unarmed civilians 0.5 (D`Xenonauts.GroundCombat/GroundCombatConstants.cs:1619-1622`): they do work as bait.
- Turn order: we, then locals and civilians, then aliens. In base defence aliens, locals, we (D`Xenonauts.GroundCombat/GroundCombatLogicSystem.cs:367-384`).
- Kills: history and XP go to the local himself (D`Xenonauts.GroundCombat.Systems/GCExperienceSystem.cs:118-150`). Our soldiers get no kill, XP or medal progress. The alien still counts as dead in the result (`GroundCombatOutcome.cs:132`).
- Their own gear cannot be recovered (`itemsAreRecoverable: false`, D`Xenonauts.GroundCombat/StrategyToGCMissionStartParameters.cs:119`).
- Their deaths: the counts are read only by the result screen (D`Xenonauts.Strategy.UI/GroundMissionResultAllElement.cs:144-150`); I found no other reader in C# and none in the data by name. I did not trace the terror mission's own penalty either.

**For the build**
- WP 5 is not "data": data can only change what is inside the named loadout files. A new stage, a gate on `xo_liaison` or soldiers in base defence need a small code part. The table is a public list, so rows can be put in front of it at start; no patch of game code, nothing in the save.
- The spec contradicts itself in E: "base-defence sites get local soldiers" and "numbers stay vanilla's" (there it is 0), and "groups of three" does not fit the single man at crash sites. Proposal in `enemies.md`.


# From the art engineer (5), 2026-12-22, by reading and by Unity renders of the vanilla prefabs (nothing seen in the game)

Paths: D as above, P = `prefab/groundcombat/`. Sheet: `C:/workspace/xenonauts-mods/art/xo_slice8_fx/renders/marked_tile_candidates.png` (default zoom, real tiles, the game's own light filter).

## 5
**Drawn in fog of war (dimmed) on every tile the player has explored; invisible on a tile he has never seen. Vanilla has no light column that stays and no marked-tile look that works on several tiles at once, so we ship our own (see the correction below).**
- **Fog:** every board object that is not a combatant and not on the Meta layer is shown or hidden by "explored", not by "in sight now" (D`Xenonauts.GroundCombat/ShroudModelVisibilitySystem.cs:41,202,261-273`). Effects have layer `None` (V`masters/blueprints/simple/minimal.json`), so they count. "Explored" only ever grows: line of sight AND light (or night vision) (D`Xenonauts.GroundCombat/SightSystem.cs:781`).
- **Brightness in fog:** 0.37 of normal, measured in a real battle picture (`art/xo_live/ursa_run5.png`). Unexplored is black.
- **Night:** the filter dims the finished picture by the light of the tile, so a "glowing" prefab does not glow on a dark tile. The Unity `Light` in a prefab does not count. Light is data: `LightRange` + `LightIntensity` + `LightAngle` on the blueprint (D`Xenonauts/XenonautsArchetypes.cs:135-138`; model: V`blueprints/common/common/simple/effect/environmental/fire_static_1x1.json`, range 5).

| # | Prefab (P…) | Colour | Size | Runs | Light in vanilla | Verdict |
|---|---|---|---|---|---|---|
| 1 | `effects/environmental/smoke` (also `smoke_heavy`: denser, hard to tell apart) | grey | about 1 x 1.3 m | loop | no | our marker tile; weak in fog and at night |
| 2 | `effects/environmental/stungas` (`poison`: the same in green) | purple | as smoke | loop | no | keep for clouds, it means gas |
| 3 | `effects/environmental/fire` | orange | about 1 x 1.6 m | loop | yes, data, range 5 | reads best in the dark, but it means "burning" |
| 4 | `sfx/projectile/default^flare` | warm yellow | 0.4 m glow | loop | no (the item has range 12, data) | not for tiles (see correction); small, and looks like the player's own thrown flares |
| 5 | `environment/common/alien/simple/floor/alien_endgame_teleporter_spawn` (`alien_base_teleporter_spawn`: darker rim) | white and cyan plate | the full tile, flat | stays | no | clear on grass and snow, but not for tiles (see correction); seen in a real picture (`art/xo_live/missions.png`, right) |
| 6 | `sfx/teleport/teleport` | white column and rings | 1 m wide, 3 m high | **one-shot, gone after 2 s** | no | only as the moment of arrival |

- Not usable: `item/weapon/flare` (model without glow), `alien_base_teleporter` (its column is switched off), `polar_light_beacon` (no light in the prefab), jetpack glow and psionic shots (tiny or one-shot), `sfx/weapon/translocate/translocate_start` (one-shot; its materials do not load in my render, not judged). No acid prefab exists.
- **Correction (same day): a prefab without the per-tile script appears ONCE, in the middle of the blast.** A blast makes one entity per spawn entry and floor, puts it on the blast centre and keeps the tiles only as its footprint (D`Xenonauts.GroundCombat.Abilities/ExplosionDamage.cs:404-429`). Only `SimplePrefabFootprintVisualization` places a copy on every tile (D`Xenonauts.GroundCombat.Scripts/SimplePrefabFootprintVisualization.cs:18-37`, called from D`Xenonauts.GroundCombat.Systems/EnvironmentEffectsSystem.cs:93-106`). `effects/environmental/*` carry it; flare, pad and teleport (4, 5, 6) do not, so they must not be used directly as shell or lance tiles.
- **Light has the same trap:** a light shines from the entity's address, the blast centre, not from its tiles (D`Xenonauts.GroundCombat/LightSystem.cs:388-396`). One light per strike is enough: range = blast radius + 1. With `LightIntensity` `_min` = `_max` = 255 every tile in range and in line of sight gets full light (`:538-551`).
- **Decided:** two own looks plus a quiet zone, built in `art/xo_slice8_fx/` (see `README.md` there). Parent `masters/blueprints/simple/effect/effect.json`, **not** `gas.json`. The marker keeps vanilla `effects/environmental/smoke.prefab`.
- **Never-explored tiles show nothing.** Coordinator: a log line and a sound always come; whoever stands on a tile has explored it.

# From the C# engineer (B, 2, 3, 8, 9), 2026-12-22, by reading, nothing run

D as above. ED = D`Xenonauts.GroundCombat.Abilities/ExplosionDamage.cs`, FE = D`Xenonauts.GroundCombat/FlatExplosion.cs`, EES = D`Xenonauts.GroundCombat.Systems/EnvironmentEffectsSystem.cs`. Factors and counts below are computed from the formulas, without obstacles.

## B
**The chain runs, but not as the spec writes it. Five links break. All five have a data answer except the strafe line; the first two would break the one-turn warning.**

**Broken**
1. **"6 incoming blueprints" become one.** All tiles of one spawn entry become ONE entity with a common footprint (ED:393-431; one per floor). It explodes once, in the middle of that footprint (D`Xenonauts.GroundCombat.Systems/DamageEnvironmentEffect.cs:51`), possibly on a tile that was never marked. Fire and gas do not show this, because they hurt per target.
2. **Only the impact tile is marked, not the blast.** A shell of radius 1 also hits its 4 neighbours, radius 2 hits 12. The rule "nobody is hit by a tile he could not see" is broken by the spec itself.
3. **Aliens do not leave marked tiles** (spec fact 3 is wrong). `HazardLayer` counts only effects with a movement trigger and a `SingleTargetDamage` (D`Xenonauts.GroundCombat.AI.Layers/HazardLayer.cs:127-143`). A countdown with a blast scores 0.
4. **The marker does not land on the centre tile.** `Quantity` always takes the first tile of the list, then random ones (ED:296-310). The list runs from the lowest floor and lowest i, so with radius 1 or more that is the rim, not the middle.
5. **A line of 9 tiles is not possible in data.** A blast is round. Strafe needs code, or becomes a round pattern.

**A chain that holds, data only**
| Step | Blueprint | Does |
|---|---|---|
| throw | marker grenade, `Range` 0.6, spawns the marker, `Chance` 100 | radius 0.6 reaches exactly the centre tile and no other floor |
| end of round n | marker, `Countdown` 1, three handlers in this order | (a) zero blast radius R + r: **zone** tile, `Chance` 100; (b) zero blast radius R: the shells; (c) delete itself |
| round n+1 | zone and shells lie there for everybody's full turn | zone = every tile that can be hit; shell = where it lands |
| end of round n+1 | shell, `Countdown` 1: blast radius r, delete. Zone, `Countdown` 1: delete | impact |
- **One entity per shell:** one spawn entry per shell, each with its own small child template that differs only in `Priority`. Top entry `Quantity` 1 is a zone tile with the highest priority: it takes the fixed first tile. Every shell entry has `Quantity` 2: the first tile is refused (one effect per tile and style, ED:331-335), one random tile is left. Priorities must all differ (the sort is not stable).
- **The number is a maximum.** Two shells on one tile = one is lost; so are draws on walls, solid objects and roofs nobody can walk on (`func2`, ED:245-249, 353). Open ground:
  | Entries | Radius | Mean on the ground | All of them |
  |---|---|---|---|
  | 6 / 7 | 3 (29 tiles) | 5.5 / 6.3 | 56 % / 44 % |
  | 8 / 9 | 4 (49) | 7.4 / 8.3 | 54 % / 45 % |
  | 3 / 4 | 2 (13) | 2.8 / 3.5 | 76 % / 57 % |

  An exact number needs code (prefix on `ED.SpawnExplosionEffects`, the same place as `roofs`).
- **`SpawnStyles: ["SpawnAsGas"]` everywhere.** Without it tiles under a unit are refused (ED:240-244, `Occupied` in D`Xenonauts.GroundCombat.Boards.Natures/Pathing.cs`), so nobody could ever be hit where he stands.
- **Priorities above 105**, zone below all shells. An effect of equal or higher priority takes the tile (ED:376-382): below 100 a smoke grenade would delete the shell under it. The price: smoke and fire under the pattern vanish.
- **Making aliens leave:** zone and shells get a second block: trigger `EndInside`, `SingleTargetDamage` of type `default` (no unit template resists it) with only `morale` set, 36. `morale` is never applied (section 4), but it scores 1:1 as danger; 36 is what dense smoke scores (AI weight -80, the same as for smoke). Not above 40: from there on the AI thinks a tile is too dangerous to stop on (`CombatantAttackAIBehavior.cs:431`). The path planner of the player's soldiers reads the same layer, so they walk around it too (`MovementControlFragment.cs:283-315`).
- **Only one countdown trigger per blueprint.** All blocks share one `Turns` component; two would count twice as fast (D`Xenonauts.GroundCombat.Systems/CountdownEnvironmentEffectTrigger.cs:44-55`).
- **Do not use trigger `136`** to start something on landing: it answers every blast on the map that spawns something, not only its own (`EffectImpactTrigger.cs:21-27`).
- **Aliens:** the same chain with one shell. The AI's wish to throw is `AIWorth` x rounded radius x `Chance` (ED:218), so `Quantity` alone counts nothing, and a radius under 0.5 rounds to 0. Radius 0.6 with `Chance` 100 and `AIWorth` above 0 is right for both sides. For the lance: zone radius 1, one shell on the centre (zero blast radius 0.6). One blast is better than five.

**Timing: yes, a full turn for both, whoever threw.** RoundEnd comes only when the queue of players is empty (D`Xenonauts.GroundCombat/GroundCombatLogicSystem.cs:158`). Order: we, locals, aliens; in base defence aliens first (`:367-384`). Effects born during the RoundEnd event are not counted in it (the list is a copy, EES:230-234). An alien marker thrown in turn n still gives us our whole turn n+1.

**Save in the middle: kept, by reading.** The game saves only inside a turn or deployment, never between RoundEnd and RoundBegin, so no step is ever half done. More in section 8.

**What stays open**
- A shell that breaks a wall hits the tile behind it, and the zone (a blast of 1) stopped at that wall. Walls have 25 HP; with the base resistances kinetic (75 %) needs 100 damage at the wall. Artillery at grenade strength stays clean, the heavy battery does not. Either keep every shell below that, or code marks those tiles.
- Gate C4 (a pinned soldier gets out) must be counted with R + r, not R: 4 for artillery, 6 for the battery. "At most 3 steps to a tile outside" is no longer true for the middle.
- No vanilla file has a countdown that ends in a blast. [GAME]

## 2
**Yes: walls stop a blast until it destroys them. A roof stops it from above. Code can tell a roof from data on the board.**
- **Walls:** a blast runs along lines (FE:150-167). Something with `StoppingChance` 100 or more stops the line if it survives; if it is destroyed it takes nothing off (D`Xenonauts.GroundCombat/ExplosionSlot.cs:154-174`). Indestructible always stops. Cover (40, 60), soldiers (25) and vehicles (50) never stop anything.
- **Floors:** each floor away costs a factor 1 - 1/(r+1) and the hit points of the floor tile **above or below the centre only** (D`Xenonauts.GroundCombat/Explosion3D.cs:105-131`); floors have 25. Blasts of radius 1 or less never leave their floor.
- **Zero-damage blast:** counts as damage 1 for spreading (D`Xenonauts.GroundCombat.Abilities/SingleTargetDamage.cs:57-60`), so any wall stops it. It hurts nobody and destroys no items (ED:115). Vanilla does it: `explosion_poisongas_2tile`.
- **So indoors is mostly solved without code.** Thrown in the street, shells go indoors only through gaps. With an area of radius 2 or more they can also land on flat roofs nearby, if there is open sky over the centre. Thrown indoors, the strike stays in the room.
- **Roof test:** any `board.IsAnySet(new Address(f, i, j, param), Layer.Floor)` for a floor f above the tile. Sloped roofs are children of `floor.json`; destroyed ones lose the layer. Not checked: UFO hulls.
- **Strength by distance** (same for every blast; the centre is always 100 %):
  | Radius | Tiles | 1 tile | 2 | 3 | 4 |
  |---|---|---|---|---|---|
  | 1 | 5 | **25 %** | | | |
  | 1.4 | 5 | 46 % | | | |
  | 1.5 | 9 | 50 % | | | |
  | 2 | 13 | 63 % | 38 % | | |
  | 3 | 29 | 75 % | 58 % | 42 % | |

**For the build:** `roofs` is not needed for the light strikes; I would cut it, or widen it to "exact number and no roofs". Write shells with radius 1.4, not 1, or the neighbours feel nothing.

## 3
**Once per blast. Riders are not hit at all.**
- All tiles of a unit share one record, marked as done after the first hit (ED:132-139, `ExplosionSlot.cs:108-130`). No resistance trick is needed; spec H second bullet can go.
- **Which strength:** not the strongest tile, but the first of its tiles in map order (lowest i, then lowest j) that the blast reached. The same shell on the hull therefore does 25 to 100 % (radius 1), 38 to 100 % (radius 2), depending on the side it lands. A direct hit on the middle tile with radius 1 gives 25 %. For gate C3 count 100 %.
- Several shells are several hits. Six on one hull are possible but rare.
- A machine does not shield what is behind it (`StoppingChance` 50).
- Facing: blasts of effects meet full armour (`NOT SET`, NOTES "Facing").
- **Riders** are off the board (`mods/_xo_next/src/Machines/RidersModule.cs`), so no blast finds them; effects on a tile skip them too (`HazardPrefix`). Only the wreck rule hurts them.
- Danger and gas tiles look at the middle tile of a machine only (`MovementEnvironmentEffectTrigger.cs:135-138`).

## 8
**The fault was a landing fault, not a loading fault. It does not apply to a blueprint with a countdown. No guard needed.**
- **Cause in slice 3:** the proximity grenade's movement trigger reports everything in its area the moment the area appears, the grenade itself included, so it explodes on landing (`MovementEnvironmentEffectTrigger.cs:83-99`). In addition the item came back into the stores.
- **After loading** nothing was ever seen to fail. We only could not prove that a blast built in code at the throw comes back whole, so `src/Mines` checks it.
- **A blueprint differs in every point:** no movement trigger that can kill; blast and countdown stand in the template file; `Origin` is empty from the start; it is no item, so nothing returns to the stores.
- **Kept in the save:** the entity with its template, footprint tiles, active state and `Turns`. The round-end event is subscribed again after loading (EES:176-187). If `Turns` does not exist yet, the next round end creates it.
- The harmless `EndInside` block on zone and shells does nothing after loading either.
- [GAME] still: that prefab and blast come back for a shell on the map (test list I.1).

## 9
**Squadrons are readable, both sides. `skillitems` was never built; the hand-out is new code, small.**
- **`skillitems`:** no source, no switch in `modules.json`, only the plan in `slice-4-spec.md:148`.
- **Place:** postfix on `StrategyToGCMissionStartParameters.Create` (D`Xenonauts.GroundCombat/StrategyToGCMissionStartParameters.cs:97-173`). The strategy world is still alive, and the result holds the kit of every soldier and alien (`players[].actors[].Items`). Add an `ItemConfig` without address: the game sorts it in (D`Xenonauts.GroundCombat/GroundCombatInitialization.cs:387-396`). A full pack is not checked there, so choose somebody with room.
- **Not a free item:** exclude `RecoveredItemsComponent` from the wrapped template, as the game does for locals (`:445-448`). Otherwise an unthrown marker ends in the stores.
- **Our fighters:** `XenonautSquadronSystem.GetSquadrons()`; keep those in state `Airborne` with no dropship member; compare `GeoscapeNavigationSystem.DistanceToTarget(squadron.Position(), site).magnitude`. The site is `GetPosition()` of the mission behind `MissionCreator()` (D`Xenonauts.Strategy.Data.Missions/AlienGroundMission.cs:719-724`).
- **"Kept over the site" exists:** a fighter squadron sent anywhere starts to patrol there on arrival (`MoveToTargetMission.cs:33-38`). Radius: 13 units, the game's own threat range (1 unit = 15 km).
- **Fighters and dropships cannot fly as one squadron to a mission:** `MoveTo` does nothing for a mixed one (`XenonautSquadronSystem.cs:137, 174-177`). So the fighters must be sent separately, and the item text must say so.
- **Alien hunters:** `AlienSquadronSystem.GetSquadrons()`, same filter and distance; vanilla hunters look 48 to 60 units far. Members carry `UFOType`.
- A mission with several stages calls `Create` once per stage: decide whether each stage gives a new marker (I would say only the first).
- Not checked: whether the launch window lets the player pick a ground site as the target of fighters. If not, a waypoint beside it does. [GAME]
