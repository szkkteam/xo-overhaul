# Slice 5 build spec — "Last Stand" (2026-12-22)

Same format as `docs/design/slice-4-spec.md`. Built in `mods/_xo_next/` **after slice 4 is frozen** as `mods/_xo_slice4/`; section J says what may start earlier. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code or our tools · **[?]** not verified · **[GAME]** only play can prove it.
Nothing was run in game. I wrote this one file only; simulations used a scratch copy of `balance/`.
Ground rules applied: the user tests once, after slice 9 · vanilla bodies with our textures, no mesh swap, the Harridan stays on hold · every code part has a switch in `assembly/common/modules.json` · crews replace units, never add heads · crew firepower rises at most 10 points behind the squad's · each MK step at most x1.25 and with one handling gain · no shipped template is renamed or deleted (rule 12).

## Amendments (coordinator, 2026-12-22; they win over the text below)
From the checked facts in `slice-5-handoff/scout-b.md` (code reading, nothing run in game):
1. **Praetor beside a Psion Master:** the Praetor's aura makes aliens within 8 tiles unpinnable, so the Master could not be pinned. The aura skips actors in armour `xo_psion_master` (one check in the `praetor` module). "Pin him" must always work. Crews still do not put both at the same spawn point.
2. **Psion Master:** he needs abilities 106, 107 and 108. Unpatched he takes one more soldier every turn and can cast while pinned. The `psion` module therefore has three stateless hooks: prefix `EndOfTurnMindControlCountdown` (no countdown), postfix `JoinLeaveSuppressedState` (pinned: `EndMindcontrol` and stop), postfix `Ability.CanCast` (not while he holds a soldier or is pinned). Nothing extra is saved. The Clear Mind medal must still free his victim.
3. **Broodlings:** vanilla's `biter` kills itself after 3 rounds through `EnvironmentEffect`. Our Broodling replaces that component; this also holds for the fallback "two beside her".
4. **Brood spawn:** death triggers 134 + 137, controller `alien`, three handlers with `SpawnAsOccupant` (`AllowMultiSpawn` only fills her own footprint). Untested as a pair: keep the fallback ready behind one table value.
   **Built instead (2026-12-22):** her death sets off a harmless explosion (134 + 125) whose `spawnInExplosion` puts three Broodlings on different tiles, because three handlers could pick the same tile; the fallback is `BROOD = 0` in `tools/xo_crews.py`, then `write`. Not seen in game.
5. **Scuttler blast:** direct 0, stun 0, `empDamage` only; it replaces the Servitor's inherited 40-kinetic death blast. EMP is HP damage and never stun, so it takes health off. It also hurts alien machines and can chain between Scuttlers. That is wanted and goes into the Xenopedia text.
6. **Scuttler healing:** clear the inherited `Auto Heal`; otherwise he heals the Psion Master.
7. **Andronx:** "EMP counts" means that EMP may kill him; it does not stun him. The trigger is dead or stunned.
8. **Augments:** the drawback "EMP stuns him" has no vanilla mechanic. If the augments are built, the drawback is `EMPVulnerable` (EMP hurts him) instead.

From `slice-5-handoff/scout-a.md`:
9. **Aircraft module of `xo_singularity_harness`:** `reactor_plasma` (+7 power, Phantom H4 and Gemini H4). `engine_tier4` needs 80 power and no airframe gives more than 30.
   **Built instead:** `xo_reactor_plasma` through project `xo_air_reactor_plasma` (20 % more fuel, faster armour repair, +7 power; Phantom H4 and Gemini H4 only), because the Reactor slot is hidden and already filled, vanilla's `reactor_plasma` costs 25 armour and the armour repair, and +7 power alone buys nothing.
10. **The final transporter gets 24 seats** (it has 16 in vanilla and in slices 1-4, while its crews were scaled: Normal 27 -> 44 and 18 -> 31). Facts and method: `slice-5-handoff/items.md`, "Final transporter". Crew factor stays 1.75, which gives 1.8 and 1.3 aliens per seat (vanilla 1.7 and 1.1). The real seats come from the shared master team: the patch adds its own `TemplateRelationships` block to `uoo_teleporter_endgame`; changing the visible 16 alone does nothing. Machine limit 24, like every other transport (slice 1 rule: any seat may hold a vehicle); this replaces the 4 in section G. Survivors go straight on to part 2 without healing, so part 2 is measured with losses. Fallback: 16 seats with crews at vanilla size (27 and 18).
    **UOO teleporter:** 16 -> 20 seats, only if a 5 x 4 block stands on free floor in the data raid and on the bridge (their regions have 16 tiles; our DLL places the rest). Otherwise it stays at 16 and these two crews go down to about 1.4 x vanilla.
