# Slice 8 build spec — "Hell Let Loose" (2026-12-22)

Same format as `docs/design/slice-7-spec.md`. Built in `mods/_xo_next/` **after slice 7 is frozen** as `mods/_xo_slice7/`. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code, read for this spec · **[?]** not verified · **[GAME]** only a start of the game can prove it.
Nothing was run in game. I wrote this one file only; the simulation used a scratch copy of `balance/`.
Ground rules applied: **live tests are paused by the user**, so every package must be provable offline and section I keeps one short [GAME] list · every code part has a switch in `assembly/common/modules.json` · no shipped template renamed or deleted · every new toy has an alien answer · every number is also checked for the smaller player (16 seats, armour and guns one tier behind) · each offline gate runs in about a minute and has one case that must fail.

## Amendments (on top win; facts in `slice-8-handoff/scouts.md`)
1. **Blood gas:** the damage field `morale` is never applied by the game. `alien_cloud_blood` works by `suppression` (data): men inside lose time units and are pinned. Real morale loss is not built.
2. **Rally whistle = code part `rally`** (switch): panic is one moment (time units 0, morale +30), it leaves no state. The whistle gives soldiers within 6 tiles who broke this turn half of their time units back and raises morale; once per turn and whistle.
3. **Kills by strikes belong to nobody:** no kill or XP for the caller, no friendly-fire mark. Accepted; the item text says it. Dead civilians count against us as always.
4. **The number of shells is a maximum:** the first tile of the blast's list is always hit, the rest are random, blocked or occupied tiles are dropped. `xo_strike.py` calculates with the maximum; the text says "up to".
5. **Vehicle mortar: possible by data** (`ExplosionVector.SpawnOnExplosion` on the ammunition; models `vehicle_smokelauncher`).
6. **Long alien turns stay in slice 9:** no single setting; fighting costs the time, not the number of aliens. Our "normal speed" numbers were real seconds x 3 and overstate it.
7. Vanilla soldiers already drop their weapon when they flee and can go berserk: alternative 4 is closed.
8. **Local forces = small code part `locals`** (switch), because number and loadout are in C# (`TemplateProducers.cs:127`): after `xo_liaison` terror sites get half as many locals again (rounded up) and their loadout is one stage ahead of vanilla's date. No groups of three, none in base defence. Their kills are theirs. Without the module: vanilla.
9. **Alien beacon, two steps instead of three:** the beacon marks all five tiles directly with countdown 2 (no scatter needed). The marking blueprint has a priority above 105, so that smoke cannot erase it. Not in rounds 1 and 2: armed by a countdown on the item (AI importance 0 before); fallback a small code check.
10. **Field officers:** one per crew from terror 0, two from Cruisers on, carry a beacon; where a crew has no officer outside, one warrior or elite becomes the field officer, heads unchanged. None in bases, UOO sites, the endgame and Mantid crews. He must be told apart by eye (name at least; loadout or colour if cheap).
11. **Alien clouds from day 194:** Sebillian acid, Psyon blood gas, Wraith dense smoke, one carrier per crew.
12. **Looks of a marked tile:** own small bundle (`art/xo_slice8_fx/`): flat amber ring on each of our shell tiles (vanilla smoke on the marker), standing violet column on each tile of the alien lance. Every marking blueprint carries `LightRange`, `LightIntensity`, `LightAngle`, or it stays dark at night. Effects are drawn on every explored tile, dimmed in fog.
13. **`strikewarn` is part of the rule, not an extra:** the log line and a sound come with every marker and beacon, also on tiles never explored. Whoever stands on a tile has explored it and sees its mark. Like `wings`, it cannot be switched off while beacons exist.
14. **The chain, corrected** (`scouts.md`, section B; replaces B.1 to B.3): marker with radius 0.6 -> at the end of that round a harmless **zone** over every tile that can be hit, plus **one spawn entry per shell** -> impact one round later. The zone shows the whole danger, the rings show where shells come down. The zone's `morale` value hurts nobody but makes the AI leave (a plain countdown does not). Shell counts are maximums ("up to six", about 5.5 on open ground); no code for exact numbers.
15. **Shell radius 1.4** instead of 1 (neighbours would take only 25 %).
16. **Module `roofs` is cut:** roofs protect by themselves.
17. **Gate C4 counts time units, not steps:** from any tile of the zone (area plus blast radius: artillery 4, battery 6) a soldier with half his time units, weak kit included, must reach a safe tile on open ground. If the battery fails, make it smaller.
18. **Strafing run = a line of 9 tiles, by code** in `airsupport` (it needs code anyway): from the thrower through the marker, zone and warning like all strikes. Fallback if it gets big: a round pattern by data.
19. **Heavy battery:** the zone also covers tiles behind walls it can break; the always-on warning module lays it without asking the walls. If that is not cheap, the battery is cut (cut line 6).
20. **3 x 3 machines** are hit once per blast at 25 to 100 %, riders never: no special rule. **No guard for loading** (scout 8).
21. **The airstrike marker** is handed out at mission start by one small hook in `airsupport` (`skillitems` was never built).
22. **Test mod `mods/xo_striketest`** (own UID, dev only): strikes, clouds and code are built there first, as `xo_airtest` was for slice 7, and move into `_xo_next` after the freeze of slice 7.
23. **The battery has shells for four artillery strikes per mission**, the heavy battery for one (section B said 2 markers per soldier: 32 would beat the guns). Enforced by code in the always-on part: with none left the throw is refused, with the reason in the tooltip; the number left is shown on the marker. Vehicle mortar: 4 rounds as before.
24. **Result of `tools/xo_strike.py`, third run** (arithmetic, not seen in game; `slice-8-handoff/tables.md`), with the days the research tree allows (battery and mortar 170, airstrikes 130): all strikes together, worst mission day: big squad 5.0 / 18.7 % of the guns' damage (crew leaves / stays), 16 seats one tier behind 9.1 / 34.2 % (limits 15 / 35; tight, 6 enemies near a marker would fail). Damage artillery 55, battery 85, bombs 80. Alien lance: kinetic, exactly five tiles, one dead if nobody moves, 28 % of a Hunter that stays.
25. **Field officers, final** (replaces the "where a crew has no officer" part of 10): the field officer is an own unit in every crew that has a beacon, ordinary officers never carry one. Vanilla officer body, 10 to 15 % taller, with **near-black plates and bright violet bands** (the colour of the alien lance; the same sign on all three), one texture each for Psyon, Sebillian and Wraith. Names of enemies are not shown in battle, so the body must tell.
26. **Locals, corrected numbers:** vanilla terror sites have 3 to 4, with `xo_liaison` 5 to 6.
27. **The zone ignores walls for every one of our strikes** (widens 19): damage to walls adds up, so a later shell can break a wall and reach the tile behind it. The always-on warning module lays the zone over the full area plus blast radius, walls or not. A marked tile that stays safe is fine; an unmarked tile that is hit is a fault.
28. **Beacon as built** (replaces "marks all five tiles directly" in 9): one shell on the centre tile, the code's violet zone shows the five tiles from the moment the beacon lands. **No warning, no strike:** if the zone cannot be laid, the code removes the shells or the lance and logs an error.
29. **Prices, rockets per turret (3 EMP, 2 chemical) and the AI's worth of alien throws (beacon 100, acid and blood gas 35, smoke 25) accepted** as in `tools/xo_fire.py`; compared with the grenade and HEVY builds of slices 4 and 5. The AI numbers are guesses until a game shows them.
30. **WP 8:** `xo_fs_heavy_battery` must ask for `item/weapon/alien_beacon`, not `item/xo_spotter_beacon`.
31. **Final looks** (`art/xo_slice8_fx/`, prefabs `GC-::-effects/xo_strike/`): `xo_strike_ring` our shells, `xo_strike_zone` our zone, `xo_strike_column` the alien zone, `xo_strike_lance` the lance's own shell; the mark stays vanilla smoke. **The light sits on the zone blueprints** (range = zone radius + 1), not on a shell: a shell can be dropped on a blocked tile, the zone always exists.
32. **Airstrike by plane:** Angel and Phantom (also H4) strafing run, Gemini (also H4) bombs, Falcon none; column `strike` in `balance/air_aircraft.csv`. A marker is handed out only when `xo_fs_airstrike` is finished. One marker per mission, however many fighters wait.
33. **From the content review:** dense and thermal smoke radius 3, thermal stun about 5 / 22 (free vanilla smoke was better than ours) · chemical cloud is of type `gas`, so filters help and machines are immune (EMP is for those) · artillery $25,000, heavy battery $75,000 (a strike drives out of cover, it seldom kills; two artillery strikes cost about half a MK1 rifle) · `alien_beacon` is not `Junk` · whistle morale once per soldier and turn · texts: "anybody in the zone can be hit", "best for driving them out of cover", dense smoke does not stun our own men, a new cloud replaces a weaker one, gas protection stops blood gas.

