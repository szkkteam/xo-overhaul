# Tech tree — design (2026-12-21)

User ask: "dont forget to bring over the tech tree, give more depth to the game". Pillar P1, and it ties P6–P10 together. Table: `balance/tech_tree.csv` (one row per project). Order of work: `docs/slice-plan.md`.

## What makes X-Division deep [measured from its data]
| | Vanilla X2 | X-Division 0.99 |
|---|---|---|
| Research projects | 95, many complete instantly | 1,000 (393 are roots opened by a captured item) |
| Longest project-to-project chain | 5 | 9 |
| Projects with alternative routes | few | 229 |

Its depth is not the count. **Every real technology needs three kinds of proof at once:**
1. **Evidence** — the thing itself: a captured weapon, reactor, wreck or corpse.
2. **Expert** — a living prisoner who understands it, by role (technician → engineer → chief engineer; weapon sergeant → officer → commander).
3. **Science** — progress on a shared spine: Alloys → Fabrication → Hardening, and Electronics → Reactor → Fusion Reactor → Singularity Core.

Example: Buzzard armour = Wolf armour **and** (a Harridan autopsy **or** a drone wreck). So how you fight decides what you can build: stun an officer instead of shooting him, take a UFO intact instead of bombing it.

## Our tree
**Rules**
- **Three proofs per tier step.** MK1: evidence + science. MK2: also a captured **officer**. MK3: also a captured **leader**. X2 already has captured soldier, officer and leader items for psyon, sebillian and wraith, and an officer for mantid.
- **Always two routes.** Every expert or evidence gate accepts at least two sources (a psyon *or* a sebillian officer), because the campaign decides at random which species you meet. A checker enforces it.
- **No empty projects.** Each one gives something you can use, or opens at least two others. X-Division's hundreds of filler interrogations become one per species and rank.
- **The story is never locked.** No vanilla plot, phase or endgame project may depend on one of ours. Vanilla projects keep their own gates; ours sit between and after them.
- **Real choices, not a queue.** At any time in the campaign about 4–7 projects should be open and lab time should cover about two thirds of the tree by the end, so two campaigns look different.
- Target: **about 130 new projects** on top of vanilla's 95, longest chain 9–10.

**Trunks**
| Trunk | Spine (vanilla project names in code) | Feeds |
|---|---|---|
| Materials | `resource_alien_alloys` → `abstract_ufo_hull_plating` → Alloy Fabrication (new) → `abstract_advanced_alloys` + Alloy Hardening (new) → `abstract_alloys_ultradense` | armour, hulls, kinetic weapons |
| Energy | `resource_alenium` → `building_alenium_generator` → Alien Reactor (new) → Fusion Reactor (new) → `abstract_singularity_core` | energy weapons, mechs, aircraft, explosives |
| Machines | `abstract_alien_electronics` → Andron disassembly by rank (new) → control hub (new) | droids, mechs, vehicle guns, EMP |
| Biology | `abstract_xenobiology` → autopsies → **genomes** (new) → gene therapy | mutations, medicine, gas and acid |
| Intelligence | interrogations by species and rank → **data hacks** (new) | MK2/MK3 gates, enemy air movements, fire support |
| Warfare | after-action studies (new) opened by battlefield evidence | squad gear, artillery, airstrikes, allies |

