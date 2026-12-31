# Slice 3 build spec — "Escalation" (2026-12-21)

> **Coordinator amendments (binding, they win over the text below)**
> 1. **`grenade_proximity` does not work as it is:** its trigger counts every entity in the area, friends and the mine itself included, so it goes off on landing [V code, found in slice 1]. `xo_alenium_charges` gets it only with a code fix (arm at end of turn, enemies only, ignore itself); otherwise another reward.
> 2. **Harridan:** waits for the user's answer (question 1). The Looks module is built either way, for the Fox look.
> 3. **Mutations** keep their drawbacks (default; the user may overrule, question 2).
> 4. Built in `mods/_xo_next/` on top of slice 2. `mods/_xo_slice2/` is the frozen install-ready slice 2: never edit it. Shipped-template rule 12 counts from slice 2 on.
> 5. Look at rendered images before a vanilla leftover is placed, as with the Brute.

Same format as `docs/design/slice-2-spec.md`. Built in the staging copy `mods/_xo_next/`. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** `reference/decompiled` · **[?]** not verified · **[GAME]** only play can prove it.
Nothing was run in game and I wrote no project files; simulations used a scratch copy of `balance/`.

## A. The phase
- **Start:** first Observer, day 145. **End:** first Cruiser, day 241 [V `docs/design/tech-tree.md`].
- **What the player meets** [V dates and crew files]: terror tier 0–1 from day 130; Observers (all four factions) from 145; Sebillian and Wraith officers from 145; Abductors (two floors, `Level2_*` targets) from 194.
- **New for the player:** MAG and Pulse MK1–2 (MK3 at the end), proximity mines, stun gas, gas filter, trauma kit, Buzzard and Direwolf, mutations v1, a real MARS weapon and armour ladder.
- **Parity (rule 8):**
  | Player gets | Aliens answer |
  |---|---|
  | MAG / Pulse | new alien Matergy and Wave guns on warriors; alien snipers (vanilla guns no crew uses) |
  | heavier automatic fire | Andron Shield-bearer: shield, and Androns cannot be suppressed [V: no `Suppressable` flag] |
  | 20–24 seats | Psyon Caller: teleports in a held-back part of the crew |
  | many tanks | Wave guns built against machines (EMP field if MARS is `EMPVulnerable` [?], else armour penetration) |
- **Balance targets, as results:**
  - Expected damage per turn against 20 armour at 15 tiles: MAG MK1 ≥ 1.10 × Division MK3, Pulse MK1 ≥ 1.10 × laser MK3. `xo_gen.py firefight-table` is the check.
  - Suppression per turn stays at the vanilla peer's maximum.
  - Crew totals per mission and difficulty stay exactly as slice 2 scaled them. The damage a crew can deal per turn may rise by at most 15%.

## B. Unused, finished vanilla content found (use before new art)
Nothing outside Xenopedia, deprecated or test files references these [V scan of all templates and data]. Both GC and ST templates exist for each.
| Vanilla item | Use in slice 3 |
|---|---|
| `alien_magnetic_sniper`, `alien_plasma_sniper`, `alien_magnetic_shotgun`, `alien_plasma_shotgun` | alien marksmen and close-assault loadouts |
| `alien_shield_energy` | Shield-bearer |
| `grenade_proximity` (damage 50, range 4.5, trigger radius 2) | reward of `xo_alenium_charges` |
| `grenade_stungas` | reward of `xo_stun_gas` |
| `module_rebreather` ("immune to environmental gas") | the **gas filter**, reward of `xo_toxin_samples` |
| `mind_shield` | reward of `xo_caller_study` |
| `vehicle_lmg_laser`, `vehicle_lmg_gauss`, `vehicle_smokelauncher`, `vehicle_rangefinder_advanced` (and `vehicle_lmg_plasma`, `vehicle_rocket_fusion` for slice 4–5) | MARS ladder, section F |
| jetpack attachments `tactical^jetpack`, `warden^jetpack`, `guardian^jetpack`, `stealthsuit^jetpack`, with male and female `*_jetpack` prefabs | Buzzard |
| prefab `psyon/default/psyon_jumpsuit_purple` (no armour uses it) | Caller look |
| sounds `death^harridan`, `injury^harridan`, `death^praetor`, `injury^praetor` | Harridan, slice 4 Praetor |
- Every item above gets the slice-2 prefab check (diff against a sibling the game uses) before it is placed.
- Not usable: `sebillian_sword` (melee swing, same risk as the melee Brute); `brute_praetorian` (no GC armour).