## Facts first
**Settled by lookups for this spec [V code / V]:**
1. **A delayed blast is data.** An `EnvironmentEffect` with a countdown trigger counts rounds (at round end, or at round begin with `StartOfTurn`). Its state is a `Turns` component on the effect entity (`CountdownEnvironmentEffectTrigger.cs`), next to `EnvironmentEffectState`: ordinary components of a board entity, like the Reaper Zombie's and the fire's.
2. **Scatter is data.** An explosion's `spawnInExplosion` places a template on the centre tiles the blast reached, either with a chance per tile or as an **exact quantity on random tiles** (`ExplosionDamage.cs:290-320`). Fire rounds already use the chance form (slice 4, shipped).
3. **The AI understands both ends.** `HazardLayer` scores every tile that holds an environment effect against the unit's resistances, so aliens leave marked tiles. The AI's grenade score adds the worth of what the blast spawns (`ExplosionDamage.GetAIDamageScore`), so an alien will throw a beacon like a grenade.
4. **Clouds are data.** A cloud tile carries `AccuracyReduction` (smoke 10) and damage on enter, move and end of turn with the fields direct, stun, morale, suppression, `empDamage` and armour, plus dissipate and spread handlers. Vanilla has `smoke_heavy_1x1`, `poison_1x1`, `stungas_1x1`, fire.
5. **Local forces have a gun ladder already:** loadouts `human^local_forces^soldier^{ballistic,laser,plasma,weapon1_armour1_*,…}` exist.
6. Vanilla's own delayed grenade builds its effect in code at the end of the turn; we do not use it. Our markers are blueprints.

