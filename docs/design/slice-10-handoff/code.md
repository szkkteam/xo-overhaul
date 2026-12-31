# Slice 10, groundwork: what the code says (C# engineer, 2026-12-23)

For `docs/design/slice-10-spec.md` and its amendments. Sections 1 to 6: findings with code 1.13.0 (frozen as `mods/_xo_slice10a`). Section 7: code 1.14.0 with step 2 and the module `aispeed`; section 8: code 1.15.0 with step 3; all off by default. **Only `s10_1_door` has run in the game** (result in section 8).
Tags: **[V code]** read in `reference/decompiled/Assembly-CSharp/` · **[M]** measured offline · **[E]** estimate from numbers named beside it · **[GAME]** open until the scripts `s10_1_door` and `s10_2_trace` have run.

Short names: `GCAI` = `Xenonauts.GroundCombat.Systems.AI/GCAISystem.cs` · `ATT` = `Xenonauts.Combat.Data.AI.Behaviors/CombatantAttackAIBehavior.cs` · `STD` = `…/StandardCombatantAIBehaviour.cs` · `DEC` = `Xenonauts.GroundCombat.AI.Layers/DecisionLayer.cs` · `COORD` = `Xenonauts.GroundCombat.Systems/GCTeamCoordinatorSystem.cs`

## In short
1. **The door is open by the code:** a postfix on `DecisionLayer.CalculateValues` changes the finished values before the tile is picked, in both moods. Proof in the game is still open (`s10_1_door`).
2. **It does not reach three cases:** patrolling units (no decision at all), units that shoot before they move, and units that find no tile.
3. **A decision costs about 0.1 to 0.2 s [E]**, most of it one layer (`VisibilityLayer`) that is computed again for every unit.
4. **A cap of 20 is too much in `attack`** (the Attack weight itself is 15 or 20) and does not always lose to Hazard. Decided: 10 in `attack`, 20 in `retreat`, never on a tile with Hazard above 0.
5. **Saving in the alien turn is impossible**, so the fallback would be safe as well.

## 1. One alien turn
| Step | Where |
|---|---|
| Start for each AI player: all units `Idle`, default behaviour and weights, then `AITurnStartEvent` | `GCAI` 405-427, 232-275 |
| Next unit: `DetermineNextCharacter` → `GetFirstIdleUnit` → `GetUnits` (conscious, by `Priority` or 1000, then `ID`) | `GCAI` 355-364, 653-656, 641-651 |
| Start of a unit: behaviour reset, tagged active, `AICharacterStartedTurnEvent` | `GCAI` 309-324 |
| The behaviour is ticked with every event until it is neither `Running` nor `Ready` and no act is playing | `GCAI` 529-598 |
| End of a unit: `Handled`, `AICharacterEndedTurnEvent` | `GCAI` 326-334 |
| No idle unit left: wait, then `AITurnEndEvent` | `GCAI` 287-307 |

- **Strictly one after another.** Nobody starts before the last act of the one before has played.
- **Patrol or fight:** with no soldier seen for more than one round, no local seen, no hazard and `AITactics.ShouldPatrol`, a unit patrols (`STD` 37-72) or lurks (`STD` 94-124). **It then makes no tile decision, so a bias does nothing.** This concerns *hold quiet*, *strike the rear* and the drift of lone units.
- **Mood:** `DEC` 513-561. `attack` = has an attack, an enemy was seen, and it has not attacked this round or cannot reach cover any more. Otherwise `retreat`.
- **Move and shoot:** `ATT` 56-73. `TryToMoveToBestTile` (880-899) = mood, `CalculateValues`, `PerformMoveToBestTile` (901-1087). On the way each step asks for the best attack again and may stop the move (403-511). After an attack (621-652) the tree starts over: new mood, new decision.
- **Shoots first:** when the shot from where it stands is worth more than the one from the goal, the move fails and it shoots (`ATT` 989-1052). It looks at the attack layer, not at our bias.
- **End of a unit:** no time units, no better tile or no attack left. Then it crouches (565-584) and turns to the danger (654-679).
- **Left-over time units stay** and serve as reaction fire. There is no overwatch order for the AI: every conscious unit with time units joins at the end of the turn (`Xenonauts.GroundCombat/OverwatchSystem.cs` 112-125). An AI unit reacts from a 30 % hit chance on (298-352); who is faster: reflexes times share of time units left (354-363). So *keep time units* is a real order for an ambush.

