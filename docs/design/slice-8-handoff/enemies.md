# Slice 8: enemy side (WP 4) and local forces (WP 5), DRAFT

Owner: enemies agent. State 2026-12-22: plan accepted (spec amendments 8-11, 25, 26), crew rows tried in a scratch copy, **nothing in a mod, nothing tried in game**. Crew counts are Soldier difficulty, from `_xo_next`. Paths D, V as in `scouts.md`.

## 1. The rule: a soldier sees the marked tiles for one whole turn of his own
Checked against the round order in the code (`scouts.md` 7):
| | Round N | End of N | Round N+1 | End of N+1 |
|---|---|---|---|---|
| normal mission: we, locals, aliens | officer throws | tiles marked | **our whole turn**, then theirs | impact |
| base defence: aliens, locals, we | officer throws, then our turn | tiles marked | theirs, then **our whole turn** | impact |
- **It holds by timing.** Alien grenades have `DisableReactionFire` (V`masters/item/grenade.json`), so no beacon flies in our turn.
- **Decided (amendment 9):** no ranging step. The beacon's blast (radius 1, chance 100) puts the incoming blueprint on all five tiles at once, with countdown 2 at round end. Impact is the same round end; the exact tiles show from the throw on.
- **Priority of the incoming blueprint must be above 105.** An effect of equal or higher priority takes a tile away from the older one (D`Xenonauts.GroundCombat.Abilities/ExplosionDamage.cs:371-383`). Smoke has 100, poison 105. With a lower number one smoke grenade would cover the mark and cancel the lance.
- **Not proven:** that the mark is drawn on a tile outside the soldiers' view (fog, night, behind the man). If it is not, the rule is broken for a man standing beside the tile. Scout 5 or the first live test must answer this **before** beacons ship.
- The rule is about seeing. A stunned or panicked man sees the tiles and cannot leave.

## 2. No throw in rounds 1 and 2: data can do it
**The beacon arms itself.** Every link read in code; the combination is new, so it needs one live test.
1. An entity with `EnvironmentEffect`, `EnvironmentEffectState` and `GameLogic: EnvironmentEffect` gets every round event wherever it is, also in a belt (D`Xenonauts.GroundCombat.Systems/EnvironmentEffectsSystem.cs`, `DelegateEventToEffect`; the archetype asks for no tile, `GroundCombatArchetypes.cs:142`).
2. The item starts with its throw ability at `ImportanceScale` **0**. The AI ignores such abilities in all three searches (D`Xenonauts.GroundCombat.AI.Layers/AttackLayer.cs:111`, `GroundCombatEntityExtensions.cs:574`).
3. A countdown (`$t` 124, `Countdown` 2, round end, `IsModifiedByMissionTimersCampaignSetting` false) with the handler "add component" (`$t` 123) puts `GCAbilityDefinitions` with `ImportanceScale` 1 on the item. The abilities are rebuilt on every add (D`Xenonauts.GroundCombat/GCAbilitySystem.cs:29`).
4. So he can throw from round 3 on. It fires again each round end, which changes nothing. Vanilla uses handler 123 on the zombie actor, never on an item.
- Not an empty ability list at the start: the item bar takes the first ability of a grenade (`GCUsablesItemFragment.cs:219`) and would fail on a mind-controlled officer.
- What does not work: the item's `extra_operation_prerequisite` (only our item bar reads it) and TU modifiers (no condition field).
- **Fallback, code:** a postfix on `ThrowingConflict.CanCast`, false for `alien_beacon` before round 3.
- **The AI throws only if the blast is worth something:** worth = targets x `AIWorth` x radius rounded x chance (`ExplosionDamage.cs:218`). A radius of 0.5 or less rounds to 0 and the marker is never thrown. Hence radius 1; start with `AIWorth` 100 and tune live.
- Range: vanilla grenades reach 7 tiles. I take 10 for the beacon.

## 3. Who carries a beacon
**One unit everywhere: the field officer.** In every crew below, one soldier, warrior or elite of the line becomes a field officer; ordinary officers and leaders never carry a beacon. Heads unchanged. *Decided (amendment 25): the player has one face to learn, and Sebillian and Wraith crews of terror 0 get their beacon too.*
| Beacons | Crews (first day), always Psyon, Sebillian and Wraith |
|---|---|
| one | terror 0 (130), terror 1 (145), Observer (145), Abductor (194), terror 3 and 4 (207), abduction 4 (215) |
| two | Cruiser (241), terror 5 (257), Harvester (274), Battleship (300), terror 6 (328), terror 7 (386) |
- None: Mantid crews, bases (no sky above), UOO sites, endgame, and Scout, Destroyer, abduction 2 (files in use before day 130; a file does not know the date). Same number on every difficulty.
- He keeps the gun of the man he replaces, with one exception: the second one in the Sebillian Harvester gets a Mass LMG for a fusion gun, because only one Mass elite stands outside that ship. No crew's damage per turn moves by more than 10 %.

