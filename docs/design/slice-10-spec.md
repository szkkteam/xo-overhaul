# Slice 10 build spec — "They Think" (enemy tactics) (2026-12-23)

Ordered by the user on 2026-12-23: smarter enemies that organise themselves, share tactics with those near them, prepare, lure, flank, poke and rush. `V/` = `reference/vanilla/`, `D/` = `reference/decompiled/Assembly-CSharp/`.
Tags: **[V code]** read in the decompiled game for this spec · **[V]** vanilla data · **[?]** not verified · **[GAME]** only a start of the game can prove it.
Nothing was run in game. I wrote this one file only.

**Fixed by the user:** AI only. No stat, price, crew, loadout or research changes. Nothing is shown: no text, icon, sound or page. Groups form by distance and re-form every turn. Aliens use only what aliens have seen. One code module `tactics` with a switch; off = exactly vanilla.

## Amendments by the coordinator (2026-12-23, win over the text below)
- **2026-12-29, orders of the player (win over everything below):** "No restriction in their tactical AI": no cap of two groups, no rounds between departures, rear strike from round 2, links of 14 tiles, groups of up to 8 (`tactics.json` `parties`, `apart`, `rearRound`, `linkTiles`, `maxSize`, `openingRounds`, `holdRounds`); `help` = who knows of the fight or has heard one of them fall comes at once, a crew stays in its ship; `careful` = nobody walks into the view of many without cover or a shot; `together` = one group pins, the next go round, shooters act before movers. No cheating: only what one of them has seen or where one has fallen. Start of a mission: one or two scenes of 3 to 5 in the squad's real view (`Opening.Stage`), the rest out of reach; nobody opens fire in round 1 before the player has. Numbers: +0 to 40 % by one roll (`moreenemies`). No grenades in early crews, no extra civilians. `xo_tac_free off` sets the limits of 2.2.0 for comparisons.
1. **All seven plans are built.** The user asked for luring, flanking, poking, rushing and surprise by name ("everything what you can do"). Steps 4 and 5 are not conditional; the live comparison only decides weights and `intensity`.
2. **Opening rule shorter:** in rounds 1 and 2 no strike on the dropship and no group rush, unless that group has been shot at. Flanking is allowed from round 1.
3. **Shared target (new, step 3):** members of a group prefer the same man: a factor of at most 1.25 on the game's own target bonus (`GCAISystem.GetTargetBonusForDamage`), highest for one who is pinned, already hurt or out of cover towards the shooter. No change to hit chance or damage. This replaces "never whom it shoots".
4. **Time:** at most 5 % on top of the alien turn's own deciding time, measured per turn, not per unit. Over budget = simpler plans for that turn (hold, poke). The module switches itself off only after an exception, once logged, never because of a slow frame.
5. **Live comparison cut to what one machine can do:** two scripts (stand and shoot; advance by bounds), three maps, two crews (early, late), three seeds, off and on: 72 short missions of at most 8 rounds, spread over several slots; after steps 3 and 5 only. With so few runs only large differences count; say so in the result. Machines, save and load, and time get their own single scripts.
6. **Module name `tactics`** (not `commander`). If the engineer finds the postfix on the `DecisionLayer` result cannot steer the tile pick, the fallback is a layer on the unit that is added at the start and removed at the end of its own turn, so that no save can hold it (saving is impossible in the alien turn: to be checked).