## 2. Asking a unit again, Wait, two passes
- **Possible.** Put a `Handled` unit back to `Idle` when `AICharacterEndedTurnEvent` comes, and `GetFirstIdleUnit` takes it again. Its behaviour is reset by the normal start (`GCAI` 309-324).
- **Wait** = the unit is moved back in `GetUnits`. Works only before its turn has begun.
- **Two passes** (first some move, then the others, then the first shoot) = back to `Idle` once.
- **Needs:** a counter per unit and turn (else endless), and care for the mood: every start sets the attacks of this round to 0 (`COORD` 149-153), so a unit that has shot would be in `attack` again.
- `AIStatus` is also read by `MovementAct` 484, `PathExtensions` 117 and `MindControlAbility` 134.
- Each further pass costs at least one more decision.

## 3. Cost of a decision
**What is kept** (`Common.AI.General/KnowledgeLayer.cs` 56-130; `BlockedKnowledgeLayer` 43-46):
| Kept for | Layers |
|---|---|
| the player's turn | Context, EnemyLOS, AllyLOS, Enemy- and AllyInfluence, heat layers, ShipInterior |
| one unit in one mood | everything else: Visibility, Cover, Ambush, all distances, PositionTactic, Hazard, Attack, TUCostToCover |

- So each unit computes nearly everything anew, and once more when its mood changes after the first shot. `VisibilityLayer` is among them, although its result does not depend on the unit.
- **Measured [M]** with the game's own `ShadowCastFieldOfView` on Unity's Mono, one floor of 60 x 60 tiles: `VisibilityLayer` 92 to 102 ms in open ground, 35 to 48 ms with 12 % walls; 76 x 76 tiles: 154 to 179 ms. Adding up 14 weights over five floors: 8 to 16 ms.
- **One decision is therefore about 0.1 to 0.2 s [E]**, plus attack search and distances. A unit makes one, and two or more if it shoots.
- **Against the live run** (`docs/live-tests.md`, 07:39): 34 to 36 s per turn at normal speed, 1.6 to 1.9 s per acting alien. Deciding would be about a tenth of that [E]; most of the rest is moving and shooting. The harness counts the frame that computes as "moving".
- **The turn of over 230 s** is not explained by this alone. `s10_2_trace` gives milliseconds by layer, and seconds moving, shooting and waiting per unit.
- **Built in 1.14.0 as `aispeed`:** the counts of `VisibilityLayer` are kept until a wall or door within reach changes.
  - **Same values [M]:** the game's own `UpdateVisibility` against ours on eight real maps from our mission saves, 26 runs each with walls and doors gone and back, blocked tiles and holes: 2.3 million values, none differs. A value spoiled on purpose is found.
  - **Time [M]:** 64 to 116 ms per run on the terror maps in the game's way, about 1 ms from the second run on, 76 to 107 ms for the first run of a mission.
  - The layer reads walls only of the ground floor, also for upper floors (`VisibilityLayer.CreateFieldOfView`, the lookup has no floor in it). A vanilla fault; we keep it, because the values must stay the same. Smoke is not part of it.
- **The planner itself:** 44 aliens and 16 enemies in under 0.5 ms [M]. The bias of one unit reads finished arrays only.

## 4. Weights of a single unit
- **Not safely changeable by writing into them.** `CopyMood` (`DEC` 844-865, line 852) hands every unit the inner dictionary of the template, so units of one template share it. Vanilla itself writes into it (`COORD` 149-192; `DEC` 769-878).
- **Possible with a copy:** replace `funcs[mood]` on the unit by a `DeepDictionary.Clone()`, put the original back at the end of its turn.
- **Saved: yes.** `AILayerFunctionsComponent` is in the save with all its contents (seen in a decoded mission save of the harness; so are `AIStatus`, `AITactics`, `AIObjectives`, `Priority`).
- **Saving in the alien turn: no.** `CanQueueSaveGameRequest` needs the local player's own turn and no running act (`Xenonauts.GroundCombat.Systems/GroundCombatSaveGameSystem.cs` 304-352). The pause menu opens only from the player's control as well (`GroundCombatUIStateSystem` 245-252). A copy that is put back at the end of the unit's turn can never reach a save.

## 5. The five scout questions
1. **Bias before the pick: yes [V code], [GAME] open.** `DEC` 201-245 is finished before `ATT` 949-974 takes the highest value among the reachable tiles, in both moods. `DEC.Data` is filled anew each time, nothing stays. Two rules for the postfix:
   - only for the acting unit of the alien player and only in `attack` and `retreat`: the same method serves panic, flight and our own soldiers (`DEC` 192 and about 901)
   - the first of equal tiles wins, so a tiny bias already decides between equals