11. **New units never stand at `General`** in Battleships (no such point exists there). Terror 6-7, UOO and endgame: one for one at a spawn type the file already uses.

From `slice-5-handoff/scout-c.md`:
12. **AntiMatter MK4 "never reloads":** its own cell `xo_antimatter_core_<class>` with `Shots` 999 (precedent `alien_servitor_cell`), `GCItemMeta` with `HideAmmoSlot` and without `Reloadable`, built like the droid guns of slice 4. Not the melee pattern without `CompatibleAmmo`: a shot's `DamageType` comes from the clip, so a gun without one would lose it. No recharge ability (no file in the game uses it).
13. **Sentinel, Warder, Paragon keep ArmorID `exosuit`, Devastator keeps `colossus`.** Otherwise the paperdoll and portrait layers, jetpack and automed no longer fit. Looks go by template path, as built.
14. **Jetpack and Sentinel Helmet are modules, not part of the body.** They are delivered with the suit as the Buzzard gets its jetpack: the engineering project also grants `exosuit^jetpack` and `exosuit_sentinel_helmet`. Texts say "comes with", never "built in". Check that both modules fit at the same time.
15. **Looks:** body plus automed uses the key `colossus_extra_armour`; the Devastator look must hold for both prefabs. Materials: Reaper `reaper_alpha`, Symbiote `biter_clr` (its texture is `biter_alb`), `andron_tier2_large` is one material.

From the last slice 4 gun tuning (`tools/xo_power.py`, the one measure for guns and crews: 5 turns, real clip, reloads paid):
16. **The full-ladder pass (section I) also corrects the older branches in `_xo_next`** (the frozen slices stay as they are). `python tools/xo_gen.py scale` prints 130 misses. Order: (a) **Pulse** first: MK1 is too weak against Laser MK3 at armour 0 (sniper 0.94 x, shotgun 1.02 x, heavy 1.03 x) and minigun and cannon against Division MK3 (0.88 to 1.07 x); its MK2 sniper, minigun and cannon jump 1.29 to 1.56 x. (b) Division MK2/3 (up to 1.63 x at armour 20; minigun MK2 10.9 x at armour 40) and Laser MK3 (1.27 to 1.51 x) get flatter steps. (c) MAG MK1 against Division MK3 (1.29 to 1.68 x). (d) Then Rail and Sonic again, because they are measured against MAG and Pulse MK3, and last the crews of slices 2-5 against the new squad values.
17. The solver (`xo_gen.py tune`) takes about 9 minutes: split it by branch and run it in the background.

From the unit artist's trial (`art/xo_slice5_units/renders/trial_units.png`):
18. **Own armour items:** Droid MK3 gets ArmorID `xo_droid_mk3` (a plate that inherits `xo_droid` would wear the MK1/MK2 paint), MK4 its own as planned. Brood Mother and Broodling get their own armour items and must not repaint every vanilla Alpha and Symbiote. The enemies agent also checks where `reaper.alpha` stands before day 274: those stay ordinary Alphas, so the Mother is an own actor, not a patch on the vanilla one.
19. `andron_tier2_large` carries all two-hand LMGs correctly in every pose: Andronx and Droid MK4 keep it.

From the icon artist (112 pictures ready in `art/xo_slice5_icons/icons/`, names in `slice-5-handoff/art-icons.md`):
20. The project that strips a Dark gun for `xo_core_anti` is `xo_strip_dark` (same pattern as the seven slice 4 strip projects).
21. Items: vanilla's Fusion Cannon shows the plasma lance picture; patch its `Portrait` to `ST-::-ui/aircraft_weapons/cannon_tier4.png`.