## Facts first
**Verified [V code]:**
1. **Each alien decides alone.** For the unit whose turn it is, `DecisionLayer` adds up weighted layers per tile and the behaviour walks to the best tile (`D/Xenonauts.Combat.Data.AI.Behaviors/CombatantAttackAIBehavior.cs`, `TryToMoveToBestTile`). Weights are data per archetype and mood, for example Attack 15, Cover 6, Objective 50, Hazard -80 [V `weights/default.json`].
2. **Only two fighting moods exist:** `attack` and `retreat` (`DecisionLayer.DetermineMood`). In contact a unit is in `attack` until it has attacked once this round, then in `retreat` as long as it has the time units to reach cover. So vanilla already shoots and then steps back; it just does not care whether the new tile is out of sight.
3. **Sightings belong to the whole side** and last 3 rounds (`AIBlackboardSystem.RecordSighting`, `GetBelievedAddressWithAge`). The dropship's place is known to the AI in vanilla (`DropshipLayer`, `EnemyShipDistanceLayer`).
4. **Turn order** is `Priority`, then entity id (`GCAISystem.GetUnits`).
5. **The door exists:** `GCTeamCoordinatorSystem.OnAICharacterStartedTurnEvent` adds a weighted layer to one unit's `AILayerFunctions` for every mood except `flee` and `evacuate`, and removes it later. It writes on the unit, which a save would keep.
6. The AI already avoids effect tiles (`HazardLayer`) and has layers nobody may break: `ObjectiveLayer`, `RegionLayer`, `HomeDistanceLayer`, `EvacAreaDistanceLayer`, `PositionTacticLayer`.
7. Civilians have their own weights and the mood `evacuate` [V `weights/civilian.json`, `DetermineMood`]. `DetermineMood` returns `retreat` for a unit of the "local player"; this most likely means the human player's units under AI control, not local forces **[?]**. So the module must pick its units by side itself.

**What follows for the design**
- We do **not** write layers onto units (fact 5 would put our state into saves). We add our own per-tile **bias** to the finished `DecisionLayer` result of the acting unit (one postfix) and reorder `GetUnits` (one postfix). Nothing of ours is ever stored on an entity or in a save. Module off = neither postfix installed.
- The bias is small on purpose: at most 20 points per tile, the size of vanilla's Attack weight. Objective (50) and Hazard (-80) always win over it.

**Scout questions (first step answers them, section H)**
1. Does a postfix on `DecisionLayer.CalculateValues` see the final per-tile values before the best tile is picked, for both moods, and is the pick made from that data only?
2. Does reordering `GetUnits` change anything besides the order (`GetFirstIdleUnit` uses it)?
3. Which components mark a unit as bound: defend region, objective guard, commander, VIP guard, spawner, mind-controlled soldier?
4. What does one alien turn cost today by part (attack search, layers, animation)? The test agent is measuring this.
5. Is a unit's facing and a tile's cover readable for free from existing layer data (`CoverLayer`, `EnemyLOSLayer`)?

## A. The group
- **When:** once at the start of each alien turn, from scratch.
- **Who:** conscious units of the hostile AI side (aliens and Cleaners). Never civilians, local forces or mind-controlled soldiers. Bound units (scout 3) are counted for news but take no role and get no bias.
- **How:** two free units link if they are on the same floor within 8 tiles, or on neighbouring floors within 4. Linked units form a cluster. No line-of-sight test: "silent communication" is the fiction, and it keeps the cost flat.
- **Size:** 2 to 6. A larger cluster is cut into groups of at most 6 around its highest ranks.
- **Leader:** highest rank; then most health; then lowest id. Rank order: praetorian and our commanders (Praetor, Psion Master, Andronx) > leader > officer > elite > warrior > soldier > noncom; machines never lead living units.
- **Leader dead or gone:** groups are rebuilt every turn anyway. The plan was remembered under the leader, so it is dropped; for that one turn the group may only choose *hold* or *fall back*. That is the visible cost of killing officers.
- **Lone units:** vanilla behaviour, plus one pull: with no known enemy they drift toward the nearest group instead of patrolling alone.
- **News:** sightings stay side-wide as in vanilla, so no group ever knows less than today. What travels by distance is only **our additions**: danger tiles (where an ally died or was pinned this round), a seen machine's facing, mines seen, strike zones, and the call "we rush next turn". A group hears another group's news the same turn within 16 tiles, one turn later beyond that.