**Scout questions (must be answered before the package that names them starts)**
1. Who is the attacker of a blast that comes from a spawned blueprint (kill credit, civilian penalty, morale of the squad)?
2. Does the blast stop at walls and floors, and can code tell that a tile has a roof above it?
3. How often is a 3 x 3 machine hit by one blast that covers several of its tiles, and what happens to its riders?
4. Does a negative `morale` value in a damage block raise morale? If not, where does panic end?
5. Is an effect blueprint drawn under fog of war, and which vanilla effect prefab reads clearly as "marked tile"?
6. Can a fired round spawn a blueprint where it hits (`spawnOnImpact`), for a vehicle mortar?
7. Where do local forces get their number, loadout and AI (spawn tables by date?), and whose kills are theirs?
8. What was the cause of the slice 3 proximity-grenade fault after loading, and does it apply to a blueprint with a countdown?
9. At mission creation, how are player squadrons near the site read (slice 7 scout names `GeoscapeNavigationSystem.DistanceToTarget`), and was the item hand-out at mission start (slice 4 `skillitems`) built?
10. What costs the time in a long alien turn (backlog 11)? Only if one setting answers it does it join this slice.

## A. The phase
- No phase of its own. Fire support enters from day 130 (first terror site), clouds from day 170, heavy battery later [V `xo_tree.py show`].
- **Parity:**
  | Player gets | Aliens answer | From |
  |---|---|---|
  | artillery marker | **beacon** carried by officers: a lance from orbit on marked tiles | day 130 |
  | heavy battery, vehicle mortar | **bombardment**: two beacons per crew from Cruisers on | day 241 |
  | airstrike with a fighter on station | the same strike for them when their hunters hold the sky and we sent no fighter | with `airsupport` |
  | dense smoke, EMP cloud, chemical | blinding smoke on our snipers, acid on plates, blood gas on nerve | day 170 |
  | local fireteams, rally | Callers and teleport waves already shipped (slices 3, 5); more of them in terror crews, heads unchanged | — |