## A. The phase
- **Start:** first Harvester loot, day 274 (ultradense alloys, Harvester datacore) [V `xo_tree.py dates`]. **Main stretch:** UOO bridge (about day 290 [?]), first Battleship (about day 300 [?]; phase 5 fires a Harvester after 6 days and Battleships after 15 and 26 days, then the Endless War [V `timeline_phase5_pre_endless.json`]). **End:** Operation Endgame, when the player chooses.
- **Crew files of this slice** [V]: `ufos/crew_battleship^{psyon,sebillian,wraith}`, `terror/crew_terror^tier_{6,7}^*`, `plot/uoo_dataraid`, `plot/uoo_bridge`, `plot/uoobridge_reinforcements_spawner{1-4}`, `endgame/endgame_crew`, `endgame_crew_part2`, `endgame_reinforcements_spawner{1-3}`. Plus single rows in Harvester crews (Dark gun carrier, see D).
- **New for the player:** Plasma MK3, AntiMatter MK1-4, Devastator, Sentinel / Warder / Paragon, Droid MK3-4, Rail and Sonic vehicle mounts, tier-4 aircraft weapons, the Eternal serum, augments, a better mind shield.
- **Parity (rule 8):**
  | Player gets | Aliens answer |
  |---|---|
  | AntiMatter (ignores armour) | **Dark guns** on guards and elites: they ignore most of ours too |
  | Devastator, Paragon | **Psion Master**: takes the soldier, whatever he wears |
  | Droid MK3-4, Rail and Sonic mounts | **Scuttler** packs (EMP burst), **Andronx** network |
  | Eternal serum, mind shield MK2 | Psion Master and the Eternal's own guard |
  | tier-4 aircraft weapons | Battleship escort wings (data) |
  | 24 seats, 3-4 machines per drop | **Brood Mother**: a body that turns into several |

## B. Research budget (rule 11: the list is full around day 250)
**Today** [V `xo_tree.py check`, whole tree, 100 runs]: open projects mean 15 / worst 23 on day 250, 14 / 22 on day 300. Slices 1-4 alone: 11.7 / 18 on day 250, falling to 6.7 / 12 on day 300.
**Rule for this slice: no slice 5 project with lab time opens before day 274.** Six rows break it today [V `xo_tree.py show`]: `xo_air_plasma_weapons` (194), `xo_antimatter_tech` (215), `xo_ares_weapons` (241), `xo_droid_mk3` (257), `xo_armour_warder` (257), `xo_augments` (257).

**Changes (all rows unshipped, so gates and points may change; ids stay)**
| Row | Change |
|---|---|
| `xo_antimatter_tech` | evidence = the Dark gun only (`item/weapon/alien_dark_weapon`); the Fusion gun alternative goes. First carrier stands in Harvester crews, so day 274 |
| `xo_air_plasma_weapons` | evidence = `item/datacore_harvester` only |
| `xo_droid_mk3` | evidence = `item/datacore_harvester` only (its corpse tokens become the engineering cost) |
| `xo_armour_warder` | science + `abstract_alloys_ultradense` |
| `xo_ares_weapons` | 0 points, `research_duration_autocomplete`, evidence `item/datacore_harvester`: it only unlocks builds that cost money |
| `xo_augments` | 0 points, autocomplete (it stays behind `xo_droid_mk3`) |
| `xo_antimatter_tech_ancient` | science + `xo_antimatter_tech_ultimate`, so MK3 and MK4 are never open together |
| `xo_singularity_harness` | grants `research:0.05` (it is a spine project) plus one real build, see G |
| `xo_plasma_tech_ultimate` | grants the vanilla plasma classes (as Laser and Gauss MK3: 5 guns [V `weapons.csv`]), not 8 |

**Result** [V my simulation, 100 runs, scratch copy; `hide_when` is not modelled, so real lists are shorter]:
| Open projects, mean / worst | day 250 | day 270 | day 290 | day 300 | day 320 |
|---|---|---|---|---|---|
| slices 1-4 | 11.7 / 18 | 9.6 / 16 | 7.4 / 13 | 6.7 / 12 | 4.8 / 11 |
| slices 1-5 today | 12.1 / 18 | 10.2 / 17 | 9.3 / 16 | 9.2 / 15 | 8.1 / 15 |
| slices 1-5 with the changes | **11.7 / 18** | **9.6 / 16** | 8.7 / 14 | 8.8 / 15 | 7.9 / 15 |
| whole tree with the changes | 14.6 / 21 | 12.9 / 19 | 13.8 / 23 | 14.0 / 22 | 12.7 / 22 |
- Slice 5 adds nothing up to day 270 and about 2 entries afterwards, where the list of slices 1-4 has already fallen by 4.
- The worst case of 22-23 comes from slices 6-9; each of them must apply the same day rule when it is built.
- Reach by day 360 [V same runs, whole tree]: AntiMatter MK1 100 %, MK3 97-100 %, MK4 96-100 %, Plasma MK3 100 %, Devastator 100 %, Paragon 100 %, Droid MK4 100 %, aircraft weapons 100 %, harness 100 %.
- **Gate for the tree agent:** `xo_tree.py check` 0 errors; no slice 5 row with points has "first day" under 274; every row has a real reward (no `planned:` left in slice 5).
- **The story is never locked:** no vanilla plot or endgame project gets a gate of ours [V rule in `tech-tree.md`].

