# Slice plan — the overhaul, cut vertically

> **Names in this file:** `_xo_slice<n>` are frozen test copies of `mods/_xo_next`; `xo_bigtest`, `xo_airtest`, `xo_striketest`, `xo_inventory` and `xo_probe` were test mods whose parts now live in `mods/_xo_next/src`. All of them, and the test pictures and logs (`xo_live/`, `keep/`), left the repository with the clean-up of 2026-12-31; the commit before it (`a51a79f`) still has the test mods and pictures.

Written 2026-12-21 at the user's request ("create a plan for the whole mod, vertically slicing"; then "review the plan and start implementing the final version of the mod e2e fully"). This file decides the **order of work**. `master-plan.md` keeps the balance framework (§3), the overlap decisions (§2) and the risk list; its phase order (§4) is replaced by the slices here.

## Rules

1. **One mod from day one: `mods/xo_overhaul`.** Every slice extends the same folder: one manifest, one DLL (`XoOverhaul.dll`), one enable tick. There is no later merge step. The `xo_*` names in the master plan survive only as the `owner` column in `balance/` and as source folders of the DLL. `xo_devtools` stays a separate tool mod.
2. **A slice is a stretch of campaign, not a system.** It ships everything that stretch needs: squad, firefight, weapons, armour, enemies, soldier progression, art, text. When a slice is deployed, a campaign played up to its end point is the finished game.
3. **Save-structural changes go into slice 1** (dropship seats, inventory boards, soldier baselines, how per-soldier data is stored). Later slices only add content, so a campaign started on slice 1 can be carried forward. The game creates research, engineering and Xenopedia entries only at campaign start, so the DLL's **CatchUp** module adds missing ones on load (slice 1).
4. **Rules cover all of vanilla at once.** Firefight and crew scaling are formulas run by the generator over every vanilla file, so late-game vanilla content never plays by the old rules.
5. **Numbers come from `balance/*.csv`** through `tools/xo_gen.py`. Nothing generated is edited by hand. One writer per field.
6. **Cut line.** Each slice lists what may slip to the next one without breaking it.
7. **Gate per slice:** `x2.py validate` with 0 errors, `mod-reviewer` pass, deployed, README with a short in-game check. The user plays when they want to; building the next slice does not wait for it, but in-game findings on an earlier slice are fixed first.

8. **Firepower parity** (user, 2026-12-21: "make it feel like a tactical game, where hell could be let loose and we can bring firepower but they can also bring it"). Every slice that gives the player a new kind of firepower gives the aliens an answer of the same weight in the same slice.
9. **Heavy fire is announced, never random.** Artillery, airstrikes and bombardment show their target area and land a turn later, for both sides. You can move, smoke up, or kill the spotter. That keeps chaos tactical.
10. **Armada rule** (user, 2026-12-21: "tanks also could help us, I want it freely like I could bring an armada"). A vehicle takes one seat, like a soldier, and there is **no vehicle cap**: any mix of soldiers, tanks and mechs up to the seat count, all tanks if you like. Limits come from money, repair time and what the aliens bring, never from a menu.
11. **The tech tree grows in every slice** (user, 2026-12-21: "dont forget to bring over the tech tree, give more depth to the game"). Nothing new is simply handed out: each item hangs on X-Division's three proofs (evidence, expert, science). Design and project counts per slice: `design/tech-tree.md`; table: `balance/tech_tree.csv`.
12. **Never rename or delete a shipped template.** Saves refer to templates by path, and a save whose template is missing may never finish loading [V code]. Retire content by hiding it (`BlockPq`) and leave the file. `x2.py deploy` refuses to remove templates of an enabled mod. For the same reason the mod must stay enabled for the whole campaign.

## Campaign spine (vanilla data [V])

| Campaign stretch | UFOs / missions | Species | Vanilla tech reached |
|---|---|---|---|
| Phase 1 (Jan–Feb) | ATLAS base reclaim (first mission), Secton abduction, soldier rescue, Cleaner raids, second abduction, then the first Scout in mid-February | cleaner, secton, mantid | accelerated ballistic (`alien_weapons_magnetic`), warden (both only need alloys) |
| Phase 1–2 | Destroyer (`_phase1`), cleaner raids month 1–3, abduction tier 2 | + psyon, sebillian, mentarch | laser, guardian, dropship tier 2, MARS (from the ATLAS base token) |
| Phase 3 | Observer, Abductor, terror tier 0–3 | + wraith, andron, reaper, drone, servitor | advanced alloys → gauss, colossus, stealthsuit |
| Phase 4 | Cruiser, Harvester, alien bases, terror tier 4–5 | all | dropship tier 3, Ares, fusion analysis |
| Phase 5–6 | Battleship, UOO bridge, endgame, terror tier 6–7 | + eternal | ultradense alloys → plasma, exosuit |