## B. How a strike works (both sides, data)
1. **Mark.** A thrown marker (`xo_marker_*`, grenade arc and range, so line of sight and throw room decide where it can go). Its blast does no damage and spawns the **marker blueprint** on the centre tile.
2. **Ranging, end of that round.** The marker's countdown ends: a zero-damage blast of radius R spawns an exact number of **incoming blueprints** on random tiles of the area. Now the exact tiles are visible, for a full turn of each side.
3. **Impact, end of the next round.** Each incoming blueprint explodes and deletes itself.
- So nobody is hit by a tile he could not see for one whole turn of his own. That is the rule "never a random loss".
- **The marker soldier may die:** once the marker is down, the strike comes. An alien officer killed before he throws means no strike.
- **Save and load:** every step is a board entity with vanilla components (fact 1). No state of ours. Scout 8 decides whether a guard is needed.
- **Roofs:** the marker is thrown, so it lands where a grenade can. Inside a building the blast is confined by what stops blasts (scout 2). Code part `roofs` (switch): incoming tiles under a roof are removed for the light strikes; the heavy battery ignores it. Without the module shells also land indoors.
- **Civilians and our own:** shells hit whoever stands there. Terror sites keep their civilian penalty (scout 1 says who pays it).

**Strike table (`balance/strikes.csv`, new; targets as results)**
| Strike | Marker | Area | Shells | Each shell | Carried |
|---|---|---|---|---|---|
| Artillery | `xo_marker_artillery` | radius 3 | 6 | blast radius 1, about one grenade | 2 per soldier, built per piece |
| Heavy battery | `xo_marker_battery` | radius 4 | 8, impact one round later | radius 2, breaks walls and roofs | 1 per mission by weight and price |
| Airstrike (guns) | `xo_marker_strafe` | a line of 9 tiles | 9, one per tile | no blast, heavy suppression | 1, only with a fighter on station |
| Airstrike (bombs) | `xo_marker_bomb` | radius 2 | 3 | radius 2 | 1, only with a missile hunter on station |
| Vehicle mortar | turret `xo_vehicle_mortar` | radius 2 | 3 | radius 1 | 4 rounds; needs scout 6, else thrown from the hull's stock |
| Alien lance | `alien_beacon` | radius 1, all 5 tiles | 5 | no scatter: exact and deadly | one officer per crew |
| Alien bombardment | two beacons | as above | | | Cruiser and later |
- **Shape tells the side:** ours is wide and scattered, theirs is small and certain.
- **Getting out must be possible:** every tile of a pattern lies at most 3 steps from a tile outside it.

## C. Balance: guns stay the weapon
- **A strike moves the enemy; guns kill him.** Aliens leave marked tiles (fact 3). A strike is strong only on those who cannot leave: the pinned, the stunned, machines boxed in. So the best use is: pin them with fire, then shell them.
- **Gates (new `tools/xo_strike.py`, reads `strikes.csv`, the crew tables and `xo_power.py`; no game needed):**
  1. All strikes a squad can bring to one mission deal at most **15 %** of what its guns deal in the 5 turns of `xo_power.py`, counted against a crew that leaves the tiles, and at most **35 %** against a crew that stays.
  2. One alien lance on a squad that stays kills at most **2 soldiers of 16** in the weaker kit and **1 of 24** in the best; on a squad that moves, none.
  3. One artillery strike takes at most a third of a Mastiff, URSA or Siege at full health (after scout 3).
  4. A soldier pinned to half his TU can still leave every pattern (step count from B).
  5. Run for both squads: 24 seats with the phase's best kit, and 16 seats one tier behind. Crews of slices 4, 5 and 6.
  - **A case that must fail:** the tool ships with a fixture strike of 20 shells; the gate run is only green if that fixture is rejected.
- **Price:** every marker is built and used up. Prices so that a mission with two artillery strikes costs about one MK1 rifle.
- **Tanks:** a strike is the answer to a Lance team in cover, and the alien lance is one more reason not to park a column. Facing armour does not apply to shells from above.
- **How the first strike against the player should feel.** An officer he has seen before throws something that does not explode. A column of light stands on five tiles around one of his men, and the log says what it is. He has his whole turn. If he moves the man, the lance burns an empty street and a wall, and he has learned the rule without a loss. If he ignores it, he loses that man and knows why. From then on every officer is a target before anything else, and that is the fight we want.