## C. Vanilla content that fits (every pick still gets the rendered-image check)
| Vanilla | State | Use |
|---|---|---|
| rank `andron.alpha` | listed in `crew_battleship^wraith`, no actor exists; today a stand-in swap row [V `enemies.csv`] | **Andronx** fills the rank vanilla already spawns |
| rank `servitor.elite` | listed in the tier-5 air terror crew, no actor; stand-in row [V] | **Scuttler** fills it |
| prefab `andron_tier2_large` | worn by the Andron Elite [V armour `ArmorID`] | Andronx body, and Droid MK4 in droid paint |
| prefab `psyon_powerarmour_purple` | worn by the Psyon Leader [V] | Psion Master body with our texture |
| prefabs `servitor`, `reaper/default/alpha`, `biter` | in use; the Symbiote (`biter`) is in no crew [V] | Scuttler, Brood Mother, Broodling |
| `EnvironmentEffect`: death trigger with explosion (Heavy Servitor), countdown trigger that spawns an actor with armour and weapon (Reaper Zombie) [V] | both run in vanilla, never combined [?] | Scuttler burst; Brood Mother's brood |
| explosion damage field `empDamage` [V] | present in the Heavy Servitor's block, value 0 | Scuttler EMP burst |
| abilities `MindControl` (107), `MindControlAttack` (108), `Mesmerize` (106), `Regenerate HP` (118), `Auto Heal` (93, Servitor master) [V] | in use | Psion Master; Eternal serum; Droid MK4 self-repair |
| aircraft `cannon_tier4` (Fusion Cannon, 25 damage), `missile_tier4`, `torpedo_tier4` (Fusion Torpedo, 140) | no engineering project builds them [V folder list] | reward of `xo_air_plasma_weapons` |
| aircraft `engine_tier4` (High-Speed Turbine), `reactor_plasma`, `shield_bubble`, `armor_passiveregen`, `weapon_lance_2` | no project named after them [V]; whether something else grants them is [?] | reward of `xo_singularity_harness` (one of them) |
| `exosuit_sentinel_helmet` (module, `ModuleID` visor, exosuit paperdoll layer) | GC + ST, granted by nothing [V] | built into the Sentinel line |
| ranks free in the enum: `gundrone_heavy`, `general`, `sniper`, `pilot`, `scientist` [V `ranks.json`] | — | Psion Master = `psyon/default/general` |
- **Not what it looks like:** `armour_soldier_sentinel` is only a second build project for the vanilla exosuit ("Vanguard Armour") [V]. `torpedo_tier4.json` carries the asset name `torpedo_tier1` and `engine_tier4.json` the name `engine_basic` [V]: reference them by path only.
- **Transport limits:** since slice 1 every seat may hold a machine (16 / 20 / 24 by dropship tier; vanilla 1 / 2 / 3). UOO and endgame teleporters: amendment 10. Droids count as machines.

## D. Items (exact ids)
- **Plasma MK3:** `xo_plasma_<class>_mk3` on the vanilla v2 guns, generated like Gauss MK3. Handling gain: a cell that lasts one more burst before the reload.
- **AntiMatter:** `xo_antimatter_<class>_mk{1,2,3,4}`, 8 classes, clips `xo_antimatter_cell_<class>`, core `item/xo_core_anti` (already named in `branches.csv`).
  - Feel: slow, expensive, and armour does not matter (armour penetration 90 [V `branches.csv`]).
  - **Target, as a result per turn:** MK1 delivers at least 1.10 x the damage per turn of Rail MK3 against armour 60 and stays **below** Sonic MK3 against armour 0 to 20. So the three late branches keep their jobs: Rail = value against heavy armour, Sonic = pinning and light targets, AntiMatter = whatever stands behind the thickest plate.
  - MK steps of the rifle damage 1.14 / 1.15 / 1.16 [V `branches.csv` 105 / 120 / 138 / 160; the table agent rescales the level as it did for Rail].
  - **One handling gain per MK:** MK2 lighter and a bigger cell (one reload less per mission) · MK3 fewer TU per snap shot (one more shot per turn for rifle, carbine, pistol; one more burst for LMG and minigun every second turn) · MK4 "Ancient": a sealed core with 999 shots, never reloads (amendment 12). Fallback for MK4: clip x3.
  - Price check: every gun is an engineering build with cores; MK4 costs one `alien_singularity_core` per gun, which caps the number.