Which tier appears on which day is not in the crew files; the mapping of UFO type to phase is inferred from file names and research gates [?].

## The slices

### Slice 1 — First Contact (day 1 → first Scouts cleared, about seven weeks)
Build spec, reviewed: `design/slice-1-spec.md`.

*You play:* 16 soldiers from the start, a kitted vest/pouches/backpack each, loud automatic firefights against a crew that matches your numbers, first promotions, first new weapons and the first new enemy.

| Layer | Content |
|---|---|
| Shell | `xo_overhaul` with one DLL; the inventory moved in |
| Squad | seats 16 / 20 / 24; starting roster and quarters that make 16 usable on day 1; recruit cost 10k |
| Vehicles | cap lifted: 1 / 2 / 3 → the full seat count (16 / 20 / 24), also on the UOO teleporter teams. MARS can be brought in numbers as soon as it is built |
| Enemies (numbers) | fighting crew members ×1.75 per mission and difficulty, never commanders, VIPs or civilians; reinforcements ×1.5 |
| Firefight | flat TU, auto modes, magazines ×1.5, suppression per gun and turn about as in vanilla (the pressure comes from twice as many guns; one factor in `xo_gen.py`): **all** vanilla human, alien and vehicle weapons |
| Soldiers | profile `xo` (TU +10, Strength +5, HP +5, `plus5stats` a real +5); medals keep vanilla values for now |
| Progression | per-soldier store; a track assigned by stats at Corporal; stat skills applied automatically at each promotion (no choice screen yet) |
| Weapons | Division MK1, 8 classes + clips, researched from alien magnetic weapons; replaces the Accelerated line; new icons; rifle uses our own 3D model |
| Tech tree | first ~6 projects, the tree table and its checker, CatchUp module for running campaigns |
| New enemy | **Secton Warden** (regenerates) from the first Secton abduction on, and in phase-1 Scouts |

*Done when:* validate is clean, and a new campaign reaches the first Scout with all of the above present. *May slip:* the 3D rifle model, icons beyond the rifle.