**How the player tells him apart**
- **The name alone is not enough.** In code I found an enemy's name only in the panel of a unit we control and in a debug label. So the body must do it.
| Means | Cost | Needs |
|---|---|---|
| own unit "Psyon / Sebillian / Wraith Field Officer" | 3 actor files, rank folder `alpha` (free in all three species, no code tied to it) | data |
| the vanilla **officer's body** among warriors: Psyon purple instead of red, Sebillian and Wraith only gain a helmet over the warrior (same armour picture) | none, `ArmorID` of the armour | data |
| **10-15 % taller** | one line per armour in `looks.json`, no texture | module `looks`; without it the first two stay |
| violet markings, the colour of the lance | one texture per species | `looks` + unit painter, list in `art-units.md` |
- **Decided (amendment 25): all four.** The vanilla Psyon officer is already purple, so violet alone does not mark him; the painter has a note.
- Not an officer's rank: a Psyon officer has mind control, and that would be a second new threat. The field officer is a warrior with the officer's body. His corpse and his captive are the officer's, so research evidence comes as before.
- An unused vanilla body (`psyon_jumpsuit_purple`, Sebillian `large_heavy`, `large_light`) would be free too, but no vanilla unit wears them: untested, not recommended.
- **Files:** 3 actors, 6 armour items `xo_field_officer_<species>` and `…_late`, each a battle and a strategy file (officer's body; armour points of the warrior or the elite, which today differ only for Psyon: 20 and 30), 9 loadouts `<species>^default^alpha^xo_beacon_{wave,fusion,mass}`.

## 4. Alien clouds
**One species, one cloud**, so the player learns it by the face. One carrier per crew, at `General`, grenade slot.
| Species | Cloud | Why |
|---|---|---|
| Sebillian | `alien_grenade_acid` | they already carry poison |
| Psyon | `alien_grenade_blood` | nerve. By suppression, as `clouds.csv` has it: a damage block's `morale` is never applied (`scouts.md` 4) |
| Wraith | `alien_grenade_smoke` (dense smoke) | they close in behind it |
- **First day is 194, not 170:** no crew file with these species starts between 170 and 193, and the older files would bring clouds before day 170.
- Crews: Abductor, terror 3 and 4, abduction 4 (a warrior); Cruiser, terror 5-7, Harvester, Battleship (an elite). Bases, UOO, endgame: none in the first version.
- **Loadouts, 9 files:** warrior with Wave rifle, warrior with fusion gun, elite with Mass LMG, each for the three species: `xo_{acid,blood,smoke}_{wave,fusion,mass}`.
- In the Sebillian Cruiser, all Harvesters but the Psyon one, and the Psyon Battleship nobody is left at `General`: there a Defender or Patroller inside the ship carries it.
- The item needs `AIWorth` above 0, for dense smoke too, or it is never thrown. It flies 7 tiles: it blinds a sniper only when he is that close.
- The beacon officer and the cloud carrier are never the same unit.

## 5. Tool (`tools/xo_crews.py`): done
- New row kind `additive = one`: turns single units of an entry into another rank or loadout, after all other rows. Heads per gate and target stay.
- New checks: number of beacons and clouds per crew (at most as above; exactly as above from slice 8 on), never both on one unit.
- **Slices 1-7: all 139 patches of each of the seven mods byte-identical to before and to the files on disk; `check` unchanged.**
- Scratch run with stub items and actors: 87 rows (57 field officers, 30 cloud carriers), 0 problems, damage per turn of every crew within 10 % of today. Four fixtures fail as they must: three beacons, no beacon, a donor that is not there, a beacon in a base.
- The rows wait in `enemies_rows.csv` here. They go into `balance/enemies.csv` when slice 7 is frozen, not before: `xo_tree.py` reads that file without looking at the slice.

## 6. Local forces (`xo_liaison`)
Module `locals` (amendment 8), list for the engineer in `code.md`. Only terror sites change, and only once `xo_liaison` is finished.
| | Vanilla | With `xo_liaison` |
|---|---|---|
| soldiers | 2-3 rifles + 1 machine gun = 3-4 | 4-5 rifles + 1 machine gun = **5-6** |
| to begin with | ballistic | laser |
| 30 days after `weapon_gauss` | laser | gauss |
| 30 days after `weapon_plasmas` | gauss | plasma |
- All loadouts are vanilla files. Text for the project: their kills are theirs, no XP and no medal for us.

**Whistle `xo_rally` (built 2026-12-22 in `mods/xo_striketest`, validate 0 errors, never run in the game):** three files `xo_rally.json`: `groundcombat/item/weapon/`, `strategy/item/weapon/`, `strategy/projects/engineering/`. Not made by `tools/xo_fire.py`: edit by hand.
- Child of vanilla's `inventory_module` (like the Mind Shield): belt only, humans only, not with Colossus, one per soldier, 1x1 cell like a grenade, weight 2. No ability of its own; button and effect are module `rally`. Without the module it does nothing.
- Build: 2,000 dollars, 10 points, one piece, no material. **Gate missing on purpose:** the test mod has no tree. On the move to `_xo_next` add `ProjectPq` for `projects/research/xo_rally_doctrine`.
- Picture: stand-in `module_morale_tier1.png` in the item and the build; swap both for `ui/item/weapon/xo_rally.png` when the icon artist delivers.
- The texts repeat `TILES` 6, `COST` 10, `NERVE` 20 and the ranks of `RallyModule.cs`: change them together.

## 7. Open for the coordinator
- Nothing. The field officer is decided (amendment 25).

## 8. Needs from others
- WP 2: incoming blueprint for the lance, priority above 105, id. WP 3: grenade ids for the three clouds, `AIWorth` above 0.
- Scout 5: is an effect drawn outside our view and at night?
- Scout 3: do aliens and locals leave marked tiles? The hazard layer counts only effects with a movement trigger (`HazardLayer.cs:127-135`); a pure countdown is invisible to it.

## 9. Live tests, when the pause ends
1. Officer with a beacon in sight of us: no throw in rounds 1 and 2, a throw from round 3 on. Then with one save and load in round 2.
2. All five tiles visible in our turn, by day, at night, and with the soldier's back to them.
3. Smoke on a marked tile: mark and lance stay.
4. Each cloud thrown once.

## 10. Merge into `_xo_next` after the slice 7 freeze
Rehearsed on 2026-12-22 on a scratch copy of `_xo_next` plus the test mod's templates: `write` twice (second time 0 files), crews 0 problems, no crew beyond +-10 %, no new validator message. Not run in the game. Run from the repo root, in this order:
1. **Wait for two things:** `mods/_xo_slice7` exists, and the strikes owner has put the beacon and the three alien grenades into `_xo_next` (`python tools/xo_fire.py gen _xo_next`). Without them step 3 stops with `missing: ...` and writes nothing.
2. **`tools/xo_crews.py`, one line:** in `SLICES` replace `"_xo_next": 7` by `"_xo_slice7": 7, "_xo_next": 8`. `BASE[8]` and `BANDS[8]` are in already.
3. **Units, armour, loadouts, looks, textures:** `python tools/xo_officers.py write _xo_next`. 38 files: 3 actors, 12 armour files, 18 loadouts, 4 textures to `texture/groundcombat/actor/combatant/<species>/xo_field_officer/`, and 6 entries in the list `material` of `assembly/common/looks.json` (from `art/xo_slice8_officers/`). Nobody else may be editing `looks.json` at that moment.
4. **Rows:** `python tools/xo_officers.py rows`. 87 rows to the end of `balance/enemies.csv`; a second run refuses. After step 3, because the crew tool refuses rows without actor and loadout.
5. **Crews:** `python tools/xo_crews.py write _xo_next`, then `check _xo_next` (must say 0 problems) and `power _xo_next _xo_slice7`.
6. **Gates:** `python tools/xo_officers.py check _xo_next` (0 differ), `python tools/x2.py validate _xo_next` (0 errors).
7. **Tell the others:** the tree agent (the new rows give `alien_beacon` its first day), and the balance owner to run `xo_balance.py`.
8. **Whistle:** move the three `xo_rally.json` and its picture, add the gate (section 6).

- When a later change touches the Wave, fusion or Mass loadouts of the three species, repeat step 3 and 5.
- **Back out:** delete the rows with the ids `xo_field_officer` and `alien_cloud`, then step 5. Units without rows appear nowhere.