## C. Items (exact ids)
- **Weapons:** `xo_mag_<class>_mk{1,2,3}` and `xo_pulse_<class>_mk{1,2,3}`, 8 classes each, plus `<id>_clip`.
  - Generated from the `branches.csv` rows (MAG 50;57;65, Pulse 46;53;61 [V]).
  - Looks: MAG uses the vanilla gauss prefabs, Pulse the laser prefabs; own model for the two rifles only.
  - Cores per the csv: 0 / 4 / 6.
- **Alien guns** (the tree tokens fix the names [V]):
  - ST `item/weapon/alien_matergy_weapon`, recovered from GC `alien_matergy_{rifle,lmg}` (Parent `alien_magnetic_*`).
  - ST `item/weapon/alien_wave_weapon`, recovered from GC `alien_wave_{rifle,pistol}` (Parent `alien_plasma_*`).
  - Their damage sits between the parent tier and the next.
- **Corpses** (tree tokens): `corpse_xo_andron_warrior`, `corpse_xo_shieldbearer`, `corpse_xo_wraith_stalker`, `captured_xo_psyon_caller`; optional `corpse_xo_harridan`, `captured_xo_harridan`.
- **Armour:**
  | Id | Look | Role |
  |---|---|---|
  | `item/armour/human/xenonaut/xo_buzzard` | ArmorID `warden`, ships with the jetpack attachment | jump scout: HP 12, light kit |
  | `item/armour/human/xenonaut/xo_direwolf` | ArmorID `guardian` | line armour: HP 24, medium kit |
  - Numbers go into `balance/armour.csv` against their peers.
  - Whether vanilla already unlocks jetpacks for Warden is [?] (S3).
- **Homes for parked items:**
  | Item | Home |
  |---|---|
  | trauma kit | new `item/weapon/xo_trauma_kit` (Parent: vanilla medikit, one use, stops bleeding), built in engineering |
  | gas filter | `module_rebreather` |
  | alenium charges | `grenade_proximity` |
  | attachments | the vanilla armour-attachment system (jetpack, extra armour); weapon attachments have no slot in the engine [?] and go to the backlog |
  | hardpoints | slice 3, cut first |
  | escort doctrine | slice 4 |
  | Fox look | Looks module, section E |
  | Division minigun and cannon models | art package 11 |
- **Price check:** no reward here is unlimited stock. Trauma kit, mine, stun gas, filter and mind shield are engineering builds with a cash price and time.
  - `xo_stun_gas` is `stock:` in the csv today; change it to a build.
  - `xo_alloy_fabrication` (+30 alloys) and `xo_alien_reactor` (+20 alenium) are one-off grants, fine.

## D. Enemies (they replace, never add)
| Enemy | Body (vanilla prefab in use today) | Mechanic | Replaces |
|---|---|---|---|
| **Wraith Stalker** | `wraith_warrior` | existing `CloakingField` ($t 94) retuned: active from its turn start, big Defence bonus, lost on any damage [V code: triggers MyTurnStart / AnyTurnEnd / AnyDamage; targets Accuracy / Defence / Recoil]. Answer: area damage strips it. Wave pistol | 1 `wraith.warrior@General` per file |
| **Andron Shield-bearer** | `andron_tier2` | `alien_shield_energy` + Matergy rifle; unsuppressable like all Androns [V] | 1 `andron.warrior` or `andron.soldier@General` |
| **Psyon Caller** | `psyon_jumpsuit_purple` (unused look) | **code:** every third alien turn while conscious and not suppressed, 2 units of the held-back reserve appear within 4 tiles of it, at most twice. The turn before, the Caller does nothing but channel (rule 9: announced). Kill or pin it and the reserve never comes | 1 `psyon.officer@General`; the reserve is 4 `psyon.warrior` or `secton.warrior@General` taken out of the same crew |
| **Harridan** (optional, question 1) | Psyon heavy prefab + our model, section E | first alien sniper: `alien_magnetic_sniper`, later plasma | 2 `psyon.warrior@General` |
- Vanilla cloak is a Defence bonus, not invisibility [V code]. Real invisibility needs a sight hook on a hot path and is not planned.
- **New templates per enemy:** GC actor under a rank already in `ranks.json` (Stalker `wraith/default/guard`, Shield-bearer `andron/default/guard`, Caller `psyon/default/engineer`, Harridan `psyon/default/sniper` [V enum]); armour GC+ST; loadout; corpse.
- **Crews** (`balance/enemies.csv`): `ufos/crew_observer^{wraith,psyon}`, `ufos/crew_abductor^{wraith,psyon}`, `terror/crew_terror^tier_{0,1}^{wraith,psyon}`. All named entries exist in those files [V].
- The Sebillian line gets no new unit in slice 3: Brute and Chieftain rows are extended to `crew_observer^sebillian` and `crew_abductor^sebillian` under the same replace rule.
- Only `General`, `Defender` and `Patroller` targets are used; never `Level2_*` (Abductor upper floor), until S2 has checked the region sizes on the maps these missions really load.
- Caller code reuses `ReinforcementsSystem.SpawnCombatant` with our own allotment, as the Harridan test does [V our code]. No map spawn regions are needed.

