# Slice 6 build spec — "Iron Division" (2026-12-22)

Same format as `docs/design/slice-5-spec.md`, read together with its 21 amendments. Built in `mods/_xo_next/` **after slice 5 is frozen** as `mods/_xo_slice5/`; section J says what may start earlier. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code, our tools or our `src/` · **[?]** not verified · **[GAME]** only play can prove it.
Nothing was run in game. I wrote this one file only; simulations used a scratch copy of `balance/`.
Ground rules applied: the user tests once, after slice 9 · vanilla bodies and vehicle prefabs with our textures, no mesh swap · every code part has a switch in `assembly/common/modules.json` · crews replace units, never add heads · balance only with `tools/xo_power.py` (5 turns, real clip, reloads paid) · crews at most 10 points behind the squad · no shipped template renamed or deleted · looks go by ArmorID or template path · a shot's damage type comes from the clip · modules are delivered with a hull, never "built in".

## Coordinator amendments (these win over the text below)
1. **Prices, upkeep and build time** (corrected after the content review) stand in `balance/hulls.csv`, not in the "Price at least" column of section D: Hunter $250,000 with the M.A.R.S.'s upkeep of $5,000, Scimitar $350,000, Siege $500,000, Spiritwolf $450,000, Timberwolf $800,000. Rebuild = half the price, sale = a quarter. Aim: at equal money and day no hull is worse than a M.A.R.S. with the plates of that day. The Hunter, Scimitar and Siege prices in `slice-6-handoff/scout-income.md` are outdated.
2. **Walker = rank `sniper`, Goliath = rank `gundrone_heavy`** (free in the data; `slice-6-handoff/scout-data.md`).
3. **Scimitar keeps LMG and smoke launcher:** both are in hand at once, because our patches make every machinegun turret `MainHand` and the launcher `OffHand`. (A `TwoHanded` turret would hide an `OffHand` gun, `EquipSet.cs:90`.)
4. **Mechs on Andron bodies and the Walker use stairs, doors and steps, but do not vault or climb:** the bodies have no clip for it and would slide over. The Enforcer (Brute body) has every clip and may vault. So the Walker "climbs after your infantry" by stairs only; its texts say so.
5. **No repair time:** vehicles are fully healed when the team returns (`StrikeTeamSystem.cs:473`). Cut "repair time rises with the hull" and "faster repair" as rewards; do not remove the flag. The brakes on the armada are price, upkeep, build time and losing a hull for good.
6. **Scale works only for `mesh` looks** (`LooksConfig.cs:80`) and leaves held items at normal size. Code package: allow `scale` with texture looks and add a `scaleHeld` switch per look (turrets, the Goliath's shell). Hit chance does not follow the scale.
7. **`facing` stays:** one hook, a prefix on `SingleTargetDamage.HandleInterveningArmourDamage`; use `AttackerAddress`, not the blast centre. The AI ignores armour and facing.
8. **Wreck cover is cut.** The tile becomes free, the wreck is an item, as in vanilla.
9. **Every own actor needs** `RecoveredBody` and `Rank`; mechs that open doors need `Interact`; the Enforcer goes into the `bruteik` fallback list.
10. **Research:** slices 1-6 stand at mean 12.9 (limit 13) and worst 21 (limit 20) on day 250 after the five row changes; the tree agent trims a little more in slice 6.

11. **Enforcer rides the Andron body** (`andron_tier2_large`), not the Brute: the trial still showed snout, spines and tail. So none of the mechs vaults or climbs (amendment 4 holds for all three); drop the `bruteik` entry of amendment 9.
12. **Mechs get bolt-on armour** if the trial convinces: rigid parts of our own on single bones of the vanilla body, no replaced body and no skinning. Needs a small code part in `Looks`. Fallback: paint only.
13. **Big machines (user, 2026-12-22):** the APC **Mastiff** (`xo_apc_mastiff`, 6 riders, one mount with main gun and machine gun) and the mech **URSA** (`xo_mech_ursa`, 3 x a soldier) join this slice on a 3 x 3 tile footprint if the prototype `mods/xo_bigtest` proves it. The URSA then takes the Enforcer's place at the top of the mech line (same project, price and gate); the Mastiff comes beside the Hunter, dearer and slower. Until that is decided, **nobody builds the Enforcer's actor, pictures or texts**; everything else goes ahead. If it fails, the Enforcer is built as in amendment 11 and both models are stored. Facts: `slice-6-handoff/scout-big-machines.md`; models: `art/xo_big_machines/`. **DECIDED 2026-12-22: both go in, the Enforcer is dropped; see `slice-6-handoff/big-machines.md`.**

Proof: `slice-6-handoff/scout-code.md`, `scout-data.md`, `scout-income.md`.

## A. The phase
- This slice has **no phase of its own**. Its content enters the campaign from the first Destroyer (day 73) to the Harvester (day 274) [V `xo_tree.py show`, first days of the rows].
- **New for the player:** three tanks (Hunter, Scimitar, Siege), three mechs (Spiritwolf, Timberwolf, Enforcer), mech guns in three steps, composite plates, a field workshop. Any seat may hold a machine (slice 1 rule; limit = seats on all three dropships and both teleporters [V `squads.csv`], final transporter 24 [slice 5 amendment 10]).
- **Parity (rule 8): every toy has an answer**
  | Player gets | Aliens answer | From |
  |---|---|---|
  | Hunter, Scimitar | **Lance** carriers: one anti-armour gun in every crew that can meet a tank | Destroyer, day 73 |
  | Spiritwolf, mech guns | **Goliath** heavy drone, built to duel one machine | Abductor, day 194 |
  | Timberwolf, Siege | alien **Walker**, a machine that climbs after your infantry | Cruiser, day 241 |
  | Enforcer | Walker and Goliath together in Battleship and endgame crews; Scuttlers and the Andronx already there (slice 5) | day 274 |
  | composite plates | Lance wears armour down (`ArmourDestruction`) | with the plates |
  | facing armour (code) | the same rule for their machines | — |

## B. Research budget (lesson 4)
**Today** [V my simulation, 100 runs, scratch copy; `hide_when` not modelled]: slice 6 adds about 1 open project from day 210 on and raises the worst run from 20 to 22 at days 240-250. Seven of its twelve rows cost lab time; `xo_tank_siege` (first day 215) and `xo_mech_enforcer` (257) open inside the peak.

**Changes (rows unshipped; ids stay)**
| Row | Change | Why |
|---|---|---|
| `xo_mech_enforcer` | evidence = `item/alloys_ultradense` only; the Goliath and Andronx wrecks become its engineering cost | loot gate, day 274 |
| `xo_tank_siege` | evidence = the Goliath wreck only; science + `xo_mech_guns_rail` | loot gate; the heavy tank comes after its gun |
| `xo_vehicle_plates` | science + `xo_mech_spiritwolf` | not open beside the first mech |
| `xo_mech_guns_mag` | 3,000 points | a gun step, not a frame |
| `xo_field_workshop` | 0 points, `research_duration_autocomplete` | it only unlocks builds that cost money |

**Result** [V same runs]:
| Open projects, mean / worst | day 150 | day 210 | day 240 | day 250 | day 270 | day 300 |
|---|---|---|---|---|---|---|
| slices 1-5 | 8.5 / 13 | 8.8 / 15 | 11.6 / 19 | 12.3 / 20 | 10.6 / 17 | 9.2 / 16 |
| slices 1-6 today | 8.4 / 14 | 9.9 / 18 | 12.5 / 22 | 13.3 / 21 | 11.8 / 20 | 11.0 / 18 |
| slices 1-6 with the changes | 8.4 / 14 | 9.3 / 17 | **11.9 / 18** | **12.7 / 18** | 10.9 / 17 | 10.7 / 17 |
- Reach by day 360: all seven timed rows 100 %.
- Whole tree with these changes: 13.9 / 23 on day 250. The rest of the worst case belongs to slices 7-9. **Rule handed to them now:** no row of slices 7-9 with lab time may have its first day between 215 and 273; it takes a Harvester or Battleship loot gate or becomes an autocomplete.
- **Gate for the tree agent:** `xo_tree.py check` 0 errors; no `planned:` reward left in slice 6; mean on day 250 not above 13, worst not above 20 for slices 1-6.

## C. Bodies: what carries each machine, and what a render must prove first (lesson 2)
All player machines stay **species `mechanical`** (seats, funding, armoury, repair work only there [V code, slice 4]). The visible body is chosen by our Looks module, which swaps the whole prefab key and can scale it (`scale` in `LooksConfig`, applied in `SkinBinder`, held items kept at size [V code our `src/Looks`]; whether it works on the texture-only route is scout 1).
| Unit | Carried by | Scale | Render must prove |
|---|---|---|---|
| Hunter | `mechanical/xenonaut/mars_steel` | 0.9 | turret weapon still on the palm; paint (sand, low) |
| Scimitar | `mars_steel_extra_armour` | 1.0 | paint (olive, white markings); secondary visible |
| Siege | `mars_steel_extra_armour` | 1.2 | does not cover the neighbour tiles' units; tracks on the floor |
| Spiritwolf | `andron/default/andron_tier3` | 1.2 | feet on the floor in walk, aim, death; gun in both hands |
| Timberwolf | `andron/default/andron_tier2_large` | 1.3 | the same; told apart from Droid MK4 and Andronx by size and paint |
| Enforcer | `brute/default/large_powerarmor_helmet` with our shipped IK repair | 1.3 | the repair still runs under a `mechanical` key; LMG and cannon sets; fallback `andron_tier2_large` at 1.45 |
| Goliath (alien) | `drone/default/cyberdrone_heavy` | 1.35 | shell and gun follow the scale; told apart from the Gundrone |
| Walker (alien) | `andron/default/andron_tier2_large` | 1.45 | fits under a Cruiser door and ceiling |
- One sheet shows **all Andron-based units side by side** (Elite, Andronx, Droid MK3/4, Spiritwolf, Timberwolf, Walker). If two cannot be told apart at game distance, the paint changes before anything is built.
- **Rules and room (lesson 5) [V code]:** every unit stands on one tile; `BodySize` changes hit chance only. So a mech is one tile in the rules and only looks bigger. Scale ceiling for anything that goes indoors: 1.3 (player), 1.45 (Walker, checked against a door).
- **Not used:** `mars_new`, `old_ares`, `gun_drone2_anim` (unfinished [V slice 4]); the Ares hull stays vanilla's own hover tank.

## D. Player machines (exact ids)
- **Tanks:** rank `xo_tank` (enum patch like `xo_droid`), one GC actor `actor/combatant/mechanical/xenonaut/xo_tank/default.json` on `vehicle.json` **with** `Crushing`; ST actors `xo_tank_hunter`, `xo_tank_scimitar`, `xo_tank_siege` (HP and TU live there [V slice 4 code.md]); armour items `xo_hunter`, `xo_scimitar`, `xo_siege`, each with its own ArmorID (own paint, slice 5 amendment 18).
- **Mechs:** rank `xo_mech`, one GC actor on `vehicle.json` **without** `Crushing` and with the vault and climb flags; ST actors `xo_mech_spiritwolf`, `_timberwolf`, `_enforcer`; armour items `xo_spiritwolf`, `xo_timberwolf`, `xo_enforcer` with own ArmorIDs.
- **Plates (`xo_vehicle_plates`):** `xo_<hull>_composite`, a child of each hull's armour item without its own ArmorID (same paint, more armour), one engineering build per hull.
- **Targets** (the table agent sets the numbers with `xo_power.py`; MARS today: 100 HP, 80 TU, $250,000 [V]):
  | Hull | HP | TU | Job, as a result | Price at least |
  |---|---|---|---|---|
  | Hunter | 120 | 100 | reaches a flank in one turn and fires one rocket volley; dies to one Lance team | $200,000 |
  | Scimitar | 170 | 80 | pins one group per turn (LMG) and lays smoke; second slot holds smoke or rangefinder | $350,000 |
  | Siege | 280 | 65 | breaks a wall and a heavy behind it each turn; lasts 3 turns under a Cruiser crew's Lances | $700,000 |
  | Spiritwolf | 220 | 85 | goes where infantry goes (stairs, doors); 1.5 x a Heavy gunner's damage per turn | $450,000 |
  | Timberwolf | 320 | 85 | 1.8 x a Heavy gunner; lasts 2 turns under a Cruiser crew's Lances | $800,000 |
  | Enforcer | 480 | 80 | 2.2 x a Heavy gunner; duels a Goliath and wins in 3 turns | $1,500,000 |
  - X-Division's ratios are kept (mechs 400 / 550 / 900 = 1 : 1.4 : 2.2).
  - Monthly upkeep and repair time rise with the hull (vanilla 5,000 each [V slice plan]; where the number lives is scout 6).
  - Each machine is built by engineering (`GenerateAndRecruitActorEffect`, as `vehicle_mars`), with wreck projects as for the droid.
- **Why not only machines:** tanks cannot climb or enter most rooms; mechs can, but cannot crouch, be healed in the field, take skills, medals or mutations, and every Lance, Ion gun, Wave gun, Scuttler and EMP grenade is aimed at them. An all-machine drop stays legal.
- **Tank guns:** the vanilla `vehicle_*` ladders plus our shipped MAG and Pulse turrets and the slice 5 mounts (`xo_vehicle_cannon_rail`, `xo_vehicle_lmg_sonic`). New: nothing, except that every turret must accept rank `xo_tank` (scout 3) and keep `Hands` `MainHand` [V `modding-format.md`].
- **Mech guns:** hand weapons, not turrets (an Andron body holds a gun in two hands [V slice 5 amendment 19]): `xo_mech_gun_<branch>` and `xo_mech_cannon_<branch>` for `mag` (`xo_mech_guns_mag`), `gauss`, `rail` (`xo_mech_guns_rail`), `pulse`, `ion` (`xo_mech_guns_ion`). Parents are the hand minigun and cannon of the branch; `Integrated`, own large magazine `xo_mech_cell_<branch>` that carries the damage type (lesson 3); slot rule rank `xo_mech`.
  - Each step at most x1.25 over the one before, with one handling gain (magazine that lasts the 5 turns of the measure; fewer TU per burst).
  - Ion mech gun carries `EMPDamage`: the player's own anti-machine gun.
- **Field workshop:** real reward = a second, cheaper set of wreck-rebuild projects (half price, hides the old ones), plus faster repair if scout 6 finds the variable.

## E. Enemies (replace, never add)
| Enemy | Actor and body | Mechanic | Replaces |
|---|---|---|---|
| **Lance carrier** | vanilla warriors and elites, loadout `^xo_lance`; gun GC `alien_lance` (parent `alien_plasma_sniper`), ST `item/weapon/alien_lance_weapon` | data: one slow shot, high armour penetration and `ArmourDestruction`, `EMPDamage`; weak against a soldier in the open, so the infantry band holds | loadout only; one per crew from Destroyers, two from Cruisers |
| **Goliath** | `drone/default/gundrone_heavy` (rank free in the enum [V `ranks.json`]), armour `xo_goliath`, body of section C | data: 380 HP, heavy cannon that breaks cover; **slow turret**: turning costs it most of a turn, so a flanking Hunter or a soldier behind it is safe for one turn | one `drone.cyberdrone_heavy` or two Gundrones' worth of damage, one for one |
| **Walker** | `andron/default/<free rank>` (scout 2), armour `xo_walker`, body of section C | data: 300 HP, vaults and climbs, Mass cannon; cannot be pinned; dies to EMP like every Andron | one `andron.elite` or `andron.praetorian` |
- Corpses (tree tokens [V]): `corpse_xo_goliath`, `corpse_xo_walker`, each GC + ST; each also gives its vanilla wreck.
- **Gundrone trap:** actor, armour and default loadout ship together with the crew rows.
- **Where they stand** (never at a spawn type the file does not use; Battleships have no `General` [slice 5 amendment 11]): Lance: every crew file from Destroyers on. Goliath: Abductor, Cruiser, Harvester, Battleship, bases, terror 4-7. Walker: Cruiser, Harvester, Battleship, UOO bridge, endgame part 1.
- **Announced (rule 9):** the Lance has a visible aiming turn in its text and study; the Goliath's facing is its tell.

## F. Rules with code (each with a switch)
1. **`facing` (front, side, rear armour):** for every unit with `EMPVulnerable` on both sides, armour counts in full from the front arc, x0.75 from the side, x0.5 from the rear. One hook where the damage system reads armour (scout 5 names it). The hit text shows "SIDE" or "REAR". Switch off = vanilla. This is what makes a flanking Hunter and a Lance behind your Siege matter.
2. **Wrecks give cover:** only if a dead vehicle can leave a blocking prop by data (scout 7; `destroyed_mars_ares.prefab` exists [V]). No own code for it in this slice.
3. **Looks:** new entries only; the scale route if scout 1 says it needs a line.
- No new save data. Only the C# engineer edits `src/`, `modules.json`, `looks.json`.

## G. Seats, map room, launch screen (lesson 5)
- **Seats:** one machine = one seat [V]. Nothing changes in the transports.
- **Launch screen and armoury:** the droid already shows a machine in a human slot (slice 4, [GAME]). Each new hull needs its own portrait and paperdoll `<ArmorID>^default^armour.png` and wreck pictures, as listed for the droid.
- **Map room:** a full load of machines takes the tiles of a full load of soldiers. Scaled models overlap their neighbours in the dropship: the render of six Timberwolves side by side decides whether 1.3 stays.
- **Crushing:** a tank column leaving the dropship crushes what stands beside the ramp [GAME]; mechs do not crush.
- **Loadout:** each ST actor needs its `DefaultLoadoutProfile`, and CatchUp must add the profiles to a running campaign (slice 4 lesson).

## H. Firepower (lesson 1)
- **The measured squad contains machines.** New reference squads per phase in `xo_crews.py` `SQUADS` (today: seats, branches, MK only [V code]): from the Destroyer 2 Hunters in 20 seats; from the Abductor 2 Scimitars and 2 Spiritwolves in 20; from the Cruiser 2 Sieges and 2 Timberwolves in 24; endgame 2 Enforcers and 2 Sieges in 24. The tool needs hulls in a squad row: a small addition, and the slice is blocked without it.
- **Gate, unchanged:** median crew rise >= squad rise minus 10 points, never above the squad's rise, reached with Lances, Goliaths and Walkers, never with heads.
- **Second table, new: the duel.** Turns a crew's anti-armour guns need to kill each hull (targets in D), and turns each hull needs to kill a Goliath and a Walker. Both sides are measured against armour with facing off (front).
- **Price rule:** a hull's damage per turn per dollar stays below a soldier's with the phase's best gun, by at least x3. The price is what limits an armada, never a cap.
- Because machines enter from day 73, the crews of slices 2-5 are measured again against the new squads; number changes only, in `_xo_next`, listed one by one on the board.

## J. Work packages
**Hand-off board first:** `docs/design/slice-6-handoff/` with `README.md` and one file per owner (`scouts.md`, `tables.md`, `tree.md`, `machines.md`, `weapons.md`, `enemies.md`, `code.md`, `art-units.md`, `art-icons.md`).

**Scout questions (10)**
1. Does `scale` in `looks.json` work for a texture-only look (no mesh swap), and do collider, hit box, selection ring and held gun follow it correctly?
2. Is any behaviour tied to the ranks `gundrone_heavy`, `warriorelite`, `sniper` (AI, loot, UI)? Which is safe for the Walker?
3. Which slot rules do the vanilla `vehicle_*` turrets and MARS plates carry (rank `mars` / `ares` only?), and what is the smallest patch that lets rank `xo_tank` use them?
4. What does `vehicle.json` expect of a body that is not a MARS: turret bone, death effect, wreck, falling; does our IK repair for `large_powerarmor_helmet` run when the prefab is reached through a `mechanical` key?
5. Where does the damage system read armour, and are attacker position and target facing known there (for `facing`)?
6. Where do vehicle upkeep (5,000) and repair speed live; can they differ per hull by data?
7. What does a destroyed vehicle leave on its tile today (prop, corpse item, nothing), and can a blocking wreck be spawned by data (`EnvironmentEffect` on death)?
8. Can a `mechanical` actor carry the vault and climb flags and use doors, stairs and the Abductor's teleporters?
9. Does `xo_power.py` handle turret guns and `Integrated` magazines as it handles hand guns, and what must `SQUADS` take to hold hulls?
10. Cash: what does a campaign earn by days 90, 150, 240 and 300 on Normal [V funding data], so that the prices in D allow about 2, 4, 8 and 12 hulls?

**May start before slice 5 is frozen** (nothing written into `mods/_xo_next/`, `balance/` or `tools/`)
| WP | Agent | Owns until the freeze |
|---|---|---|
| P1 Scouts 1-10 | scout swarm; C# engineer for 1, 4, 5 | `slice-6-handoff/scouts.md` |
| P2 Body renders | art-builder (unit artist) | `art/xo_slice6_units/`: the proofs of section C, then paint for 6 hulls, Goliath, Walker |
| P3 Table drafts | mod-builder | `slice-6-handoff/tables/*.csv`: hulls, mech guns, Lance, enemy rows, tree changes of B |
| P4 Icons | art-builder (icon artist) | `art/xo_slice6_icons/`: hull portraits, paperdolls, wrecks, 10 mech guns, Lance, corpses |

**After the freeze**
| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 1 Tool and tables | mod-engineer | hulls in `SQUADS`, duel table (`tools/xo_crews.py`, `xo_power.py`); `balance/*.csv` | P3, scout 9 | — |
| 2 Machines | mod-builder | 6 hulls: actors, armour, plates, engineering, wrecks, loadout profiles | 1, scouts 3, 4, 6, 8 | yes |
| 3 Weapons | mod-builder | mech guns and cells, Lance, turret slot patches | 1, scout 3 | yes |
| 4 Enemies | mod-builder | Goliath, Walker, Lance loadouts; crew rows through `xo_crews.py` | 1, scout 2 | yes |
| 5 Code | mod-engineer | `facing`, looks entries, rank enums, CatchUp additions, `NOTES.md` | 2-4 ids on the board, scouts 1, 5 | — |
| 6 Art install | art-builder | `texture/**` | P2, P4, 2-4 | yes |
| 7 Research | mod-builder | changes of B, `xo_tree.py gen --slice 6`, Xenopedia | 2-4 | — |
| 8 Ladder re-run | mod-engineer | crews of slices 2-5 against the new squads | 1-4 | — |
| 9 Review, freeze | mod-reviewer, main | findings; README, catalog, test list lines, `mods/_xo_slice6` | all | — |

## K. Risks and cut order
- **Bodies.** Three player mechs and the Walker rest on scaled vanilla bodies under a `mechanical` key. The droid proved the key swap on paper, not in game. If scout 1 or 4 fails, mechs keep vanilla size and differ by paint only.
- **Balance of a free armada with no play test.** Prices come from a cash estimate (scout 10); the duel table and the x3 price rule are the only guards.
- **`facing` touches the central damage path.** A switch, both sides, machines only; first on the cut list if the hook is not clean.
- Re-measuring slices 2-5 changes shipped numbers in `_xo_next`; the frozen copies stay.
- **Cut first:** (1) wreck cover, (2) `facing`, (3) Enforcer on the Brute body (falls back to the large Andron), (4) Pulse and Ion mech guns, (5) the Walker (Goliath alone answers), (6) Scimitar. **Never cut:** Hunter, Siege, Spiritwolf, Timberwolf, MAG and Rail mech guns, Lance carriers, Goliath, machines in the measured squad, the research changes.

## In-game check (lines for `docs/final-test-list.md`)
1. Hunter, Scimitar, Siege: built, seated, right hull and paint, turret fires, walls crushed, wreck and picture after death.
2. Mechs: walk, climb stairs, hold the gun in both hands, feet on the floor; six side by side do not hide each other.
3. A full drop of machines launches and deploys.
4. Lance carriers hurt a tank and barely a soldier; a Goliath turns slowly; a Walker follows upstairs.
5. With `facing`: a shot in the rear shows "REAR" and does clearly more.
6. Research list stays near 15 entries around days 240-300.

## Decisions I made for you
1. Machines arrive during the campaign (Hunter after the first Destroyer, Enforcer after the Harvester), not after the ending.
2. Three tanks and three mechs; vanilla's MARS and Ares stay, so there are eight hulls.
3. Tanks ride the MARS hull in three sizes and paints; mechs are Andron bodies and one Brute power armour, scaled up and painted. No new models.
4. A mech is one tile in the rules and at most 1.3 times normal size.
5. Mechs carry big hand guns; tanks keep turrets.
6. Mechs go where infantry goes but cannot crouch, be healed or learn skills; tanks crush walls but stay outside.
7. No cap on machines; price, upkeep and repair time are the limit.
8. The aliens answer with an anti-armour Lance in every crew, the Goliath and a Walker, never with more heads.
9. Front, side and rear armour applies to machines of both sides and can be switched off.
10. Five research rows get later gates or cost no lab time.
11. All crews from slice 2 on are measured again, with machines in your squad.

## Questions only you can answer
None.