- **Dark guns (alien):** GC `alien_dark_{rifle,lmg,pistol}`, parents the vanilla Fusion guns; ST `item/weapon/alien_dark_weapon` (the tree token). Armour penetration 60, damage inside the band of section F. They are the evidence of `xo_antimatter_tech`.
- **Armour** (numbers in `balance/armour.csv` against Colossus v2 = 80 and Alphawolf = 30 [V]):
  | id | Vanilla body | Why pick it | Target |
  |---|---|---|---|
  | `xo_devastator` | colossus | the wall: survives one more Dark LMG burst than a Colossus v2 | armour about 95, automed kept, still slow |
  | `xo_sentinel` | exosuit | jump line: jetpack and Sentinel Helmet built in, full kit | armour about 30, lighter than the exosuit |
  | `xo_warder` | exosuit | the same with real plate | armour about 40 |
  | `xo_paragon` | exosuit | end tier: jump, plate, self-heal and psionic protection in one suit | armour about 48; costs one singularity core per suit |
  - Looks by armour template path (as built). Outfits: Devastator gunmetal and red; Sentinel line steel blue with white panels and a cold blue visor, deeper blue in three steps (coordinator 2026-12-22: not white and gold, because the enemy Praetor is ivory and gold and the Psion Master white and violet).