**What each slice adds**
| Slice | New projects (about) | Examples |
|---|---|---|
| 1 | 6 | Division Weaponry; Secton Warden autopsy; first officer interrogation (Field Webbing moved to slice 2) |
| 2 | 20 | Division MK2–3, laser MK3, Andron disassembly, Jackal and Fox, Cleaner black-market gear, 4-hardpoint airframes |
| 3 | 30 | MAG, Pulse, Alien Reactor, stun and flame ladders, first genomes, droid control, Buzzard and Direwolf |
| 4 | 25 | Rail, Sonic, Fusion Reactor, data hacks, elite interrogations, Alphawolf, Ripper |
| 5 | 20 | AntiMatter, Singularity work, Eternal genome, Devastator and Sentinel lines |
| 6 | 12 | tank and mech hulls: electronics + reactor + the matching Andron rank (X-Division's own gate) |
| 7 | 10 | fighter lines, AWACS, captured fighter prototypes |
| 8 | 8 | artillery, airstrikes, clouds, liaison with local forces |
| 9 | 5 | Praetor and Andronx command, last weapons |

## Technical facts
- [V code] **Projects are created only when a campaign starts** (`NewGameParameters.projects = PROJECT_TEMPLATES`); so are Xenopedia entries. A save from slice 1 would never see slice 2's projects. Fix: a **CatchUp** module in `XoOverhaul.dll` creates the missing project and Xenopedia entities when a strategy save is loaded, and never touches existing ones. Ships in slice 1.
- [V] Gates in data: `ProjectPq` (project done), `AggregateItemsPq` (own the item), combined with `LogicPq` / `ADelegatePq` (`Operator`), so "A and (B or C)" is data.
- [V] Duration = master `research_duration0–8` (`ProgressPoints`). The number in the name is not a clean scale, read the value.
- Checker (part of the generator): no cycles, no unreachable or dead projects, two routes per gate, evidence obtainable by the slice's phase, vanilla plot untouched, plus a report of longest chain and total lab time.

## Results (`balance/tech_tree.csv`, checked by `python tools/xo_tree.py check`)
| Slice | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | all |
|---|---|---|---|---|---|---|---|---|---|---|
| New projects | 7 | 16 | 26 | 31 | 19 | 15 | 7 | 8 | 4 | 133 |
| of them with a real id as reward | 7 | 16 | 26 | 31 | 19 | 15 | 7 | 8 | 4 | 133 |
| Lab points (thousands), rules of slice 4 on | 71 | 90 | 185.5 | 99 | 63 | 30 | 21 | 12 | 12 | 583.5 |

- **Missed captures:** `check` works out the last day on which a project can still be opened by somebody who holds none of its proofs. Captives, one-off mission loot and things of fewer than 4 waves can be missed; bodies, weapons and datacores of 4 or more waves count as safe. A project that closes for good is an error, unless it is a `source` study or listed in `MAY_CLOSE` (empty today). Broken fixtures for all rules: `python tools/xo_tree_test.py`.
- Reward `opens:a+b`: the project gives nothing itself, its page says "Groundwork for: ...". `check` wants at least two projects that it really opens (Escort Doctrine, since the Fuel Pod is no longer sold).
- `verify` of a frozen mod accepts a changed name or text ("only its text"), never a changed gate, price or reward.
- `BUILD_SLICE` in `xo_tree.py` is the slice being built. Up to it, a project without a real reward, or with a `planned:` one, is an error, and so is a mean number of open projects above the limit of that slice (`OPEN_RULES`).
- Longest chain that no route avoids: 10 projects with lab time (instant ones are no step for the player), vanilla ones included (vanilla alone: 5). The target was 9-10; the slice 2 gates (webbing, supply lines, signal, alenium) add two steps to the Energy trunk. `check` warns.
- **Slice 1:** Cleaner Arsenal, ATLAS Perimeter and Cleaner Command Interrogation open from Cleaner evidence in the first days; Salvage Protocol, Division Weaponry (day 7), Flight Computers (day 11) and the Warden examination (after `autopsy_secton`) follow. None needs a landed Scout.
- **Open projects, whole tree:** `check` allows a mean of 7 up to day 60, 10 up to day 150 and 15 after that, and all three hold (see Slice 4).

## Lab time
- [V code] Points per hour = 100 + 5 x research points, at most 600, times the global multiplier; one project at a time. A scientist gives 1.0, in the Quantum Laboratory 1.5. Five scientists at the start; each Scientist supporter adds 5%.
- [V] Vanilla total 1,816,000 points; 1,741,500 can really be reached.
- [?] Capacity to day 360: about 2.16 million points, 72% of vanilla + ours (2.99 million). It assumes 5 / 10 / 15 / 20 / 20 / 25 scientists from days 0 / 30 / 60 / 120 / 180 / 260, Quantum Laboratory from day 180, five supporters by day 260, and a lab that never idles. By day 300 it is 53%, by day 420 84%. The staffing and the end day are guesses; change `LAB_MODEL` and `END_DAY` once a real campaign gives numbers.

## Corrections and refinements
- [V] `abstract_alien_alloy_fabrication` and `alien_weapon_psi_amp` carry a `BlockPq` and never open. Nothing may hang on them; our Alloy Fabrication replaces the first.
- [V] The Reaper Alpha drops the plain Reaper corpse, and no crew file has a Biter, so `autopsy_reaper_alpha`, `interrogation_reaper_alpha` and `autopsy_biter` never open. The Brute corpse has no source until slice 2 adds a Brute.
- [V] A captured Psyon Leader gives the plain Psyon captive; only the Archon gives `captured_psyon_leader`. A small `RecoveredBody` patch on the leader would fix it.
- [V] First days: alien officers 130 (Psyon), 145 (Sebillian, Wraith); leaders 215 (Sebillian), 257 (Wraith). So **MK3 asks for a leader from slice 4 on; in slices 2-3 it asks for an alien officer.** Division MK2 also accepts Cleaner command.
- [V] UFO order: Scout 45, Destroyer 73, Observer 145, Abductor 194, Cruiser 241, Harvester 274, Battleship after phase 5. `slice-plan.md` has the Harvester too early.
- All days are the earliest possible: the timeline draws species at random.
- [V code] `Quantity: 0` in `AggregateItemsPq` means "owned at least once" (used-up stacks stay at 0). Vanilla uses it 71 times in unlock gates. With 1, selling the item would lock the project again.

## Prerequisite JSON (vanilla examples)
- All needed: the entries of the top-level `Prerequisites` list.
- A and (B or C), items: `ADelegatePq` `Any` over `AggregateItemsPq` next to a `ProjectPq` (`interrogation_psyon`, `abstract_xenobiology`).
- Any of several projects: `LogicPq` `Any` with `Children` (`engineering/medikit_advanced`). Items or projects: `LogicPq` `Any` holding both kinds (`abstract_tissue_regeneration`).
- Alternative whole gates (`alt_routes`): `LogicPq` `Any` over `LogicPq` `All`. The code supports it, no vanilla project does it, and no row uses it yet [?].

## Building it
1. `python tools/xo_gen.py weapons ...` first (it leaves the projects listed in `tech_tree.csv` alone), then `python tools/xo_tree.py gen <mod> --slice N`. Without the second step the Division weapons have no research project.
2. `python tools/xo_tree.py needs <mod> --slice N` lists the items and engineering projects the research relies on. `gen` writes nothing while one is missing, except in scratch mods (`_gen*`). `gen --partial` leaves out the projects whose reward is not built yet, and everything that cannot do without them, and names them. Rows whose notes start with `HOLD` are never generated. `verify <mod> --slice N` compares the written files with the table.
3. Tokens like `~item/...@4` name items a later slice must create under exactly that name. Scratch mods leave the route out until the item exists.

## Decision: how many projects are open at once (2026-12-21)
The simulation gives 4–6 open projects in slice 1, 11 on day 90 and 28 on day 300. The wide late tree is a choice of where to specialise, but 28 loose entries is a cluttered list. Target: 4–7 until day 60, at most 10 until day 150, at most 15 later. Each slice meets it by gating its later tiers behind its own earlier ones when it is built, not by cutting content. `xo_tree.py check` keeps warning until then.

## Slice 2 (spec: `slice-2-spec.md`, amendments and section F)
- Open projects with slices 1-2, 60 simulated runs, mean / worst [?]: day 60 6.0 / 10, day 90 6.3 / 11, day 120 8.2 / 13, day 150 7.5 / 10. Instant projects are not counted.
- Moved out because nobody builds the reward yet: Trauma Kit, Toxin Samples, Alenium Charges and Four-Hardpoint Airframes to slice 3, Escort Doctrine to slice 4. Airframes go back to slice 2, with a `build:` grant, if the interceptors do get built there.
- Gates that ran through them: the Chieftain study now asks for the Warden examination, the Fox for Alenium Handling.
- Signal Intercept opens from Supply Lines **or any alien officer**. With Supply Lines alone, a campaign that never takes a Cleaner officer alive would lose Alenium Handling, laser MK3 and everything built on them; now it waits until day 130.
- Instant projects have 0 points and an `*_autocomplete` master (`Automatic` in vanilla) and still give their reward.

## Slice 3 (spec: `slice-3-spec.md`, section H and scout results)
Mean open projects, 60 simulated runs, instant ones not counted [?]:

| Day | 60 | 90 | 120 | 150 | 180 | 210 | 240 | 270 | 300 | 330 |
|---|---|---|---|---|---|---|---|---|---|---|
| Slices 1-3 before | 6.0 | 7.1 | 10.0 | 12.3 | 15.4 | 13.4 | 12.9 | 12.3 | 10.4 | 7.8 |
| Slices 1-3 now | 5.8 | 6.2 | 8.6 | 8.4 | 10.2 | 8.4 | 9.9 | - | - | - |
| Slices 1-9 before | 6.0 | 7.8 | 12.8 | 15.1 | 19.7 | 19.4 | 22.1 | 24.3 | 25.3 | 24.9 |
| Slices 1-9 now | 5.8 | 6.7 | 8.8 | 8.9 | 10.8 | 9.7 | 13.7 | 15.3 | 17.3 | 18.6 |

- Moved to slice 4 with their rewards: flame, alenium rockets, advanced stun gas, control hub, droid control, droid MK1-2, four-hardpoint airframes.
- Section H changed in one place: the Buzzard asks for the Shield-bearer **or** the Andron warrior study. The Shield-bearer is a Sebillian now, and species are drawn at random.
- Studies of enemies and prisoners are instant in all slices. Gene therapy pays funding; the serums are the rewards of the genome projects.
- Slices 4-9 got gates in the same shape. The first tank and mech hulls stay easy to reach on purpose (the Armada rule); gating them too saved only one open project.
- **Left for slices 4-9:** the lab can finish about 72% of the tree by day 360 [?], so late projects pile up whatever the gates say, and more gates mostly hide content. Each slice should merge ladder steps or lower points when it is built. In random play the last aircraft, the late mech guns and the late AntiMatter weapons are finished in fewer than one campaign in ten.
- `xo_alenium_charges` relies on the mine module (`src/Mines`); without it the vanilla mine goes off on landing.
- **Studies wait for their enemy.** `check` compares the first day of every study with the first mission that uses one of the crew files of `enemies.csv` (enemies not written yet: the entry day of their slice). First days: Stalker, Shield-bearer, Caller and Andron gunner 130 (first terror missions), Chieftain 92, Swarm Drone and Brute 73. Second routes are alien officers or the datacore of a UFO of that phase.
- `xo_chieftain_study` and `xo_dis_andron_frame` opened too early in the frozen slice 2 and are fixed since; `verify _xo_slice2` lists them as intended differences.
- **`hide_when`** (`;` = all, `|` = any, engineering ids): the project hides once its guns are superseded. [V code] `ProjectSystem.UnlockProjects` locks any unfinished project again, research too; no vanilla research does it, so it is unseen in game [?]. Nothing may need a project that can hide: droid control and the mech guns now ask for MAG or Pulse MK2.

## Slice 4 rules (spec: `slice-4-spec.md` section B), generated in `_xo_next`
- **`later` column:** `4: points=0 && grants+=research:0.05` changes a shipped row from slice 4 on. `gen --slice 3` does not see it; `gen --slice 4` does. Used by the four shipped MK2 rows (no lab time), Alloy Fabrication and Alien Reactor (+5% research each).
- **Lab points from slice 4 on:** MK2, enemy studies and genomes 0. The spec allows 9,000 for MK1/MK3 and 6,000 for support; the table uses 6,000 for both and 3,000 for small support projects, because 15 open projects did not hold otherwise.
- **`research:` grant:** `xo_flight_computers` has shipped one since slice 1. [V code] It is the effect of the vanilla Scientist supporters on the same variable; it survives a save (code trace, `slice-4-spec.md`, point 4). A second finish would add it twice, so `check` refuses it on repeatable projects.
- **Merged:** `xo_antimatter_containment` into `xo_antimatter_tech`; `xo_droid_control` into `xo_droid_mk1`, because the droid is a vehicle and needs no controller item. AntiMatter asks for Rail **or** Sonic.
- **Escort Doctrine** gives the vanilla Fuel Pod (+20% range, unlocked by nothing, slot type Equipment).
- **Reach by day 360**, 100 random campaigns [?], errors below 90% for the first six:

| | Droid MK1 | First mech | Mech guns | Corsair | Artillery | AntiMatter MK1 | URSA (then Enforcer) | Siege tank | Contrail | AntiMatter MK3 | Airstrike |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Before | 30% | 92% | 57% | 66% | 54% | 9% | 18% | 36% | 19% | 0% | 15% |
| After | 100% | 100% | 100% | 99% | 100% | 100% | 98% | 99% | 98% | 100% | 99% |

- Open projects, whole tree, highest mean after day 150: 14.8 on day 310 (19.6 before). The worst single campaign still has 24-26.
- **The price:** the lab now finishes 98-100% of the tree, so it no longer forces a choice. Evidence, officers and money do. If that feels too generous in play, raise the points of slices 5-9 first.
- Slice 4 enemies count from day 241 (first Cruiser), Andron Elites from day 257. **The Gundrone rank is already in `crew_terror^tier_1^mantid`, so Gundrones can appear from day 145 as soon as their actor exists.**
- All slice 4 rows have a real reward, except the Harridan (on HOLD). Aircraft plasma weapons moved to slice 5: nobody builds them, and vanilla has unused Fusion missiles, torpedoes and cannons for them.
- **`code:<module>` grant:** the reward is code that asks whether the project is finished (`xo_surgery_suite`, module Mutations). `check` warns until a file in `src/` names the project.
- Aircraft rewards are `build:aircraft/profiles/...`; the engineering project names the aircraft by its type ("Angel H4"), not by path.

## Slice 5 rules (spec: `slice-5-spec.md` section B; slice 6 and 7-9 from `slice-6-spec.md` section B)
- **Closed days** (`CLOSED_DAYS` in `xo_tree.py`): the list of open projects is full around day 250. No slice 5 project opens before day 274, not even an instant one; no slice 7-9 project with lab time opens on days 215-273 (`xo_air_contrail` and `xo_air_prototype_ii` got a Harvester loot gate). `check` reports each break.
- **Dark guns and Scuttlers already stand in the UOO data raid** (about day 262), so `xo_antimatter_tech` and `xo_dis_scuttler` also ask for Harvester loot. Days of plot, Battleship and endgame crews: `MANUAL_CREWS` [?].
- **Studies need the body:** `xo_dis_andronx`, `xo_dis_scuttler` and `xo_brood_study` no longer accept a datacore instead; they could have opened before the first meeting.
- **Loot gates** (`LOOT_GATES`): Harvester datacore, ultradense alloys, Dark gun and Goliath wreck may be the only evidence of a gate, because the phase gives them to everybody. All other gates still need two routes.
- **Chain:** `xo_antimatter_tech_ancient` may have 11 timed projects (`CHAIN_MORE`), because the spec puts MK4 behind MK3. All others keep the limit of 10.
- **Open projects** with slices 1-5, 400 runs [?], mean: day 250 11.9, day 270 9.5, day 290 8.7, day 300 8.3, day 320 7.7. `check` compares 60 runs with the spec's table and allows 1.0 for chance.
- **Suits** open in order, median day of 100 runs [?]: Sentinel 288, Devastator 309, Warder 311, Paragon 323.
- `xo_vehicle_gun_mag` (slice 3) hides behind the new Rail Cannon too, from slice 5 on (`later` column).
- `xo_augments` is cut and parked in `docs/backlog.md`.
- Rewards and owners: `slice-5-handoff/tree.md`.

## Slice 6 (spec: `slice-6-spec.md` section B, amendments 10 and 13)
- Budget with slices 1-6, Mastiff included, 300 runs [?]: day 250 mean 12.3, worst 20 (limits 13 and 20). `xo_vehicle_plates` became an instant project for that.
- New rows: `xo_lance_study` (opens the plates) and `xo_dis_walker`; `xo_dis_goliath` needs the Goliath itself.
- `xo_mech_ursa` (was `xo_mech_enforcer`; same price, gate and day 274) and `xo_apc_mastiff` (new, 3,000 points, needs the Hunter and `xo_alloy_fabrication`, day 130) are the 3x3 machines. `xo_mech_enforcer_full` is now `xo_mech_ursa_full`.
- `gen --partial` also holds back projects with only `planned:` rewards. `--early REGEX` writes a project although one it needs is held back, without that condition; only for the time of building.
- Rewards and open items: `slice-6-handoff/tree.md`.

## Slice 7 (spec: `slice-7-spec.md` section F)
- Marauder, Cyclone and Z-5 are dropped; the AWACS is instant; point defence stands behind the Lancer (chain of 11, `CHAIN_MORE`). `xo_laser_tech_ultimate` gains the Advanced Laser Lance through its `later` column.
- Rewards, gates and the table of open projects: `slice-7-handoff/tree.md`.
- `python tools/xo_tree.py open --slice N --runs R` prints open projects per day. The runs are spread over the processor cores and give the same numbers as one after the other.

## Slice 8 (spec: `slice-8-spec.md` section G, amendments 2, 8, 30, 33)
- Smoke, chemical weapons, EMP rounds and the rally drill are instant; artillery costs 3,000 points. Artillery and heavy battery both accept the recovered `alien_beacon` as evidence.
- Open projects with slices 1-8, 400 runs [?], mean / worst: day 230 12.2 / 21, day 250 12.9 / 22, day 270 11.0 / 18, day 300 11.2 / 19.

## Slice 9 (spec: `slice-9-spec.md` sections D and G, amendment 10)
- `python tools/xo_tree.py apply <changes.csv> --step N [--write]` puts prepared changes into the table; `check` and `pages` take `--with <changes.csv>::N` to try them first. The file for slices 8 and 9: `slice-9-handoff/tree_changes.csv`, all steps applied (2026-12-23). The Queen and the Harridan have no row any more; the Harridan's old row is kept in that file.
- From slice 9 on `gen` marks the way to the six headline techs ("Leads to: ...", top of the research list). `gen --pages` also writes the Xenopedia pages (`tools/xo_pages.py`).
- In the simulation every item now has its own dice, and `check` uses 200 runs: before, one new item re-rolled all others and could turn the check red by chance.
- Open projects with slices 1-9, 1,000 runs [?], mean / worst: day 230 12.1 / 22, day 250 12.9 / 22, day 270 11.0 / 19, day 300 11.3 / 22. The four rows of slice 9 all have a real reward; no `planned:` is left in the table.