## E. New bodies: the shipping route
**Recommendation, said plainly: it is still a swap.** The vanilla prefab is instantiated and our meshes are bound to its live skeleton.
- A prefab of our own T-poses, because vanilla weapon animation sets are keyed to the clip objects of vanilla's controller (backlog 5).
- The alternative (own prefab plus a controller graft at spawn) also needs code, plus stubs for about ten scripts and FinalIK data. It is harder to prove statically.
- **What changes against the test mod:** new module `src/Looks/`, driven by data, not by a console command.
  1. The unit wears armour `item/armour/xo_harridan` with its **own ArmorID `xo_harridan`** (appended to `armor_identifiers`, as done for the Chieftain). Corpse and portrait art are keyed by ArmorID, so they are ours [V `chieftain-look.md`].
  2. Postfix on `ActorPrototypeKey.ResolveKeyToAsset` [V code]: ArmorIDs listed in `assembly/common/looks.json` resolve to their base vanilla prefab (`psyon_armour_heavy_purple`).
  3. Postfix on `PrototypeGameObjectSystem.ProduceGameObjectAndHandlePooling` [V code]: bind the skin, hide vanilla renderers, hold the scale. The trigger is the entity's ArmorID, so it does not depend on how the unit spawned.
  4. Prefix on `ReturnGameObjectToPool` [V code: pools are per prefab]: undo the swap, or a later Psyon officer could get a Harridan body.
- **Tactical saves:** GameObjects are not saved; step 3 runs whenever one is produced. That it also runs after a load is [?] from the code, and [GAME].
- **Fox look:** the same module in `material` mode (hazmat-green textures on the `tactical` prefab).
- **Proof without the game:** a Unity playback test in `unity/X2ModKit` that compiles the same `SkinBinder.cs`:
  - instantiate the vanilla prefab from the game bundles, bind, play every clip of the rifle, pistol and sniper sets and the deaths;
  - assert 0 missing bones, rigid parts constant in bone space (explicit LBS), feet at most 5 cm under the floor;
  - then release and assert the vanilla renderers are back.
- **Still [GAME]:** fog of war, weapon size, corpse on the ground, reload of a mid-mission save.
- Flight is not in slice 3. The `Flying` flag exists [V], but the Psyon prefab has no known flight clips [?]. The Harridan walks and snipes; flying is a slice 4 spike.

## F. Tanks (the Armada rule starts here)
- **Today** [V]: MARS (research `vehicle_mars`), armour tiers 2–4, cannon / SMG / rockets in laser, gauss and plasma, alenium rockets.
- **Added from unused vanilla templates, new engineering projects only:**
  - `xo_vehicle_lmg_laser` (after `weapon_lasers`) and `xo_vehicle_lmg_gauss` (after `weapon_gauss`): the suppression turret.
  - `xo_vehicle_smokelauncher` (after `xo_field_webbing`): a secondary that covers the infantry.
  - `xo_vehicle_rangefinder_advanced` (after `xo_ballistics_lab`).
- **Generated:** `xo_vehicle_cannon_mag`, `xo_vehicle_smg_mag` (`xo_vehicle_gun_mag`) and `xo_vehicle_smg_pulse` (`xo_vehicle_gun_pulse`), with the vanilla vehicle turrets as Parent.
- **Targets:**
  - The best gun of the phase on a MARS deals at most 1.5 × a Heavy gunner's damage per turn.
  - A kitted MARS costs at least ten recruits ($250,000 hull [V slice-1 spec] plus gun and plates). No cap.
  - A crew with 4 Wave carriers can disable one MARS per turn at 12 tiles.
- Vehicles get no skills and no mutations.
- An all-tank drop stays legal: 20 seats of MARS is about $5 million and cannot enter the Abductor's upper floor [?] (S2).