- **Vehicle mounts (`xo_ares_weapons`):** `xo_vehicle_cannon_rail`, `xo_vehicle_lmg_sonic`, children of `vehicle_cannon_plasma` and `vehicle_lmg_plasma`. Slices 6-9 reuse them for tanks and mechs, so the ids are final here.
- **Droid guns:** `xo_droid_lmg_plasma`, `xo_droid_lmg_rail`, built like the slice 4 ones (hand LMG parents, `Integrated`).
- **Aircraft:** engineering `xo_air_cannon_tier4`, `xo_air_missile_tier4`, `xo_air_torpedo_tier4` on the vanilla items (models: `aircraft_cannon_tier3`, `aircraft_missiles_all_tier3`). Display name of the research: "Aircraft Fusion Weapons" (id unchanged), because vanilla's items are called Fusion.
- **Kit:** `xo_mind_shield_mk2` (reward of `xo_psion_study`, child of vanilla's mind shield, engineering build).
- **Corpses (tree tokens [V]):** `corpse_xo_andronx`, `captured_xo_psion_master` (+ `corpse_xo_psion_master`), `corpse_xo_scuttler`, `corpse_xo_brood`. Each also gives its vanilla corpse, as the Andron Elite does.

## E. Enemies (replace, never add; vanilla bodies with our textures)
| Enemy | Actor and body | Mechanic | Replaces |
|---|---|---|---|
| **Psion Master** | `psyon/default/general`, armour `xo_psion_master`, body `psyon_powerarmour_purple`, white and violet | **code `psion`:** his mind control does not run out. It ends when he is killed, stunned **or pinned**. One victim at a time. So the answer is firepower on him, not waiting. Vanilla abilities 106-108, 230 HP | one `psyon.elite` or `psyon.praetorian` at `CommanderGuard` or `Defender`; one per crew, never the commander |
| **Andronx** | `andron/default/alpha`, armour `xo_andronx`, body `andron_tier2_large`, black and teal | **code `andronx`:** while he is conscious, alien machines within 10 tiles aim better (+15). When he dies or is stunned (EMP counts), every alien machine on the map loses its next turn. 260 HP, Mass LMG | the vanilla `andron.alpha` entries (the stand-in row closes); elsewhere one `andron.elite` or `drone.cyberdrone_heavy` |
| **Scuttler** | `servitor/default/elite`, armour `xo_scuttler`, body `servitor`, rust and yellow | data: fast, 45 HP, short Ion gun; **bursts on death: EMP in radius 2**, no other damage. Shoot it before it reaches your machines | the vanilla `servitor.elite` entries; elsewhere `servitor.servitor_heavy` one for one |
| **Brood Mother** | vanilla `reaper/default/alpha`, patched; our pale texture | data [?]: when she dies, three Broodlings (`biter` body, 30 HP, melee) leave the body. Kill her at range or with fire. Fallback: no spawn, two Broodlings stand beside her as replacement units | `reaper.alpha` and `reaper.reaper` entries; her brood counts in her damage per turn for the band |
| **Dark carriers** | vanilla elites and praetorians, loadout variants `^xo_dark_rifle`, `^xo_dark_lmg` | data | loadout only |
- Switches: `psion: false` leaves a strong vanilla psion; `andronx: false` leaves a tough Andron.
- **Announced (rule 9):** the victim's name plate shows who holds him; the Scuttler's burst radius is in its Xenopedia text and the study; the Mother's brood is told by her autopsy and by her look.
- **Gundrone trap again:** each new rank ships actor, armour and default loadout together, and the stand-in rows for `andron.alpha` and `servitor.elite` get `until` = 4 in the same change, or `xo_crews.py write` stops.
- **Where they stand:** Psion Master: Psyon Battleship, UOO bridge, both endgame parts, terror 7 Psyon. Andronx: Wraith Battleship, UOO bridge, endgame part 1. Scuttlers: wherever a crew has Servitors or light drones and the player can have droids. Brood Mother: Sebillian Battleship, terror 6-7 Sebillian, endgame part 2.
- **The last fight:** the Eternal Archon has 500 HP and regenerates 150 [V]. Against 24 seats with AntiMatter he would fall in one turn. Target: he survives two full turns of fire from six soldiers with AntiMatter MK3; the table agent derives the HP. His guard gets one Psion Master and one Praetor in place of two praetorians.
- **Spawner entries** (`spawner1-7`) are scripted teleporters: never touched. The reinforcement files hold one elite each: loadout swap to Dark carriers only.

## F. Firepower band
- **Crews of this slice** (list in A) may rise **0 % to +35 %** in damage per turn against slice 4; all others keep their bands. Head counts stay as scaled.
- **Gate (as amended in slice 4):** median crew rise >= squad rise minus 10 points, and never above the squad's rise. `xo_crews.py power _xo_next _xo_slice4` prints both.
- **Reference squad for the measure:** 24 seats, AntiMatter **MK1** rifles and LMGs, four Devastators, two Droid MK3. MK3 and MK4 guns are the player's reward for the endless stretch and are not in the measure, except for the two endgame files, which are measured against an MK3 squad.
- If the crews cannot reach the gate with Dark guns and the new units, lower AntiMatter MK1, not the heads.
- Expected: more soldiers lost per Battleship than per Cruiser, and a Battleship crew that dies faster than a Cruiser crew did. That is the wanted feel.

## G. Droids, Ares, aircraft
| | HP | Damage per turn vs a MARS | Handling gain | Body |
|---|---|---|---|---|
| Droid MK3 | 160 | 1.0 x | more TU: two LMG bursts every turn | `andron_tier3`, new paint |
| Droid MK4 | 200 | 1.2 x | repairs itself each turn (`Auto Heal` [?] scout 6) | `andron_tier2_large` in droid paint; fallback `andron_tier3` |
- Both stay species `mechanical`, rank `xo_droid`, one GC actor, new ST actors `xo_droid_mk3`, `xo_droid_mk4`, plates as children of `xo_droid` without their own ArmorID [V `slice-4-handoff/code.md`]. MK4's other body needs its own armour item so Looks can swap the key.
- Costs rise at least as fast as the HP (MK2 is $160,000). Wreck projects as in slice 4.
- **Ares:** the two mounts of D. No new hull in this slice.
- **Aircraft:** three builds of D. `xo_singularity_harness` unlocks one unused late module (first choice `engine_tier4`, else `reactor_plasma`), after scout 10 has shown that it fits the H4 airframes' power (27 / 27 / 30 [V slice 4]).
- **They bring:** one more escort in `data/strategy/mission_definitions/ufo/*battleship*_escorts.json` if the file exists [?]; otherwise nothing changes in the air.

## H. Soldiers
- **Eternal serum** (`xo_genome_eternal`): one serum, `xo_serum_eternal_flesh`, site Chest: regain 6 HP at the start of each own turn while conscious; drawback -10 % maximum HP. Cost: one `corpse_eternal`. Needs a small addition to the `mutations` module (a turn-start effect) [?]. Mind protection is not repeated: Closed Mind already gives it [V `slice-4-handoff/code.md`].
- **Augments** (`xo_augments`, first to be cut): three implants in `mutations.json` with a new field `track: augment`; a soldier has mutations **or** augments. Servo Legs +6 TU, Steel Spine +15 Strength, Targeting Eye +8 Accuracy. Shared drawback: EMP stuns him. Cost: Andron Elite wrecks.
- No new medals, no active abilities.

## I. Endgame crews and the full-ladder pass
1. Rebuild the crew files of section A with rows in `balance/enemies.csv` (`slice` 5, `replaces` filled).
2. **Full-ladder pass** (data only, numbers only, no ids):
   - one table, phase by phase (slices 1 to 5): squad damage per turn, median crew damage per turn, both rises;
   - every phase inside its band, no phase where the squad's rise is more than 10 points ahead;
   - every MK step in `weapons.csv` at most x1.25 and with a named handling gain;
   - every unlimited reward has a price; every research row a real reward;
   - `xo_crews.py early` unchanged for January to June.
   The table goes into `docs/design/slice-5-handoff/tables.md`; changes to shipped numbers are listed there one by one.

## J. Work packages
**Hand-off board first:** `docs/design/slice-5-handoff/` with `README.md` and one file per owner (`tables.md`, `tree.md`, `weapons.md`, `enemies.md`, `armour.md`, `items.md`, `code.md`, `art-units.md`, `art-armour.md`, `art-icons.md`). Agents cannot message each other; every brief names the board. Only the C# engineer edits `src/`, `modules.json`, `looks.json`, `mutations.json`.

**Scouts first, in parallel (facts the design stands on)**
1. Spawn points, fewest of the variants: Battleship interiors, terror 6-7 maps, UOO data raid and bridge, both endgame maps. Which of `CommanderGuard`, `Defender`, `General`, `Level2_*` exist.
2. Timeline: day phase 5 starts, first Battleship, what the Endless War spawns, what Operation Endgame needs; seats of both teleporters.
3. `xo_crews.py table _xo_next "battleship|endgame|uoo|tier_[67]"`: what slices 1-4 already do to these files; where `corpse_eternal` really first drops (Battleship commander or bridge).
4. Code: is any behaviour tied to the ranks `alpha`, `elite`, `general` (AI, UI, loot)? Does the AI use `MindControl` on any actor that has the ability?
5. `EnvironmentEffect`: can a death trigger carry the actor-spawn handler; who controls the spawned unit; what a Symbiote does when it stands in a crew.
6. Servitor: its weapon, what `Auto Heal` does and to whom; does `empDamage` in an explosion hit only `EMPVulnerable` units.
7. Mind control: where its duration lives, `EndMindcontrol`, and how to read "suppressed" (C# engineer, with the Praetor hooks).
8. Ammo: how the droid and MARS LMGs carry a large magazine; can a hand weapon work with no clip item.
9. Armour: how the shipped Buzzard builds in its jetpack; automed on a child of Colossus; exosuit paperdoll and portrait layers for three children.
10. Aircraft: which late modules nothing grants, their power and slot use against the H4 airframes; the Battleship escort file.
11. Art: texture and material names of `servitor`, `alpha`, `biter`, `andron_tier2_large`, `psyon_powerarmour_purple`; playback of `andron_tier2_large` with the two-hand LMG set.

**May start before slice 4 is frozen** (they write nothing into `mods/_xo_next/` or `balance/`)
| WP | Agent | Owns until the freeze | Needs |
|---|---|---|---|
| P1 Scouts 1-11 | scout swarm, C# engineer for 7 | reports on the board | — |
| P2 Table drafts | mod-builder | `docs/design/slice-5-handoff/tables/*.csv` (rows for weapons, armour, enemies, tree changes of B), checked with the tools on a scratch copy of `balance/` | scouts 1, 3 |
| P3 Unit textures | art-builder (unit artist) | `art/xo_slice5_units/`: Psion Master, Andronx, Scuttler, Brood Mother, Broodling, Droid MK3 and MK4 paint; reference against result sheets | scout 11 |
| P4 Outfits | art-builder (outfit artist) | `art/xo_slice5_armour/`: Devastator, Sentinel, Warder, Paragon | scout 9 |
| P5 Icons | art-builder (icon artist) | `art/xo_slice5_icons/`: 37 guns by kitbash from the vanilla peers, clips, corpses, serums, portraits | P2 names |

**After the freeze**
| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 1 Tables in | mod-builder | `balance/*.csv`, `tools/xo_gen.py` rows | P2 | — |
| 2 Weapons | mod-builder | Plasma MK3, AntiMatter, Dark guns, vehicle mounts | 1 | yes |
| 3 Enemies data | mod-builder | four actors with armour, loadouts, corpses; `data/common/template_producers/**` through `xo_crews.py` | 1, scouts 1, 3-6 | yes |
| 4 Armour | mod-builder | four suits, `kit_layouts.json` entries reported for the engineer | 1, scout 9 | yes |
| 5 Items | mod-builder | Droid MK3-4 with guns, aircraft builds, mind shield MK2, serum and augment items | 1, scouts 8, 10 | yes |
| 6 Code | mod-engineer | `src/**`, `modules.json` (`psion`, `andronx`), `looks.json`, `mutations.json`, `NOTES.md` | 3, 4, 5 ids on the board | — |
| 7 Art install | art-builder | `texture/**`, bundles | P3-P5, 2-5 | yes |
| 8 Research | mod-builder | `balance/tech_tree.csv` changes of B, `xo_tree.py gen --slice 5`, Xenopedia | 2-5 | — |
| 9 Full-ladder pass | mod-engineer | section I table, number changes | 2, 3 | — |
| 10 Review, freeze | mod-reviewer, main | findings; README, catalog, test list lines, frozen copy `mods/_xo_slice5` | all | — |

## K. Risks and cut order
- **Three code hooks on mind control and turn order with no play test.** Each has a switch and a plain-data fallback; none stores anything in the save if the engineer keeps to History keys.
- **Spawn on death is a new combination** [?]. The fallback (Broodlings as crew units) costs nothing.
- **The band is the only guard against an endgame that is too hard or too soft.** It is one number in the tool; the final test list asks the user for exactly this.
- **Art volume:** 37 guns, 4 suits, 7 unit textures. Icons by kitbash; in the hand AntiMatter uses the vanilla plasma models until backlog item 8.
- A row placed in Harvester crews (Dark carrier) changes a slice 4 file: the band check against `_xo_slice4` must still pass.
- **Cut first:** (1) augments, (2) brood spawn (the Mother stays a re-skinned Alpha), (3) harness aircraft module, (4) Droid MK4's large body, (5) Warder (Sentinel leads straight to Paragon), (6) `andronx` code, (7) AntiMatter MK4's recharge (clip x3 instead). **Never cut:** the day-274 rule, AntiMatter MK1-3, Dark guns, Plasma MK3, Devastator, Psion Master, the endgame crews, the full-ladder pass.

## In-game check (lines for `docs/final-test-list.md`, after slice 9)
1. Research list around days 250 to 300 stays near 15 entries; AntiMatter opens only after a Dark gun is recovered.
2. AntiMatter MK1 to MK4: each step is felt (weight, shots per turn, MK4 never reloads).
3. Psion Master on a Battleship: the controlled soldier comes back the moment the Master is pinned, stunned or dead.
4. Andronx: when he falls, alien machines skip their next turn. Scuttler: its death takes health off a droid (or an alien machine) next to it and hurts no soldier.
5. Brood Mother: Broodlings appear when she dies; the results screen still opens.
6. Droid MK4 has the large body and repairs itself; Sentinel jumps without a jetpack module; Paragon heals.
7. Operation Endgame on Normal: is the last fight hard and fair with a full AntiMatter squad?

## Decisions I made for you
1. Slice 5 runs from the first Harvester loot (day 274) to Operation Endgame; nothing of it opens earlier.
2. Six research rows get later gates or cost no lab time, so the list is no longer at day 250 than without this slice.
3. Plasma MK3 covers the guns vanilla has, not eight classes.
4. AntiMatter ignores armour and is weaker than Sonic against light targets; all three late branches keep a job.
5. AntiMatter MK4 is the gun that never reloads, and each one costs a singularity core.
6. The aliens' answer to AntiMatter is their own Dark guns; these are also what you must capture to research it.
7. Psion Master, Andronx and Scuttler use bodies vanilla already animates, in our colours; two of them fill ranks vanilla lists but never built.
8. The Psion Master holds a soldier until he is pinned, stunned or dead.
9. The brood is a Reaper Alpha that leaves Broodlings behind; no new species.
10. Sentinel, Warder and Paragon are jump suits on the exosuit body; nobody flies.
11. Droid MK4 takes the large Andron body and repairs itself.
12. The Eternal serum gives regeneration, because mind protection already exists.
13. Augments exclude mutations and are the first thing cut.
14. The final boss gets more health so that he lasts two turns against the new guns.
15. Battleship, late terror, UOO and endgame crews may hit up to 35 % harder than in slice 4, never ahead of your own rise.
16. Art and table drafts start now, outside the mod folder; everything else waits for the slice 4 freeze.

## Questions only you can answer
None. Everything above follows from what you have already said.