## B. The plans
Each group has one plan. The plan gives each member a **role**; a role is a bias formula and a place in the turn order. Formulas use only data the game has already computed for that unit (reachable tiles and their cost, cover, how many known enemies see a tile, distance to known enemies) and straight-line distance to an **anchor** tile chosen by the plan.
| Plan | Chosen when | Roles | What the bias rewards | Order | Given up when |
|---|---|---|---|---|---|
| **Hold quiet** | no enemy known to the side for 2 rounds, or the group is inside its start area and outnumbered | all: watcher | tiles with cover that are seen by no known enemy position and face the believed approach; no movement in the open | any | an enemy is seen within 10 tiles |
| **Poke** | enemy known, group has ranged guns, no numbers advantage | shooters | mood `attack`: vanilla. Mood `retreat` after the shot: tiles no known enemy sees, even over tiles with better cover | weakest first | the group loses a third of its members |
| **Pin and flank** | 3 or more members, an enemy group in cover is known | pinners (machine guns, most armour), flankers (fastest, 1 or 2) | pinners: tiles with cover that keep sight on the target. Flankers: tiles 90 degrees or more around the target from the pinners, out of the target's sight until they can fire | pinners first, flankers last | a flanker is pinned or dead; then poke |
| **Gather and rush** | melee or short-range units in the group, or numbers of 3 to 2 | gatherers, then rushers | while gathering: unseen tiles within one move of the target. The rush starts only when at least 3 members (or all, if fewer) can reach firing or melee range this turn; until then nobody steps into sight | toughest first, so reaction fire is spent on him | gathering took 3 rounds: go anyway or fall back by character |
| **Bait and ambush** | the group has not been seen this round and knows a corner or door between it and the enemy | one bait (cheapest unit), the rest hidden | bait: a tile the enemy sees at long range, then back behind the corner in `retreat`. Hidden: unseen tiles with sight on the tiles just past the corner, time units kept for reaction fire | bait last | the enemy does not come for 2 rounds: poke |
| **Fall back** | the group lost half its members, or its leader, or stands in a marked strike zone | all | tiles toward the nearest other group or the UFO door, out of sight first | most hurt first | it has joined another group (next turn's grouping does that by itself) |
| **Strike the rear** | from round 4 on; the side knows where the soldiers are and this group is not in contact | all: raiders | a wide path around the known enemy positions toward their rear or the dropship, never through seen tiles | any | it is seen: then pin and flank from where it stands |
- **Preparation over rounds** lives in a small memory per leader: plan, anchor, rounds spent. It exists only in the running game.
- A unit that is **pinned** keeps its role only if the role is watcher or pinner; otherwise it holds.
- Roles never tell a unit *whom* to shoot. Vanilla's `FindBestAttack` still picks the attack; we only choose where it stands and when it moves.

## C. Surprise and character
- **Weighted choice, not best choice.** Every plan that fits gets a weight; the group draws. The module has its **own random source**, seeded per mission, so the game's own rolls are the same with the module on or off.
- **Memory inside a mission:** a plan that cost a group half its members without a kill counts a third as much for every group that heard of it. A plan that worked counts 1.5 times, but never twice in a row for the same group.
- **No memory between missions.** That would be saved state. Variety between missions comes from the draw and from the crew's make-up.
- **Character (multipliers on the weights; `tactics.json`, never shown):**
  | Who | Likes | Avoids |
  |---|---|---|
  | Secton | poke, fall back early, stay near a leader | rush |
  | Sebillian, Brute, Chieftain | gather and rush, pin | hold quiet |
  | Mantid | rush, strike the rear | poke |
  | Psyon | bait and ambush, hold quiet; officers hang back | rush |
  | Wraith, Stalker | strike the rear, bait; the Stalker is always a flanker | pin |
  | Andron, Gunner, Walker | pin and advance; never fall back | bait |
  | Shield-bearer | first in every order, stands in front of the pinners | flank |
  | Caller | never a role that shows him; hold out of sight (his call needs a turn) | everything in view |
  | Gundrone, Goliath | pinner; the Goliath turns to face the heaviest known machine | flank |
  | Praetor | stays in the middle of his group (his aura reaches 8 tiles) | strike the rear |
  | Psion Master | out of sight of anything that could pin him, within his range | rush |
  | Andronx | behind the machines he steers, never first | bait |
  | Scuttler | rush at known machines only; otherwise hold | pin |
  | Reaper, Brood, Broodling | rush always; no group plans, only the gathering rule | all else |
- **Reactions to our weapons:**
  - *Suppression:* tiles where an ally was pinned this round are danger tiles (-10) for the rest of the round.
  - *Our machines:* a flanker's anchor is the rear arc of a **seen** machine (facing read from the sighting); Lance carriers get the flanker role first.
  - *Smoke and gas:* vanilla already refuses to end in them. Rushers alone may cross plain smoke; nobody crosses gas.
  - *Strike zones:* a group with a member inside a marked zone chooses between fall back and rush, never hold.
  - *Mines:* only a mine the side has seen thrown or seen go off makes a danger tile, radius 1.

## D. What must not break
- **Objectives, defend regions, home areas, evacuation, VIP and terror behaviour:** units bound by them get no bias (scout 3), and the bias can never outweigh `ObjectiveLayer`.
- **Base defence, UOO, endgame:** scripted spawners and their units are bound. The first three rounds of every mission allow only hold quiet, poke and pin (no rear strike on a squad still leaving the dropship).
- **Civilians and local forces:** not included; the module takes units of the hostile AI side only (the side test is scout 3). I agree with the coordinator.
- **Our modules:** the Caller keeps his turn (hidden role); beacon throwers are not moved out of throwing range before they have thrown; a mind-controlled soldier is nobody's group member; machines frozen by the Andronx's death take no role.
- **Reinforcements** join by the normal grouping the turn after they arrive.
- **Morale and panic:** a panicking or fleeing unit is skipped (its moods `flee` and `evacuate` are never touched).
- **Save and load in a plan:** nothing is saved. After loading, every group chooses again at its next turn; a rush in preparation starts its count again. Forgotten, never wrong.
- **Module off in a running mission:** no trace is left on any unit.

## E. Time
- **Budget:** grouping and plan choice at most **30 ms per alien turn**; the bias at most **1 ms per unit**. Both are measured by the module itself and written to the trace.
- **Hard stop:** if either is exceeded twice in a mission, the module stops for that mission and says so in the log.
- The module starts no path search and no line-of-sight test of its own. It never makes the game recompute a layer.
- It will not shorten alien turns. If the test agent finds that the 230 s come from the attack search, that is a separate fix.

## F. Proof
- **Trace** (log level INFO, one line per group and per unit, off by default in the release):
  `[xo.tactics] r7 g3 lead=psyon.officer#412 n=4 plan=pin_flank(w=0.41 of 3) anchor=(34,12,0) | #418 role=flanker tile=(39,15,0) bias=+14 vanilla_best=(33,10,0) why=rear_of_target,unseen | 11ms`
- **Offline (no game, seconds):** the planning code is a plain library with no game types. Tests on small hand-made boards: grouping (distance, floors, size cut, leader), plan fit, the draw with a fixed seed, every bias formula, the 20-point clamp, bound units untouched, pinned-unit rule, time on a 60 x 60 board with 44 units. One test must fail on purpose (a bias of 25).
- **Live, old against new** (test agent; same save, same seed, module off then on, scripted players): three scripts (stand and shoot; advance by bounds; two machines in front) on five maps with three crews, ten seeds each.
  | Measure | Counts as smarter | Would show unfair or broken |
  |---|---|---|
  | shots on our men from the side or rear, share of all alien shots | up by half or more | — |
  | aliens in cover and seen by at most one soldier at the end of their turn | up | — |
  | aliens that neither moved nor fired while an enemy was known | not above vanilla + 10 points | far above: the AI went passive |
  | rounds until first contact | within 2 of vanilla | much later: they hide and the mission drags |
  | alien losses per round in contact | down | — |
  | our losses against the "advance by bounds" script, weaker squad | up by at most a quarter | up by more than half |
  | missions the script still wins on Normal | down by at most 15 points | lower |
  | soldiers lost in rounds 1 to 3 | not above vanilla | above: landing-zone killing |
  | seconds per alien turn | within 5 % | more |
- If a measure lands in the right-hand column, one number in `tactics.json` (`intensity`, 0 to 1, scales every bias) goes down. Stats are not touched.

## G. What this AI cannot do
- It does not learn between missions and has no model of you.
- It does not choose targets; focus fire happens only because positions make it likely.
- It has no path search of its own. A flank that looks near in a straight line can be a long walk; the unit then arrives late or the plan is given up.
- Units still act one after another. Two aliens cannot step out in the same instant; an ambush is reaction fire, with vanilla's rules.
- It knows nothing it has not seen within 3 rounds, so a squad that stays unseen meets a waiting, not a hunting enemy.
- It adds no abilities and changes no numbers. A crew with bad guns stays weak, only better placed.
- It will sometimes be worse than vanilla: a drawn plan can be the wrong one. That is the price of not being readable.
- The balance gates of slices 1 to 9 assumed the vanilla AI. Fights will be harder; how much is only known after the live comparison.

## H. Build order (each step can ship; riskiest assumption first)
| Step | What | Proves | Engineer `ac59fc5a87440b25a` | Reviewer `a029e144ca408ff68` | Test agent `a8f112d90df937a1f` |
|---|---|---|---|---|---|
| 1 | **Observer:** module `tactics`, grouping, plan draw, full trace; no bias, no reorder | hooks, grouping, time budget; game identical on and off | `src/Tactics/**`, `modules.json`, `tactics.json`, library tests | hooks against `D/`, no state on entities | one late mission off and on, same seed: same outcome; timing by part (scout 4) |
| 2 | **One bias:** poke (the `retreat` tile out of sight) and hold quiet | scout 1: a bias moves a unit and the attack choice survives | bias postfix, clamp | bound units, moods never touched | comparison on two maps: cover and unseen-tile measures |
| 3 | **Order and pin and flank** | scout 2: reordering is safe; roles work together | `GetUnits` postfix, roles | Caller, beacon, mind control untouched | side and rear shot share; machines script |
| 4 | **Gather and rush, fall back** | memory over rounds; forgetting after a load is harmless | plan memory per leader | save and load in a rush | save in round N, load, compare; rounds 1 to 3 losses |
| 5 | **Bait and ambush, strike the rear, characters, reactions** | variety without unfairness | weights and characters as data | every [GAME] risk of D | the full table of F |
| 6 | **Tuning and freeze** as `mods/_xo_slice10` | — | `intensity` and weights only | whole module | final numbers into `docs/live-tests.md` |
- After each step the module can stay at that step for the release. Steps 1 to 3 are the slice; 4 and 5 are worth it only if 3 already reads as smarter in the table.
- Files: only `mods/_xo_next/src/Tactics/**`, `assembly/common/tactics.json`, one line in `modules.json`, `NOTES.md`. No template, no `balance/` file.

## Decisions for the coordinator
1. **Bias on the result instead of layers on units** (no saved state), at most 20 points.
2. **Groups by distance without line of sight**, 2 to 6, rebuilt every turn; killing the leader costs the group its plan for one turn.
3. **Sightings stay side-wide;** only our extra news travels by distance.
4. **No memory between missions.**
5. **Cleaners get it, civilians and local forces do not.**
6. **Nothing but hold, poke and pin in rounds 1 to 3.**
7. **One knob, `intensity`,** is the only answer to "too hard"; default 1.0 until the live table says otherwise.
8. **Steps 4 and 5 are conditional** on step 3 showing a gain.

## Decisions only the user can make
None now. After the live comparison there may be one: if fights turn out much harder, whether he wants that or a lower `intensity`.