2. **Reordering `GetUnits`: safe [V code].** Its only caller in the whole game is `GetFirstIdleUnit`.
3. **Bound units:**
   | Sign | Who |
   |---|---|
   | `AIObjectives` not empty | guards of a region (`king_of_the_hill`), given once at the start of the mission (`GCAI` 366-402); reinforcements never get one |
   | `GCCombatantMeta().CanMove()` false | spawners, turrets |
   | controller is not the owner | mind-controlled soldiers |
   | `AITactics` go to the enemy's landing zone, go to the evacuation area | Cleaner reinforcements, civilians |
   | `AITactics` search the base | all attackers in base defence (`GroundCombatInitialization` 135-155) |
   | `_proximityInfos` in `COORD` | units called to a place; private, by player and not by unit |
   - **Counted as bound today:** the first four, and machines shut down by the Andronx. **Base attackers are free**, otherwise base defence would have no tactics at all. Director's choice.
   - Cleaners are on the player `alien`, so they are included. Local forces, civilians and VIPs are players of their own.
4. **Cost by part:** section 3; exact figures with `s10_2_trace`.
5. **For free after a decision:** cover of each tile (`CoverLayer.Data`, weighted by direction against all known enemies); how many known enemies see a tile (`EnemyLOSLayer.Data`).
   - `EnemyLOSLayer` uses the enemies' true present view, also for old sightings. Vanilla does so too, but it is more than the aliens saw.
   - Facing is readable on the entity (`Direction()`), but a sighting does not store it. Fair only for an enemy seen this round.

## 6. Size of the numbers
Weight times layer, layers mostly between 0 and 1 [V code and `weights/*.json`]:
| | attack | retreat |
|---|---|---|
| every reachable tile | 100, and up to 10 for distance from friends | the same |
| Attack | 15 (default, defend, passive), 20 (aggressive, melee, reckless) | -10 |
| Cover | 6 | 20 |
| seen by enemies | -2 each, at most -10 | -2 each |
| other | SafeAttack 5 to 8 (melee 40), OneAtATime 4, EnemyProx 2 | EnemyDistance -0.5 per tile beyond 5, Visibility -5, ship ±25 |
| Objective | +50, only units with an objective | the same |
| Hazard | up to -80, **as a share of the strongest hazard on that floor** | the same |

- Best tiles score about 115 to 135 [E]; what separates good tiles is mostly 5 to 20 points.
- **Objective 50 is never beaten** by a cap of 20.
- **Hazard can be beaten:** beside a strong fire, smoke counts perhaps -15. So the rule must be *no bias where `HazardLayer.Data` is above 0*, not the cap.
- **In `attack` 20 beats the shot itself** (15): the unit would walk to our tile and give up its attack. With 10 it chooses among tiles it can shoot from. In `retreat` 20 equals full cover, which is what *poke* needs.
- `s10_1_door` logs how many tiles lie within 20 points of the best. If it is most of them, 20 is a command, not a nudge.

## 7. What is built (code 1.14.0)
**`src/Tactics`, switch `tactics`:**
| File | What |
|---|---|
| `Plan/*.cs` | groups, all seven plans, the draw, the points of every role (`Bias.cs`), reader of `tactics.json`. No game types |
| `Tests/` | program of its own, about a second: 892 checks pass, planted faults are found. Not part of the DLL |
| `TacticsSystem.cs` | reads the side at the start of its turn, keeps the plans for that turn |
| `Steer.cs` | **the only place that touches the game:** points on the finished tile values, and "do not patrol now" |
| `Watch.cs` | clock and trace, only reads |
| `TacticsCommands.cs` | test commands |

- **Released:** hold quiet and poke (`active` in `tactics.json`). The other five are drawn and tested offline only.
- **Points:** 0 to 10 in `attack`, 0 to 20 in `retreat`, times `intensity`. None on a tile with fire, gas or smoke, or whose way leads through it. None for bound units.
- **Poke:** nothing in `attack`, 20 for every unseen tile after the shot. In the small offline fights the game hides 377 of 400 times by itself, with the plan 400: **poke may change little** where cover hides as well. Only the live comparison can tell.
- **Hold quiet:** a tile nearby that no known enemy sees, then stay there. Every three rounds the group draws again.
- **Patrol:** the place exists: a postfix on `StandardCombatantAIBehaviour.IsGoodTimeToPatrol`. It answers "no" for a member of a group with hold quiet, bait or strike the rear, and the unit then makes a normal tile decision. Nothing is saved.
- **Not everybody waits:** while nobody is known, "patrol as the game does" is drawn as often as hold quiet (`patrol` in `tactics.json`). Else no alien would ever come to the player.
- **Base attackers** are free, but never hold, fall back or strike the rear: the search for our people goes on.
- **Civilians** do not count as strength. If only civilians are known, there is no plan and the game hunts them as always.
- **Machines that ignore sight** (weights `reckless`): no points, their sight layer is not computed.
- **Time:** planning and points together may take 5 % of the game's own deciding time (5 ms are always free), else the game alone decides for the rest of the turn. After an exception the module is quiet until the next start.
- **Trace:** `PLAN` = our points, `the game alone` = where the unit would have gone.

