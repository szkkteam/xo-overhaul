# Slice 7 build spec — "Air War" (2026-12-22)

Same format as `docs/design/slice-6-spec.md`. Built in `mods/_xo_next/` **after slice 6 is frozen** as `mods/_xo_slice6/`; section J says what may start earlier. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code or our tools · **[S]** read by a scout (`slice-7-handoff/scout-*.md`) · **[?]** not verified · **[GAME]** only a start of the game can prove it.
Nothing was run in game. I wrote this one file only; the simulation used a scratch copy of `balance/`.
Ground rules applied: the user's own playthrough comes after slice 9; we may run short live tests ourselves for critical parts (skill `game-test`, isolated profile, batched) · every code part has a switch in `assembly/common/modules.json` · no shipped template renamed or deleted · every new toy has an alien answer in the same slice · the research list stays near 15 open projects.

## Amendments (on top win)
1. **Planes in the air battle are flat outline drawings, not 3D** (`slice-7-handoff/art-models.md`, 2026-12-22). A model is only the source for pictures: battle drawing, icons, 11 health pictures, hangar picture with engine and weapon layers, building pictures. So section H changes: no combat bundle, no rig, no animation; all six aircraft can get their own model and pictures, none needs a stand-in for long.
2. **Test T1** = the profile points to the Phantom's prefab and a small code part swaps the four sprites, the scale and the hardpoints. An own prefab is plan B.
3. File stem `xo_corsair_*` and so on: vanilla still holds leftover `corsair_h.png` and `corsair_v.png`. A script checks that every picture of a plane exists under one stem (no fallback in the game).
4. Salvo: `ACAttackMode=AllEnemies` fires at every enemy in range, ammunition per target (data). Only the squadron leader decides about a crash site, so escorts leave none by themselves.
5. **Air tables** (`balance/air_*.csv`, 2026-12-22; checked only with `tools/xo_airsim.py`, our copy of the game's auto-resolve, never in game). These win over sections B, E and F:
   - **Section B, gates:** a Corsair pair loses to a Harvester with 2 Interceptors, and loses at least 30 % health against an escorted Cruiser (day 241). Both replace "a Corsair pair loses to a lone Destroyer / cannot hurt a Cruiser", which vanilla's cannons make impossible. "Nothing but the Contrail survives" is dropped; its job is the cheapest win against fighter wings. Also dropped (coordinator): "a Corsair kills one escort per pass" and "a Contrail alone survives one pass against a wing of five".
   - **Section B, hunters:** Lancer 4 torpedoes + point defence (or 5 torpedoes), $850,000, upkeep 100,000. Merlin 6 + point defence, $1,350,000, upkeep 150,000. Both helpless without escort.
   - **Hardpoints:** a slot that takes only half-width weapons = `PairedSlotAircraftEquipmentWidthPq` with `Width: Half` and no pair link [V code, not run].
   - **Section E, the enemy must hurt:** a full squad of its day that wins against the escorted UFO loses about 25-40 % health on Soldier. Escorts get better guns and plating in three steps: from day 137, 215 and 304 (`escorts.csv`). They are new *profiles* with vanilla's `UFOType` (Parent = the vanilla fighter, interceptor or defender) and new producers that point to them; no new UFO type. [GAME]: a running save meets such a profile without an error.
   - **Wings** (first draft; now section E and `air_wings.csv`): Destroyer, Observer 2 Fighters / 4 Fighters · Abductor, Bomber 1 Fighter + 1 Interceptor / 2 Fighters, 1 Interceptor, 1 Defender · Cruiser 1 Interceptor + 1 Defender / 2 + 1 · Harvester, Battleship 2 Interceptors / 3 Interceptors, 1 Defender. Nothing before day 137 changes.
   - **Difficulty:** vanilla's `ac_enemy_weapon_damage` (0.75 / 1 / 1.25 / 1.5) also scales our new guns [V code].
6. **Decided (coordinator), numbers from `tools/xo_airsim.py`, never seen in game:**
   - **UFO armour** (`balance/air_ufos.csv`): **Cruiser 40 -> 71**, by a patch on its profile. Three Corsairs then lose to an escorted Cruiser (win 6 %); 2 Corsairs + 1 Merlin and 2 Corsairs + 1 Lancer still win. **Harvester (75) and Battleship (100) stay vanilla:** three Geminis beat an escorted Harvester with 40 % health lost, and three Corsairs already lose to an escorted Battleship. Three Corsairs still beat an escorted Harvester; 109 would stop that and Geminis would still win.
   - **What else the armour touches [V code]:** crash-site crew and loot do not use it. **Base defence batteries do** (`RetaliationMission.SimulateAirDefence`, batteries have no penetration): a hit on a raiding Cruiser (from day 304) falls from 80 to 49 on tier 1, 100 to 69 on tier 2, 280 to 249 on tier 3, 440 to 409 on tier 4. **Open:** accept it, or give the batteries penetration (this also helps them against every other armoured UFO).
   - **Angel H4: two torpedoes at most** (`torpedo_max` in `aircraft.csv`), because its job is dogfighting; torpedoes per $1M are then 3.1, the Lancer has 4.7. Built in slice 7's staging `mods/_xo_next` after the slice 6 freeze, never in a frozen slice: hardpoints 3 and 4 of `xo_interceptor_tier1_hp4.json` get a second entry in `InventorySlotAddPrerequisites`: `ForwardInventorySlotPq` (`Forward: Slotable`) around a logic prerequisite with `Operator: None` and one `DLEPq` per id `torpedo_tier1` to `torpedo_tier4` (`Target: Xenonauts.Strategy.Components.AircraftEquipmentIdentifierComponent`, `Compare: Is`), all `Variant: Unlocks`. Four cannons, lances or missiles still fit [V code, not run].
   - **Saves [from code, not run]:** an Angel H4 that already exists keeps its four torpedoes and its old hardpoints; only newly built ones are limited. [GAME]: such a save loads without an error.
7. **T1 and T2 must also measure** (the auto-resolve has none of it):
   - *Turning:* seconds for a half circle, and whether a Corsair gets behind a Fighter (60) and a Contrail behind an Interceptor (100); whether a Lancer (35) or Merlin (20) can still bring torpedoes to bear.
   - *Point defence:* share of incoming missiles shot down for 1, 2 and 6 missiles; whether it wastes its 12 rounds on aircraft; whether two of them make missiles useless.
   - *Mines:* whether a projectile with speed 0 stays in the air, hits a UFO that flies into it, spares our own planes, and vanishes; hits per rack against a Cruiser and against a Fighter.
   - *The new escort guns by hand:* health lost per fight against the 25-40 % of the auto-resolve; time to lose a plane that flies straight.
   - *Defenders:* share of our torpedoes a wing with one and with two Defenders stops.

8. **Base batteries (coordinator, 2026-12-22):** their hits on a raiding Cruiser fall with its new armour (tier 1 80 to 49, tier 3 280 to 249). Accepted, batteries stay as they are. Harvester and Battleship keep vanilla armour. One line in the README: upgrade the batteries before the Cruisers come.

## A. The phase
- **No phase of its own.** Content enters from day 130 (fighter datacores) to day 274 (Harvester) [V `xo_tree.py show`].
- **New for the player:** six aircraft in three lines plus the AWACS, four air weapons that change a decision, and (if test T2 passes) squadrons of five.
- **Parity:**
  | Player gets | Aliens answer | From |
  |---|---|---|
  | Corsair, salvo missiles | escort wings on every UFO class, growing with the class | Destroyer |
  | Lancer, Merlin (torpedoes) | Defenders with anti-missile fire in the wings of big UFOs [S vanilla item] | Abductor |
  | point defence, mines | heavier hunter wings that come for our fighters (`AirSuperiorityMission` [S code]) | day 150 |
  | Contrail, Z-1, Focus burst | Interceptor wings beside Harvesters and Battleships | day 241 |
  | AWACS | hunters find the AWACS too: it cannot evade | with the AWACS |
  | squadrons of five (option B) | wings of five | same test |

## B. Lines, tiers and vanilla's four (guidance 1)
**I agree: three lines carried by aircraft that feel different, and one prototype.** A fourth full line would be two more near-copies of the Phantom.
| Line | Job | Tier 1 | Tier 2 | Tier 3 | New |
|---|---|---|---|---|---|
| Dogfighter | guns and agility, kills escorts | Angel (vanilla) | **Corsair** | **Contrail** | 2 |
| Missile hunter | torpedoes against big UFOs, slow to turn, thin armour | — | **Lancer** | **Merlin** | 2 |
| Multirole | mixed load, the default | — | Phantom (vanilla) | Gemini (vanilla) | 0 |
| Prototype | fastest craft, small load, costly | — | **Z-1** | — | 1 |
| Support | radar, no fight | **AWACS** | | | 1 |
- **Falcon:** unchanged starting plane. **Angel:** the first Dogfighter. **Phantom and Gemini:** they *are* the Multirole line; their H4 airframes (slice 4, shipped) stay the upgrade. Nothing vanilla is removed or renamed.
- **Dropped rows (never shipped):** `xo_air_marauder`, `xo_air_cyclone`, `xo_air_prototype_ii`. No later row needs them [V `tech_tree.csv`].
- **How they differ, as results** (table agent sets numbers; vanilla: Angel 100 HP, combat speed 0.6; Phantom 150 / 0.9; Gemini 200 / 1.2 [S]):
  | Plane | Hardpoints | Feel |
  |---|---|---|
  | Corsair | 2 cannon, 2 light missile | out-turns a Fighter; a pair beats two Fighters; loses to escorted big UFOs |
  | Contrail | 3 cannon or lance, 1 missile | out-turns an Interceptor; the cheapest win against fighter wings |
  | Lancer | 4 torpedo, 1 point defence | two torpedoes take a third of a Cruiser; dies to two Fighters if unescorted |
  | Merlin | 6 torpedo, 1 point defence | one sortie cripples a Harvester; slowest turn in the game |
  | Z-1 | 1 cannon, 1 missile | catches any UFO on the world map; half a Phantom's health |
  | AWACS | none | radar range x3 for its squadron (`DetectionS` on the profile; a squadron uses its best member [S code]); no evasive roll |
- **Gate for "different":** in the vanilla auto-resolve (two full simulations [S code]) a Lancer pair must lose to two Fighters and beat a lone Destroyer; a Corsair pair beats two Fighters and loses to a Harvester with 2 Interceptors (amendment 5). Checked with `slice-7-handoff/tables/airsim.py gates`.

## C. Squadron size: A or B (coordinator's question)
**Facts [V code, read now]:**
- A formation has 3 spawn points per side (odd) or 2 (even); one aircraft too many throws [S].
- Spawn points are **not** used from the map directly. `StrategyToACMissionStartParameters.CreateFormationsAndSpawnPointsForPlayer` turns each map point into an entity with `Template.CreateSpawnPoint(members, position, rotation, scale)` and links it to its formation entity. The battle start and the in-battle redeploy (`ACFormationSystem`) both read only these entities.
- So a **postfix on that one method can add escort points to every formation** at computed offsets, for both sides and for the auto-resolve, which uses the same start code. No Unity work. I agree with the coordinator, against the scout's "large".
- What is left: the two add-member gates (`XenonautSquadronSystem.cs:377,455`), and three screens that loop to `SQUADRON_MAX_SIZE` and index rows that exist three times in the prefab (`AirInterceptedElement`, `AirLaunchControlElement`, `AirSquadronInfoElement`). The rows must be cloned at runtime before the constant rises: medium code.
- Aliens have no cap in code; wing size is data.
**Decision:** the slice is specified for **A (3 against 3)** and every number above works with it. **B = up to 5 per side** is test T2 (section I), right after T1. Five, not six: odd counts keep the leader formations, the arena radius is 30 [S], and five rows fit the launch window [?]. If T2 passes, module `bigwings` (switch) goes in, hangar slots and upkeep stay as they are, and section E's wings use their "B" column. If it fails or the fight is unreadable, nothing else changes.
- With B the armada is real in the air too: three squadrons of five is fifteen aircraft, limited by hangars and upkeep (section F).

## D. Weapons (guidance 2)
- **Tier 4 is already wired:** slice 5 built `xo_air_cannon_tier4`, `xo_air_missile_tier4`, `xo_air_torpedo_tier4` and `xo_air_reactor_plasma` as engineering projects behind `xo_air_plasma_weapons` [V folder `mods/_xo_next/.../engineering`]. The staging patches on the items change names and pictures only [S]. Nothing to do, and no second project.
- **Left unused in vanilla:** `weapon_lance_2` (Advanced Laser Lance) [S]. It gets one engineering build behind the shipped `xo_laser_tech_ultimate`; no research row.
- **Four new weapons, each a decision:**
  | id | Built from | Decision |
  |---|---|---|
  | `xo_air_pointdefence` | vanilla's Defender weapon and its anti-missile projectile (targets `Aircraft` and `Missile` [S]) with hardpoint type `Weapon` | a weapon slot that shoots missiles down, limited rounds: safety or firepower |
  | `xo_air_mines` | a projectile with speed 0, `Damageable`, self-destructing [S risk note] | drop a field and pull the UFO through it; useless against agile fighters |
  | `xo_air_salvo` | a light missile with 6 rounds, short reload, wide arc; two targets per shot only if scout 4 finds it in data | many small hits against escorts or two big ones against the UFO |
  | `xo_air_focus` | a lance with 2 shots, very high damage, range 3 | go close to a Battleship for one burst, or stay away |
- Research: point defence and mines by `xo_air_antimissile`; the salvo comes with the Corsair, the Focus burst with the Contrail. No extra rows.
- Missiles in `Equipment` slots (the Falcon does it) are not understood yet [S]: scout 3 before any hardpoint layout is final.

## E. The enemy (guidance 3)
- **Escort ladder, data only:** escorts are producers listed in a mission definition's `Participants`, first leads [S]. We patch the mission definitions of each UFO class, not the 881-entry timeline.
  | UFO class | Wing with A (lead + 2 at most) | Wing with B (up to 5) |
  |---|---|---|
  | Destroyer, Observer | 2 Fighters | 3 Fighters (was 4) |
  | Abductor, Bomber | 1 Fighter, 1 Interceptor | 1 Fighter, 1 Interceptor, 1 Defender (was one Fighter more) |
  | Cruiser | 1 Interceptor, 1 Defender | 1 Interceptor, 2 Defenders (was 2 and 1); from day 304 as the Harvester |
  | Harvester, Battleship | 2 Interceptors | 2 Interceptors, 2 Defenders (was 3 and 1: a plane must live 4 s after the first hit) |
- With A, a wing can never be larger than vanilla's largest, so the escorts grow by **type and equipment**: a tougher Fighter, Interceptor and Defender per step (`balance/air_escorts.csv`, amendment 5).
- **Hunters:** vanilla has eight air-superiority missions that chase player squadrons (detection 80, pursuit 500 [S]). We add later, heavier wings to the spawn tables from day 150 and day 241.
- **No new UFO type in this slice.** Types are fixed when a campaign starts [S code]; a new one needs catch-up code for the alien side that nobody has written. The token `datacore_xo_heavy_fighter` leaves the Z-1 row; its evidence is the vanilla fighter datacore.
- **Dropships:** nothing changes. Hunters ignore dropships in code [S `AirSuperiorityMission.cs:155`] and we keep that. We add no mission that meets a dropship, because that meeting is an automatic loss without a fight [S].
- Each shot-down escort is one more UFO. Whether it leaves a crash site is scout 5; if it does, escorts leave none (they would flood the ground game).

## F. Economy and research (guidance 6)
- **Money [slice 6 income model, ±50 %]:** after machines about $2-7M is left by day 240. Prices: Corsair $900,000, Lancer $850,000, Z-1 $900,000 (was 1,400,000), AWACS $600,000, Merlin $1,350,000, Contrail $1,800,000 (vanilla: Phantom $750,000, Gemini $1,200,000 [S]). Monthly upkeep by `Expense`: 100,000 to 250,000 (vanilla 100,000 to 200,000 [S]). So an air armada and a ground armada compete for the same money; that is the choice.
- **Build time** is the early brake, as for the Hunters: vanilla's duration masters, Corsair like the Phantom, Contrail and Merlin like the Gemini.
- **Hangars:** one aircraft per hangar slot as in vanilla; no new building. Each plane is built new into an empty hangar (`StartBuildAircraftEffect`), like the H4 airframes.
- **Research: what gives way.** Three rows are dropped (B), `xo_air_awacs` becomes an autocomplete (it only unlocks a purchase), `xo_air_antimissile` moves behind the Lancer. Timed rows left: Corsair (day 130), Lancer (170), point defence (170+), Contrail (274).
  | Open projects, mean / worst [V my simulation, 50 runs] | day 210 | day 230 | day 240 | day 250 | day 270 | day 290 |
  |---|---|---|---|---|---|---|
  | slices 1-6 | 9.2 / 17 | 11.4 / 19 | 11.7 / 19 | 12.8 / 19 | 10.2 / 16 | 9.8 / 15 |
  | slices 1-7 today | 9.3 / 18 | 11.9 / 22 | 12.2 / 21 | 12.9 / 20 | 10.4 / 17 | 11.3 / 20 |
  | slices 1-7 with the changes | 9.3 / 18 | 11.7 / 19 | 11.8 / 19 | **12.7 / 19** | 10.0 / 16 | 9.9 / 17 |
  - The slice adds nothing to the worst case at days 230-270. All five kept rows are reached in 100 % of runs. The headline "second fighter line" stays `xo_air_corsair`.

## G. AWACS and the strafing run (guidance 4)
- **AWACS: data**, as the scout found. A purchase after its autocomplete research, own profile `xo_awacs`, large `DetectionS`, no weapon slots, no evasive roll.
- **Strafing run: all of it in slice 8.** A marker now would be code in the hand-over from strategy to ground combat with no effect a player or a test can see, and slice 8 would touch the same place again for the strike itself. Slice 7 only keeps the door open: every fighter profile carries a plain data tag for its strike type (guns or bombs), which slice 8 reads.

## H. Own models (guidance 5)
| Model | Shape language, one line | Needed to ship |
|---|---|---|
| **Corsair** | short twin-boom fighter, big bubble canopy, gun pods under a straight wing: a brawler | yes |
| **Lancer** | long spine, small canted tail, two torpedoes as long as the fuselage slung under it: a carrier of one idea | yes |
| Merlin | the Lancer's body with a second wing pair and four racks | no: Lancer model, other paint, until done |
| Contrail | forward-swept wing, alien-alloy panels, one glowing spine: ours, but learned from them | no: Gemini prefab with own picture until done |
| Z-1 | thin flying wing with a saucer's rim, no tail | no: Phantom prefab until done |
| AWACS | fat twin-prop with a flat radar disc on a pylon | no: Falcon prefab until done |
- **Two models carry the slice.** The prefab path is data on the profile, so a stand-in can be replaced later without touching a save.
- Process: the URSA standard (shape in words, clay sheet with a vanilla Phantom for scale, user sees it, approved copy kept, one `gpt-6.3-astra` refine pass, shared palette), skills `art-model` and `blender-game-model`.
- **What an air-combat prefab must prove before any second model is ordered (test T1):** scripts on the vanilla prefab and whether our stubs bind · facing and scale in the top-down fight · hardpoint and muzzle points · engine trail · collider and hit · damage and death effect · the combat icon `ac_combatant_*` · the hangar picture with its equipment layers, which are found by the portrait's file name and have no fallback [V slice 4 item board] · hangar building pictures · the strike-team prefab (reused).

## I. Tests
- **Offline:** `x2.py validate`; `xo_tree.py check` (0 errors, no `planned:` in slice 7, table of F); a script that lists every mission definition's wing and fails above the spawn points available (3, or 5 with `bigwings`).
- **Live, batched in two starts (skill `game-test`, isolated profile, only our mods):**
  - **T1 one plane:** a grey Corsair with a vanilla loadout: build, hangar screen, launch, fight, fire, take damage, die, auto-resolve, save and load.
  - **T2 wings of five:** spawn postfix, gates and cloned rows; five against five by hand and by auto-resolve; launch, squadron and interception windows.
  - Second start, when the weapons exist: point defence shoots a missile down; a mine is used up by one hit and does not tick; an escorted Cruiser arrives with its wing.
- **Final list (for the user):** section "In-game check".

## J. Work packages
**Hand-off board:** `docs/design/slice-7-handoff/` (exists) with one file per owner: `tables.md`, `tree.md`, `aircraft.md`, `weapons.md`, `enemies.md`, `code.md`, `art-models.md`, `art-icons.md`, `tests.md`.

**Open scout questions**
1. Which scripts and child objects does `aircombat/actor/xenonaut/interceptor_tier1.prefab` carry (dump with `unity_extract.py prefab`)?
2. Do the launch, squadron and interception windows have room for five rows, and where are the row objects created?
3. Which rule lets a missile sit in the Falcon's `Equipment` slot?
4. Can one weapon fire at two targets by data (`AirCombatAttackMode`, ammo per shot)?
5. Does a shot-down escort leave a crash site, and which field stops it?
6. Are mission definitions and aircraft profiles read fresh on load, or copied into the save (section K)?

**May start before slice 6 is frozen** (nothing written into `mods/_xo_next/`, `balance/` or `tools/`)
| WP | Agent | Owns until the freeze |
|---|---|---|
| P1 Scouts 1-6 | scout swarm; C# engineer for 2 | board files |
| P2 Corsair model and T1 | art-engineer, then mod-engineer for the test mod | `art/xo_slice7_air/`, test mod `mods/xo_airtest/` (not shipped) |
| P3 T2 prototype | mod-engineer | `mods/xo_airtest/src/` |
| P4 Table drafts | mod-builder | `balance/air_*.csv`: six profiles, four weapons, wings, tree changes of F |
| P5 Lancer clay sheet, icons | art-builder | `art/xo_slice7_air/`, `art/xo_slice7_icons/` |

**After the freeze**
| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 1 Tables in | mod-builder | `balance/*.csv` | P4 | — |
| 2 Aircraft | mod-builder | `template/strategy/aircraft/profiles/xenonaut/xo_*`, their engineering projects, Xenopedia | 1, scouts 3, 6 | yes |
| 3 Weapons | mod-builder | `item/aircraft_equipment/xo_air_*`, `projectiles/xo_*`, their builds, the lance 2 build | 1, scouts 3, 4 | yes |
| 4 Enemy air | mod-builder | `data/strategy/mission_definitions/**`, `data/strategy/template_producers/**` (air only), hunter entries | 1, scout 5, T2 result | yes |
| 5 Code | mod-engineer | `src/**`: CatchUp for six aircraft types, `bigwings` if T2 passed; `modules.json`, `NOTES.md` | 2, P3 | — |
| 6 Art | art-engineer, art-builder | bundles for Corsair and Lancer, pictures and layers for all six | P2, P5, 2 | yes |
| 7 Research | mod-builder | changes of F, `xo_tree.py gen --slice 7` | 2, 3 | — |
| 8 Review, freeze | mod-reviewer, main | findings; README, catalog, test list lines, `mods/_xo_slice7` | all | — |

## K. Save compatibility from slice 6 (guidance 7)
- **New aircraft types** are fixed at campaign start; an unknown one throws when it is delivered [S code]. CatchUp already appends our H4 airframes to `AircraftRequisition` (slice 4); the same call takes the six new types. It runs with the module that cannot be switched off.
- **New items, engineering and research projects:** CatchUp as in every slice.
- **Wings and hunters:** patched data. Whether a running campaign reads mission definitions fresh is scout 6. If not, a slice 6 save keeps vanilla's wings and gets our aircraft: weaker enemy, nothing broken.
- **`bigwings`:** no saved state. Switched off with a squadron of five in a save: the two gates only stop adding, and the spawn postfix must stay active while any squadron is larger than three (the module checks, not the switch).
- A stand-in prefab replaced by an own model later changes one path on a profile: safe.

## L. Risks and cut line
- **The air-combat prefab is the one unknown that own models stand on.** T1 comes first; if our bundle cannot carry a working plane, all six fly vanilla prefabs with own pictures and the slice still ships.
- **Balance of the fight without play:** the two-simulation auto-resolve is the measure we have; the gate in B uses it.
- **B changes three vanilla windows at runtime.** It stays out unless T2 is clean in all three.
- **Cut line, first to go:** (1) `bigwings`, (2) mines, (3) Z-1, (4) Merlin, (5) own models beyond the Corsair, (6) hunter additions. **Never cut:** Corsair, Lancer, point defence, the escort ladder, the research changes, CatchUp for the new types.

## In-game check (lines for `docs/final-test-list.md`)
1. Corsair and Lancer: built into an empty hangar, right picture with engine and armour layers, own model in the fight.
2. A Lancer pair without escort loses to two Fighters; with two Corsairs it kills a Cruiser.
3. Point defence shoots an incoming missile down; a mine field hurts a big UFO once per mine.
4. Destroyers and later UFOs arrive with escorts; hunters chase fighters, never a dropship.
5. AWACS in a squadron: UFOs are seen much earlier.
6. If built: a squadron of five launches, fights and shows five rows in every window.

## Open questions, with my answer
1. **A or B?** Build for A, test B early; take B at five per side only if all three windows are clean. Reason: the armada wish is worth one test, but the slice may not depend on it.
2. **Marker now or strike in slice 8?** All in slice 8.
3. **A new alien fighter type?** No, tougher loadouts on the vanilla two; a new type needs alien-side catch-up code.
4. **How many own models?** Two to ship (Corsair, Lancer); the other four when the pipeline is free, each replacing a stand-in.
5. **Decision only the user can make:** none. He will see the Corsair clay sheet before it is refined, as for the URSA.