## G. Mutations v1 (no new screen)
- **Flow:**
  1. `xo_gene_therapy`, then a genome project per species.
  2. Engineering builds a serum item `item/xo_serum_<id>`: 2 corpses of that species + $40,000.
  3. The player puts it in a soldier's kit in the Armory.
  4. A vanilla simple dialog (as for skills) asks "Inject? Site, effect, drawback" with Yes / No.
  5. On Yes the item is consumed, `xo.mut.<site>` is stored in History, stat deltas are baked like skills (never while a mission is open), and HP drops to 50% so the vanilla infirmary time is the surgery downtime.
- One mutation per site. The third and later ones cost −5 Bravery each (rejection).
- **Six mutations** (names from the tree rows):
  | Genome | Mutation | Site | Effect | Drawback |
  |---|---|---|---|---|
  | Secton | Dense Nerves | Brain | Reflexes +8 | Bravery −5 |
  | Secton | Regeneration | Chest | Regenerate 5 HP per turn (ability 118) | Strength −5 |
  | Sebillian | Thick Skin | Skin | kinetic resistance +15 | Reflexes −4 |
  | Sebillian | Second Heart | Chest | HP +15 | TU −5 |
  | Wraith | Night Eyes | Eyes | vision +3 | Accuracy −5 |
  | Wraith | Blurred Outline | Skin | Defence +10 | HP −10 |
- Resistance, vision, Defence and the ability go into the soldier's GC template in the existing `CreateCombatantBasedOnStrategyCombatantData` postfix (the Quick Pin route [V our code]). They are not baked, so the end-of-mission copy cannot double them.
- **Target:** each mutation is worth about one rank skill net; a full four-site soldier is roughly two ranks ahead.

## H. Research
- With today's table and slice 3 loaded, the open-project mean is 12.3 on day 150 and 15.0 on day 190; worst run 22 [V sim, 60 runs].
- With the gates below: **8.3 on day 150, at most 11.6 up to day 240**; worst run 17; nothing unreachable.
- **Gates** (science additions unless noted):
  - `xo_trauma_kit` + `xo_armour_jackal`
  - `xo_ballistics_lab` + `xo_division_tech_ultimate`
  - `xo_terror_afteraction` + `xo_ballistics_lab`
  - `xo_stun_gas` + `xo_armour_fox`
  - `xo_flame_tech` + `xo_alenium_charges`
  - `xo_rocket_alenium` + `xo_flame_tech`
  - `xo_gene_therapy`: expert = any alien officer interrogation
  - the three genomes + `xo_gene_therapy`
  - `xo_hardpoint_airframes` and `xo_alien_reactor` + `xo_alloy_fabrication`
  - `xo_pulse_tech` + `xo_laser_tech_ultimate`
  - `xo_mag_tech`: `xo_division_tech_ultimate` in place of `_advanced`
  - `xo_armour_buzzard` + `xo_shieldbearer_study`
  - `xo_armour_direwolf` + `xo_armour_buzzard`
  - `xo_vehicle_gun_pulse` + `xo_vehicle_gun_mag`
  - `xo_control_hub` + `xo_dis_andron_warrior`
- **Instant (points 0):** the four enemy studies.
- **Rewards that must exist before `gen`:** every `planned:` grant of a kept row becomes a real id from sections C, F and G. Rows whose reward is cut move to slice 4 in the csv: flame, rockets, stun gas advanced, droids, control hub.

## I. Work packages
Scouts first, in parallel:
- S1: can `xo_crews.py` replace an entry (lower the scaled count), and how did slice 2 do it?
- S2: maps and region sizes for Observer, Abductor and terror tier 0–1, including the upper floor.
- S3: where vanilla unlocks jetpack and rebreather; is MARS `EMPVulnerable`; `empDamage` on weapons.
- S4: prefab checks: Andron with a shield, `psyon_jumpsuit_purple`, the unused alien guns, vehicle LMG turrets.
- S5: does `xo_gen` generate vehicle weapons and a second branch look?

| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 1 Tables | mod-builder | `balance/*.csv` | scouts | — |
| 2 Weapons | mod-builder | generated `xo_mag_*`, `xo_pulse_*`, `xo_vehicle_*`, alien Matergy and Wave guns, clips | 1 | with 3–6 |
| 3 Enemies data | mod-builder | actors, armours, loadouts, corpses of section D; `data/common/template_producers/**` through `xo_crews.py` | 1, S1, S2, S4 | yes |
| 4 Items and tanks | mod-builder | `xo_trauma_kit`, serum items, engineering projects of sections B, C, F | 1, S3 | yes |
| 5 Armour | mod-builder | `xo_buzzard`, `xo_direwolf`, `kit_layouts.json` | 1, S3 | yes |
| 6 Looks module | mod-engineer | `src/Looks/**`, `looks.json`, `src/Overhaul.cs`, csproj, `NOTES.md` | — | yes |
| 7 Caller | mod-engineer | `src/Enemies/Caller*.cs` | 6 (Overhaul.cs), 3 | — |
| 8 Mutations | mod-engineer | `src/Mutations/**`, `mutations.json` | 7 | — |
| 9 Research | mod-builder | `projects/research/xo_*`, Xenopedia (`xo_tree.py gen --slice 3`) | 2–5 | — |
| 10 Harridan and Fox art, playback proof | art-engineer | `art/xo_enemies/harridan/**`, `unity/X2ModKit/**`, `assetbundle/**` | 6 (shared `SkinBinder.cs`) | yes |
| 11 Icons, rifle models, minigun and cannon models | art-builder | `texture/**`, `art/xo_weapons_*/**` | 1 | yes |
| 12 Review, then finish | mod-reviewer, main | findings; README, catalog, `SLICES` in `xo_crews.py` | all | — |

## J. Risks and cut order
- **Frozen at campaign start:** new items, projects and aircraft reach a running campaign through CatchUp [V code per NOTES]. Crew patches are read live [?]. The csv gate changes touch slice-3 rows only, which no save has yet.
- The Caller's units come from the crew total. If the Caller dies early the mission is easier than slice 2; that is intended.
- Whether an Andron can hold a shield depends on its prefab's animation family (S4). Fallback: the Sebillian `^shield` loadout, which vanilla ships.
- The retuned cloak may make the Stalker unhittable for a squad without explosives [GAME balance].
- 48 generated weapons reuse few looks; MAG beside vanilla gauss may read as a duplicate [GAME].
- The baked Regeneration ability on a soldier is the first granted ability [GAME]. Fallback: HP +10.
- **Cut first:** (1) droids and control hub, (2) flamers and rocket ladder, (3) hardpoints, (4) minigun and cannon models, (5) Harridan, (6) Pulse MK3 and MAG MK3, (7) Direwolf. **Never cut:** the replace rule, the research gates, MAG and Pulse MK1, Stalker, Shield-bearer, the tank projects, mutations with at least the four stat traits.

## In-game check (when the user plays)
1. Day 145+: an Observer crew has the same head count as before, with one Stalker or Shield-bearer in it.
2. A Caller channels for a turn; if it lives, two aliens appear next to it.
3. A serum in a soldier's kit brings up the Inject dialog; afterwards the soldier is in the infirmary and the stat has changed.
4. Engineering lists the MARS laser LMG and the smoke launcher.

## Decisions I made for you
1. Slice 3 runs from day 145 to day 241 (first Cruiser).
2. MAG and Pulse ship in 8 classes, generated; own 3D models for the two rifles only.
3. Aliens get two new gun families (Matergy, Wave) as retuned children of vanilla guns, and the unused vanilla alien snipers and shotguns enter crews.
4. All three planned enemies use vanilla bodies; the Caller takes an unused Psyon look.
5. "Cloaked" means very hard to hit until damaged, not invisible.
6. The Caller's reinforcements are part of the crew total, held back.
7. The Sebillian line gets no new enemy; Brute and Chieftain move up into Observers and Abductors.
8. The shipping route for new bodies is the swap, made data-driven and pool-safe, with its own ArmorID so corpses and portraits are ours.
9. The Harridan is offered in slice 3 as a walking sniper; flight waits for slice 4.
10. The Fox look uses the same Looks module, not a prefab copy.
11. Mutations are serum items plus a Yes / No dialog; surgery time is the vanilla infirmary through an HP drop.
12. Six mutations on four sites; Regeneration is the only ability.
13. The gas filter is vanilla's rebreather, alenium charges are vanilla's proximity mine, the mind shield is vanilla's; no new art for them.
14. Weapon attachments are not built (no engine slot found); armour attachments take their place.
15. Buzzard is a Warden-look armour with the vanilla jetpack; Direwolf uses the Guardian look.
16. Tanks: four new MARS items from unused vanilla templates plus MAG and Pulse guns; no cap, and the price is the limit.
17. Droids, flamers and the rocket ladder are first to slip to slice 4, with their research rows.
18. The Abductor's upper floor gets no new enemies until the maps are checked.
19. Trauma kit, mines, stun gas, filter and mind shield are built for money; none is unlimited stock.
20. Real ballistics are not in this spec; they stay a spike.