**`src/AiSpeed`, switch `aispeed`:** `VisibilityCache.cs` (plain), `AiSpeedModule.cs` (hook, comparison for the harness), `Tests/run.py` (proof on real maps, half a minute). It compares all walls at every call, so no event can be missed.

## 8. Step 3 (code 1.15.0)
**Result of `s10_1_door` [GAME]:** in `retreat` the game goes to our tile, the order is ours, the control run is identical. In `attack` our tile was the best (39.4 against 34.7), but the alien stayed and shot: the [ShootFirst] rule in `CombatantAttackAIBehavior.PerformMoveToBestTile`.

**The rest is [V code] and tested offline only (1498 checks):**
- **Two rules hold a unit back:** [ShootFirst] before the walk, and `IsGoodTimeToInterruptMove` on every step, which ends the walk for any shot of 30 % if the goal has none. Both ask `GCAISystem.FindAllAttacks`; one postfix there serves both.
- **Who may pass a shot up:** flanker, gatherer, rusher, bait, and only if the picked tile has more points of the plan than his own tile and is worth the way (`Rules.WorthTheWay`). A shot that takes the man out with 60 % or more (`keepShot`) is always kept. The chance counts hits of one attack against health behind armour; it ignores that armour wears off, so it is a little too low.
- **Order, shared target, flankers kept, no patrol for pin and flank:** see `mods/_xo_next/NOTES.md`. The Caller and the Psion Master take no role in view of the enemy (`shy`).
- **Limit:** a plan still adds 10 points at most in `attack`. A flank tile without a shot therefore seldom beats a tile with one (15): the way round happens mostly after the shot, or by tiles that have a shot as well. `s10_5a` to `c` tell (`round` = degrees the flankers got; it compares `capFlank` 10 and 18).

**Step 4 (code 1.16.0) [V code, offline tests]:** gather and rush, fall back, search, memory over rounds: `mods/_xo_next/NOTES.md`. **Seen on 10b [GAME]:** without contact groups held quiet in turn for 24 rounds, because each new leader began to count anew; the count now belongs to the unit. A holding unit costs a full tile decision (about 315 ms), a patrolling one a few.

**Plan cover (code 1.16.1) [V code, offline]:** on 10b 12 of 13 group turns in contact had no plan. Poke was the only plan and asked for enemies within 20 tiles of the group's middle: 4 were over 45 tiles away, 2 about 33 (from the leader), 4 between 21 and 30, and 2 were spoiled by the cut that added far men. Where a plan existed it changed nothing: poke gave no points before the shot and let who had seen nobody patrol. New rules: `mods/_xo_next/NOTES.md`. Method: positions and sightings from the saves, replayed through `Planner`.
**Pairs (code 1.16.2):** 15 of 27 replayed groups near an enemy are pairs, and poke hardly shows. Decided: a pair may flank while the pinner has a shot; no unit with a plan gives up a shot that very likely kills. `s10_6_door2` on 10e [GAME]: the kept shot (87 %) was fired only after one step, because vanilla leaves out shots he could not pay for after the whole walk. Rules: `mods/_xo_next/NOTES.md`.

## 8b. Step 5 (code 1.17.0)
Bait and ambush, strike the rear, characters, memory of the draw, comparison of off and on. How it works: `mods/_xo_next/NOTES.md`, "Enemy tactics". New files: `Plan/Land.cs` (corner, way behind them; offline tested), `Terrain.cs` (the board's walls and ways), `Tests/table.py`. New test commands: `xo_corner`, `xo_land?`, `xo_bounds`, `xo_seed`.
Differences from the spec: the rear is given up after six rounds or when a round gains less than 5 degrees; the bait shows himself to two men at most; no reaction to our mines and strike zones; the comparison counts units who are down, not which side of them a hit came from.

## 9. Open
0. `s10_9_bait`, `s10_10_rear`, then the twelve `s10_11_*` (code 1.17.0).
1. `s10_6_door2`, then `s10_5a` to `c` (code 1.15.1).
2. `s10_3_aispeed`: no value may differ in the game either; how much shorter is a turn?
3. `s10_4_plans`: do groups wait, shoot and hide?