### Slice 2 — Arms Race (Destroyers, Cleaner war)
Division MK2–3, laser MK3 · **position-based TU costs** (backlog #1) and TU skills (Belt-Fed, Quick Pin, Pack Mule, Quickdraw) · promotion **choice screen** · armour: Jackal and Fox (light pair) · enemies: regenerating **Sebillian Brute**, **exploding swarm drone**, Sebillian Chieftain · themed medals · interceptors with 4 hardpoints.
*Spikes for later slices:* (a) shipping route for new enemy bodies (backlog #5); (b) spread / stray-bullet code. *May slip:* medals, hardpoints.

### Slice 3 — Escalation (Observers, Abductors, first terror)
MAG and Pulse branches MK1–3 with models for the rifles · rocket ladder, stun-gas grenades, flamers · armour: Buzzard (scout), Direwolf · enemies: **cloaked Wraith Stalker**, **Andron Shield-bearer** (cannot be suppressed), **Psyon Caller** (teleports reinforcements) · mutations v1 (stat and resistance traits, genome research) · Droids Mk1–2 · MARS weapon ladder · real ballistics if the spike succeeded. *May slip:* droids, vehicle weapons.

### Slice 4 — Invasion (Cruisers, Harvesters, alien bases)
Gauss MK3, Rail and Sonic branches · armour: Alphawolf, Ripper · enemies: **Harridan flier** and **Praetor heavy** (new bodies, by the route proven in slice 2), Gundrone, elite ranks that gate MK3 tech · mutations v2 (granted alien abilities, surgery downtime) · active skills · aircraft weapon ladder. *May slip:* Praetor body.

### Slice 5 — Last Stand (Battleships, UOO, endgame)
Plasma MK3, AntiMatter MK1–4 · armour: Devastator, Sentinel line · enemies: Psion Master, Scuttler, Andronx controller hub, brood family · Droids Mk3–4, Ares weapons · Eternal genome, Andron augments · endgame crews rebuilt around the new roster · full-ladder balance pass over the whole campaign. *May slip:* augments, brood family.

### After slice 5: the X-Division war (user, 2026-12-21)
Slices 1–5 are a complete campaign. Slices 6–9 raise the scale of the whole war, so their content enters from phase 2 onwards, not after the ending. Source: `xdivision/summary.md` §3–4 and `xdivision/csv/` (vehicles, aircrafts, gas_gc, missiontypeprops_gc, moraleconfig_gc). Design and ratios are ported, never files.

### Slice 6 — Iron Division (mechs and armour)
| | We bring | They bring |
|---|---|---|
| Machines | **Mechs:** Spiritwolf → Timberwolf → Enforcer (X-Div HP 400 / 550 / 900, front armour 80 / 110 / 140). **Tanks:** a fast rocket scout (Hunter line), a support tank (Scimitar line), a heavy (Siege line). 15 X-Div hulls are merged into about 6 | **Goliath** heavy drones and an alien walker, placed in Destroyer-and-later crews |
| Weapons | mech guns in three steps (MAG / gauss / rail, then pulse and ion), rocket and cannon ladders mapped onto vanilla `vehicle_*` | anti-armour weapons in regular crews, so a mech needs infantry around it |
| Rules | front, side and rear armour (needs code); wrecks give cover | the same |

**Armada play.** Buy or build as many hulls as you can pay for; each needs its own guns and armour plates. A mixed force is the strongest answer, but an all-armour drop is a legal choice. What keeps it a decision:
- each hull costs far more than a soldier, has monthly upkeep, and damage means repair time in the base
- tanks cannot climb, enter most buildings or hold a flank, so UFO interiors still need infantry
- alien crews answer: anti-armour weapons and EMP in every crew from slice 6, and the Goliath to duel your heavies

*Facts [V]:* a vehicle sits in an ordinary Crew seat; the cap is `StrikeTeamMechanicalMembersLimitPq.Limit` on `dropship_tier1–3.json` (1 / 2 / 3; `uoo_teleporter` 3, `uoo_teleporter_endgame` 4). Vehicles use no living quarters (`PersonnelCapacity` 0) and cost 5,000 upkeep each. Hulls are one tile, so a full load of vehicles takes the same room as a full load of soldiers [V].

*Bodies:* the mech is tried on the humanoid **Andron** skeleton scaled up (it already walks, aims and dies), so no new skeleton is needed [?]. MARS/Ares hulls carry the tanks. Every unit in the game stands on **one tile** and no code supports more [V code], so mechs and tanks are one tile wide in the rules and only look bigger; the model may overhang its tile a little.

### Slice 7 — Air War (fighters)
Vanilla has three interceptor tiers; X-Division has 24 human combat aircraft, mostly near-duplicates. We take **four lines with a clear job**, three tiers each where the ladder supports it:

| Line | X-Division source | Job |
|---|---|---|
| Dogfighter | Condor → Corsair → Contrail | guns, agility, kills escorts |
| Missile hunter | Foxtrot → Lancer → Fury / Merlin | torpedoes against big UFOs, clumsy |
| Multirole | Firebird → Marauder → Cyclone | mixed load |
| Alien-tech prototypes | Z-01 → Z-05 | fast late craft, built from captured fighter datacores |

Plus the **AWACS** (radar, no real weapons). *They bring:* escort wings, interceptors that hunt our aircraft, anti-missile and mine weapons. *Link to the ground:* a fighter kept on station over a mission gives **one strafing or bombing run** there (slice 8 rules); alien air superiority gives it to them instead.

### Slice 8 — Hell Let Loose (the big battle)
| | We bring | They bring |
|---|---|---|
| Fire support | off-map **artillery** and **airstrikes**, called by a soldier with a radio or a thrown marker; mech artillery | **orbital and mortar bombardment** called by a visible alien spotter |
| Clouds | smoke ladder, incendiary, chemical, EMP (kills shields and machines) | acid, blood gas, dense smoke that blinds our snipers |
| Bodies | **local troops as real fireteams**, better armed as the war goes on (X-Div does exactly this by date) | assault waves by teleporter, swarm rushes |
| Nerve | officers rally the squad | broken units panic, drop their weapon or fire wildly at the nearest target, on **both** sides |
| Mission | **Frontline** battle: 24 soldiers, a mech and allies against waves, on terror maps | the same map, from the other end |

*Known route:* vanilla items and aliens already carry timed explosions as data (`EnvironmentEffect` with a countdown, on biter and reaper), and grenades that go off at the end of the turn (`grenade_delayed`), so the delayed blast from a thrown marker is data [V, untested]. The radio button, off-map targeting and alien spotter AI need code.

### Slice 9 — Total War (the last tier)
Singularity weapons for mechs and aircraft · the Enforcer at full power · Praetor and Andronx command hierarchy (kill the controller, its machines shut down) · alien swarm Queen as a boss · Dreadnought and Mothership missions · alien strategy that answers your strength · final balance pass across all nine slices.

*May slip:* swarm Queen, Mothership mission.

## What each slice adds per pillar

| Pillar | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| P1 content | Division MK1 | Division MK2–3, laser MK3 | MAG, Pulse, support, droids | Rail, Sonic, aircraft | AntiMatter, vehicles |
| Tech tree (new projects) | 6 | 20 | 30 | 25 | 20 |
| P2 rebalance | all vanilla by rule | medals, air | economy at 2× squads | elite gates | full-ladder pass |
| P3 squads | 16 v ~×1.75 | 20 | — | 24 | — |
| P4 firefights | auto, suppression, flat TU | position TU | ballistics | — | — |
| P5 inventory | kit + backpack | costs by position | carriers | — | — |
| P6 armour | — | light pair | scout, line 3 | line 4, heavy | end tier |
| P7 enemies | 1 | 3 | 3 | 3 + elites | 4 |
| P8 skills | auto stat skills | choice, TU skills | — | actives | — |
| P9 mutations | — | — | v1 | v2 | end tier |

Tech tree in slices 6–9: about 12 / 10 / 8 / 5 more. Slices 6–9: S6 = P1, P7 (machines) · S7 = P1, P2 (air) · S8 = P4, P7, P3 (firepower, both sides) · S9 = all, final balance.

## Testing (user decision, 2026-12-22)

The user plays when **all slices are done**; no installs or play tests in between. Therefore:
- Every finished slice is frozen as `mods/_xo_slice<N>/` (install-ready, never edited), so a fault found at the end can be traced to the slice that brought it.
- New code modules get their own on/off switch, so one broken part can be turned off without losing the rest.
- Prefer techniques already proven in game (probe, inventory, Harridan test) and offline proofs; every [GAME] item goes into one list for the final test, in campaign order.

### Slice 10 — They Think (group AI, ordered 2026-12-23)

Aliens near each other form groups, share what they know and act on a common plan: pin and flank, poke, rush, bait, hold. User: "No need for another balance so stats stay just ai improvements", "no needed to show it, just code". Built after slice 9 and before the user's final test. Spec: `design/slice-10-spec.md`.

## Status

| Slice | State |
|---|---|
| 1 | built, reviewed, installed and enabled 2026-12-21; not yet played |
| 2 | built and reviewed, not installed: the user chose on 2026-12-22 to keep developing. Frozen, install-ready copy: `mods/_xo_slice2/` (do not edit; spec: `design/slice-2-spec.md`) |
| 3 | built, reviewed and frozen 2026-12-22 as `mods/_xo_slice3/` (v1.2.0, code 1.4.1), not installed, never run in game (spec: `design/slice-3-spec.md`) |
| 4 | built, reviewed and frozen 2026-12-22 as `mods/_xo_slice4/` (v1.3.0, code 1.6.1), not installed, never run in game (spec: `design/slice-4-spec.md`) |
| 5 | built, reviewed and frozen 2026-12-22 as `mods/_xo_slice5/` (v1.4.0, code 1.7.1), not installed, never run in game (spec: `design/slice-5-spec.md`). Own 3D models for the AntiMatter rifle and machinegun and the Dark rifle and machinegun; the other AntiMatter classes still use vanilla models |
| 6 | built, reviewed and frozen 2026-12-22 as `mods/_xo_slice6/` (v1.5.0, code 1.9.4), not installed (spec with 13 amendments: `design/slice-6-spec.md`). Tanks, mechs, Lances, Goliath, Walker, the Mastiff APC (six riders) and the URSA mech on 3 x 3 tiles. Live runs proved the enemies, late missions and, in the prototype `mods/xo_bigtest`, moving, riding, fighting and wrecks; code 1.9.x itself has not run in the game yet, because the user paused live tests |
| 7, 8, 9 | built 2026-12-22 to 2026-12-24: the air war, strikes on both sides, the finish (`design/slice-7-spec.md`, `-8-`, `-9-`; amendments win) |
| 1–10 | **released 2026-12-24 as `xo_overhaul` 2.0.0** (from `_xo_slice10za`, 1.10.26, code 1.17.19), installed and enabled in the user's profile; next: his impressions (`final-test-list.md`). Work goes on in `mods/_xo_next`, never in `mods/xo_overhaul` |
| 11 | ordered 2026-12-24, **installed 2026-12-25 as 2.1.0, then 2.1.1 (skill button, honest research texts: `_xo_slice11f`)** (`_xo_slice11d`): squad move, combat log, mod options, Field Manual (`design/slice-11-spec.md`) |
| 12 | **2.2.0, installed 2026-12-28:** new starting places, enemies notice men without cover, faster planning |
| 13 | **2.3.0, installed 2026-12-29:** enemies in view at the start, 0 to 40 % more enemies, plans without the old limits |
| 14 | **2.4.0, installed 2026-12-30:** medals with one ability to choose take the place of tracks and skills (`design/medals.md`) |
| 15 | **2.5.0 and 2.5.1, installed 2026-12-31:** second medal round (`design/medals-2.md`); the medal tooltip shows the chosen ability. Next: his campaign |