## Questions only you can answer
1. The Harridan in real missions would still be a runtime swap (vanilla Psyon body with our model bound on top), now automatic and tied to data. You said the swap is for tests only "for now". May it ship that way in slice 3, or should the Harridan wait until a full prefab route exists?
2. Mutations: should drawbacks be permanent and visible as specified, or do you want pure upgrades with only cost and infirmary time?

## Scout results (they win over the text above)
- **Spawn points inside the UFOs [V]** (each holds one unit; fewest of the three interiors): Observer Commander 4, Defender 11, Noncombatant 17, Patroller 16; Abductor Commander 11, Defender 6, Noncombatant 3, Patroller 9, Level2_Defender 9, Level2_Noncombatant 7, Level2_Patroller 9. Neither has General or CommanderGuard. General units fall back to any free alien point.
- The terror maps' spawn points were not found in the extracted data; vanilla terror crews use General only, so ours do too.
- **Abductor levels:** three heights (0, 1.5, 3.0), linked only by teleporters. Neither data nor code restricts vehicles there, so a 1-tile MARS should reach every level if the landing tile is free [GAME].
- **EMP [V]:** MARS, cyberdrones, servitors, sentry guns and all Androns are `EMPVulnerable`; the weapon component `EMPDamage` adds to HP damage on them and ignores every resistance. Vanilla users: electroshock pistol 40, rifle 50, grenade 45, stun gun 22, baton 30. Wave guns therefore use `EMPDamage`.
- **MARS LMG laser and gauss** fit the primary slot; **smoke launcher and advanced rangefinder** (+20 Accuracy) the secondary slot. All have GC, ST, ammo and icons; nothing in vanilla grants them.
- **Rebreather, mind shield, stun gas grenade:** complete in vanilla, granted by nothing. The rebreather gives gas resistance 100 and stun gas does `gas` damage, so it should block it [GAME].
- **Jetpack [V]:** unlocked by engineering `armour_module_jetpack` ($250,000, 20 alloys, 20 alenium, after alien electronics). `warden^jetpack` checks ArmorID `warden`, so Buzzard can wear it as it is.
- **Medikit [V code]:** reusable, no use counter; the consume flag is hard-coded in `MedikitAbility.cs:46`. **Decision:** the trauma kit is not one-use. It is small and light, quick to use, stops bleeding and heals little; the medikit keeps its place for real healing.
- **Tank durability (coordinator decision, replaces "4 Wave carriers disable a MARS"):** two vanilla plasma rifles kill a MARS on all but the best plating, too weak for the Armada rule. Target at 12 tiles: a MARS with the plating of its phase survives one full turn of 4 ordinary plasma warriors, and falls to about 3 Wave carriers. The Wave EMP stays: it is the aliens' answer to tanks.
- **MAG and Pulse as built:** damage is solved per class against the 1.10 target, each MK adds only damage, penetration and clip. MAG = heavy armour, Pulse = light armour and poor shots, vanilla gauss = suppression. Tables: `balance/README.md`.
- **Shield-bearer = Brute** with pistol and own shield (`item/weapon/xo_brute_shield`): only the Brute body has real shield clips (sheet `art/xo_slice3_check/renders/2_shield.png`). The Andron appears without a shield, as a Matergy LMG gunner.
- **Alien guns:** magnetic sniper and plasma shotgun need animation set `rifle`. No sniper or shotgun on Sectons; no plasma shotgun on Sebillians.
- **MARS parts** need `Hands` fixes (LMGs `MainHand`, smoke launcher inherits `OffHand`), a Prototype for the advanced rangefinder and the right recovered ammo for the laser LMG.
- **Purple Psyon jumpsuit and Warden jetpack bodies:** fine to use.
- **Looks trigger (decision):** armours of ours that keep a vanilla body are matched by armour template path, so ArmorID, corpses, portraits and attachments stay vanilla. ArmorID matching stays available for creature bodies.
- **Mutations, corrections [V code]:** Defence and resistances are copied back to the soldier after a mission, so bake them once; only vision and abilities go into the spawn postfix. 50 % HP does not count as wounded: use 45 %.
- **Suppression** resets at `TurnBegin/End`; read "pinned" at `TurnBegin/Begin`.
- **Module switches:** `assembly/common/modules.json`; `catchup` and `bigsquads` refuse to be switched off.