## D. Clouds (data)
| id | Built from | Effect | Side |
|---|---|---|---|
| `xo_smoke_dense` | `smoke_heavy_1x1` | accuracy through it much lower than smoke (target: a sniper's aimed shot under 15 %) | both |
| `xo_smoke_thermal` | smoke child | as dense, plus light stun to anything alive inside | ours |
| `xo_cloud_chem` | `poison_1x1` | direct damage of type chemical each turn; filters and the Fox help | ours |
| `xo_cloud_emp` | gas master with `empDamage` | hurts machines and shields inside, nothing else | ours (rocket, HEVY round) and theirs |
| `alien_cloud_acid` | `poison_1x1` with the armour field | eats armour of suits and plates; little health | theirs |
| `alien_cloud_blood` | gas master with `morale` | nerve drops each turn inside | theirs |
- Carriers: grenades, HEVY rounds and vehicle rockets from parts that exist (slice 4 ladder). Alien clouds as grenades in existing loadouts, one per crew.
- Clouds obey the same gates as strikes for damage, and one more: a dense smoke screen may never make a whole crew untouchable for more than two turns (dissipation chance in the table).
- **Needs code:** nothing, unless a cloud must act on something the fields do not cover.

## E. Local forces and rally
- **Local fireteams (`xo_liaison`), data:** terror and base-defence sites get local soldiers in groups of three with the loadout of the war's stage (ballistic, then laser, then plasma; fact 5). Numbers stay vanilla's; scout 7 names the tables. They are bait and extra guns, never the win.
- **Rally (`xo_rally_doctrine`):** a soldier of rank sergeant or higher carries a **signal whistle** (`xo_rally`, an item with its own button like a medikit): soldiers within 6 tiles recover from panic and gain nerve, once per turn. Data if scout 4 is yes; else code part `rally` (switch) with one hook where panic ends.
- **Panic on both sides** stays vanilla's. "Fire wildly, drop the weapon" is not built (see alternatives).

## F. Code parts (each with its switch)
| Module | Does | Without it |
|---|---|---|
| `airsupport` | at mission creation: a player squadron with a strike-tagged fighter (slice 7 tag) within reach puts one airstrike marker into the squad; if alien hunters are near and no fighter of ours, the crew gets one extra beacon | no airstrike at all; nothing else changes |
| `roofs` | removes light incoming tiles under a roof | shells land indoors |
| `strikewarn` | a countdown number on marked tiles and one log line when a marker or beacon lands | the marker's own effect is the only warning |
| `rally` | only if scout 4 says data cannot | whistle not built |
- No module stores state. Only the C# engineer edits `src/`, `modules.json`.

## G. Research (the list is full)
All eight rows have first days from 130 to 194, outside the forbidden window 215-273. Four become autocompletes because they only unlock builds: `xo_smoke_ladder`, `xo_chem_gas`, `xo_emp_cloud`, `xo_rally_doctrine`. `xo_fs_artillery` drops to 3,000 points. Timed rows left: artillery, airstrike, heavy battery, liaison.
| Open projects, mean / worst [V my simulation, 40 runs] | day 200 | day 230 | day 240 | day 250 | day 270 | day 300 |
|---|---|---|---|---|---|---|
| slices 1-7 | 9.5 / 17 | 11.6 / 18 | 11.6 / 19 | 13.2 / 19 | 10.5 / 18 | 11.4 / 16 |
| slices 1-8 today | 9.9 / 17 | 12.4 / 19 | 12.4 / 21 | 13.9 / 21 | 11.4 / 16 | 12.3 / 20 |
| slices 1-8 with the changes | 9.7 / 17 | 11.8 / 19 | 11.9 / 20 | **13.1 / 19** | 10.9 / 16 | 11.5 / 17 |
- All rows reached in 100 % of runs. Every row gets a real reward: the markers, the clouds' carriers, the whistle, the fireteams.

## H. Machines and big squads on the map
- 16 to 24 soldiers stand close at the start. The alien lance may not be thrown in rounds 1 and 2 (the officer's loadout arms it by a countdown on the item, or the crew table places officers away from the landing zone; table agent chooses what data allows).
- 3 x 3 machines: scout 3 first. If a machine is hit once per covered tile, shells get no blast against `EMPVulnerable` footprints larger than one tile, by a damage-type resistance on the hulls.
- Riders are hurt only through the wreck rule that exists (slice 6).

## I. Tests
- **Offline, each about a minute:** `x2.py validate` · `xo_tree.py check` · `xo_strike.py` gates of C with its failing fixture · `xo_crews.py check` (bands unchanged, because strikes are not in `xo_power.py`) · a chain check: every marker's blast names a blueprint that exists, whose countdown and blast name the next, ending in a damage block; one broken chain as the failing fixture.
- **Only the game can prove (short list, scripts written now, run when the pause ends):**
  1. A marker thrown, saved and loaded in each of the three steps: strike arrives once, on the tiles shown.
  2. An alien officer throws his beacon without being told to, and aliens walk off tiles we marked.
  3. Marked tiles are visible and readable at normal zoom, also at night.
  4. A machine on nine tiles takes one hit per shell.
  5. Fighter on station gives exactly one marker; none without it.
- **Final list (user):** section "In-game check".

## J. Work packages
**Hand-off board:** `docs/design/slice-8-handoff/`, one file per owner (`scouts.md`, `tables.md`, `tree.md`, `strikes.md`, `clouds.md`, `enemies.md`, `code.md`, `art.md`, `tests.md`).
| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 0 Scouts 1-10 | scout swarm; C# engineer for 2, 3, 8, 9 | `scouts.md` | — | now |
| 1 Strike tool and tables | mod-engineer | `tools/xo_strike.py`, `balance/strikes.csv`, `balance/clouds.csv` | scouts 1-3 | now (new files only) |
| 2 Strikes | mod-builder | marker items, marker and incoming blueprints, builds; vehicle mortar | 1, scouts 5, 6 | yes |
| 3 Clouds | mod-builder | six cloud blueprints, grenades, HEVY rounds, rockets, builds | 1 | yes |
| 4 Enemy side | mod-builder | beacon, officer loadouts, alien cloud grenades; crew rows through `xo_crews.py` | 1, 2 ids | yes |
| 5 Local forces, rally | mod-builder | spawn tables, loadouts, whistle | scouts 4, 7 | yes |
| 6 Code | mod-engineer | `src/**`: `airsupport`, `roofs`, `strikewarn`, maybe `rally`; `modules.json`, `NOTES.md` | 2 ids, scouts 2, 9 | — |
| 7 Art | art-builder | icons for markers, grenades, whistle; marker effect only if scout 5 finds no vanilla one | 2, 3 | yes |
| 8 Research | mod-builder | changes of G, `xo_tree.py gen --slice 8` | 2-5 | — |
| 9 Live scripts | mod-builder | `tools/harness/scripts/s8_*.txt`, `--dry` checked only | 2-6 | yes |
| 10 Review, freeze | mod-reviewer, main | findings; README, catalog, test list lines, `mods/_xo_slice8` | all | — |

## K. Risks and cut line
- **The whole strike rests on a chain of three data steps that no vanilla content uses in this order.** Each link exists alone (facts 1, 2); the chain is on the [GAME] list. Fallback: one step less (marker explodes itself after two rounds, no scatter).
- **Readability decides fairness.** Without `strikewarn` the only tell is an effect prefab.
- **Balance without play:** the gates of C are arithmetic on tables; they cannot see a map where the squad has nowhere to go.
- **Cut line, first to go:** (1) alien air strike in `airsupport`, (2) vehicle mortar, (3) thermal smoke and chemical cloud, (4) `roofs`, (5) local fireteams, (6) heavy battery. **Never cut:** artillery marker, alien beacon, the one-turn warning, dense smoke, EMP cloud, the gates and their failing fixtures, the research changes.

## In-game check (lines for `docs/final-test-list.md`)
1. Throw an artillery marker: tiles are shown at the end of the round, shells land a round later, aliens try to leave.
2. An alien officer marks your soldier: you see it, you have a turn, moving saves him.
3. Save and load between mark and impact: the strike still comes, once.
4. Dense smoke blinds a sniper; an EMP cloud hurts a droid and no soldier; acid eats armour.
5. A fighter kept over the site gives one airstrike marker.
6. Local soldiers stand in groups and carry lasers late in the war; the whistle ends a panic.

## Alternatives, with my recommendation
1. **Calling fire: thrown marker (chosen) or a radio button with free targeting.** The button needs a new ability on the bar and a targeting mode, neither proven, and removes line of sight as a limit. Marker.
2. **Strike continues after the caller dies (chosen) or is cancelled.** Cancelling needs code and saved state, and punishes the player twice. Continues.
3. **Frontline mission (24 soldiers and allies against waves) now, or in slice 9.** It needs a new mission type, waves and a map rule, none provable offline. Slice 9, with the Dreadnought and Mothership missions.
4. **Panic that drops weapons or fires wildly, both sides: now or never.** It changes vanilla's panic for every unit and cannot be judged without play. Not in this slice; decide after the user's playthrough.
5. **Long alien turns here or in slice 9.** Here only if scout 10 finds one setting; otherwise slice 9 as planned.
6. **Decision only the user can make:** none.
