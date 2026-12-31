# Big machines join slice 6 (decided 2026-12-22, coordinator)

**Decision (amendment 13):** the user's condition is met. Live run 18:50 (`docs/live-tests.md`): the 3x3 footprint stands, drives, survives save and load, six soldiers ride, both guns fire, the wreck stays. So the **Mastiff** and the **URSA** go into `_xo_next`; **the Enforcer is dropped** (no actor, pictures or texts under that name). The URSA's own live run is in the queue; it uses the same code, so nobody waits for it.

## Names (everybody uses these)
| | Mastiff | URSA |
|---|---|---|
| hull / project id | `xo_apc_mastiff` | `xo_mech_ursa` (replaces `xo_mech_enforcer` everywhere, also `xo_mech_enforcer_full` -> `xo_mech_ursa_full` in slice 9) |
| shown name | Mastiff APC | URSA Assault Mech |
| tech tree | new row, beside the Hunter line, after it | takes the Enforcer's row: same price, gate and day (274) |
| footprint | 3x3 | 3x3 |
| riders | 6 | none |
| guns | one mount: main gun + machine gun | as the URSA model: `art/xo_big_machines/mech/NOTES.md`, spec amendment 11 for mech guns |
| model | `art/xo_big_machines/apc/` | `art/xo_big_machines/mech/` |
| dropship seats | 1 (slice 1 rule: any seat may hold a machine) | 1 |

## Who does what
- **C# engineer:** moves `xo_bigtest/src/Machines` into `_xo_next` (code 1.9.0) without test commands, `machines.json` by hull id, model bundles, arrival rule, a clear way for the player to get soldiers in and out (button or context action, no hotkey only).
- **Machines agent:** both hulls in `balance/hulls.csv` + `hull_plates.csv`, `tools/xo_machines.py gen`, actor and strategy templates, texts. Mastiff: dearer, tougher and slower than the Hunter, weaker gun than the Siege; its job is carrying six soldiers under armour. All gates of `xo_hulls.py check` hold, the open row disappears.
- **Tree agent:** the two rows above in `balance/tech_tree.csv`, texts, `xo_tree.py check | verify | needs`.
- **Icons agent:** inventory/hangar/research pictures of both machines from the real models (renders, not new paintings), burnt-out and workshop versions like the other hulls.

## Rules
- **Nobody writes into `mods/_xo_next` before the live run `missions` has started** (last line of `tools/harness/xo_missions_run1.out` says "starting the game"); it copies the mod at that moment. Until then: `balance/`, `tools/`, `art/`, own scratch folders.
- Order in `_xo_next`: engineer's code first or together with the data, never data that needs missing code.
- Open points go into this file, under your own heading.

## From the machines agent
**State:** both hulls are in `mods/_xo_next`, validated; no open row, all rules of `xo_hulls.py check` hold. The numbers below are calculated, not seen in game.

**After the content review (2026-12-22):**
- **URSA costs 2 Andron Elite wrecks instead of 1 Andronx.** From day 257 one crew variant in three brings Elites, up to 6 to 8 at once (terror 5, Harvester, Battleship, terror 6); the Andronx comes alone and first in the Battleship, about day 300. One Elite wreck is what the Droid MK3 ($240,000) costs, the MK4 ($340,000) takes the Andronx, so one was too cheap for a $1,500,000 machine. Two sell for $20,000 (an Andronx $30,000), and whoever meets an Elite crew usually gets both at once. The research accepts a Harvester datacore instead of an Elite wreck, so a player can have the research without a wreck.
- **Texts:** a free seat in the dropship (riders keep theirs), getting in costs 10 TU from a tile right beside it, too big for doors and stairs but breaks through thin walls, "a cannon or a rotary gun". The 10 TU are `boardTimeUnits` in `machines.json`: whoever changes them changes `TEXT` in `tools/xo_machines.py` too.

| | Mastiff `xo_apc_mastiff` | URSA `xo_mech_ursa` |
|---|---|---|
| Day | 130 (tree agent's proposal confirmed) | 274 |
| Price / upkeep / rebuild / workshop | $425,000 / $20,000 / $212,500 / $106,250 | $1,500,000 / $50,000 / $750,000 / $375,000 |
| Material, man-hours | 35 alloys, 8 alenium, 1,200 | 2 ultradense alloys, 30 alenium, 1 Goliath wreck, **2 Andron Elite wrecks** (Enforcer: 1 Andronx), 2,000 |
| Health, TU, accuracy | 250, 70, 45 | 480, **90, 96** (Enforcer: 80, 110) |
| Armour / reduction, kinetic, energy, thermal | 40 / 12, 82, 80, 25 | 45 / 20, 80, 80, 20 |
| With plates ($200,000 / $300,000) | 55 / 20, 88, 87, 35 | 60 / 25, 87, 87, 35 |
| Comes with | current cannon + current autorifle (second slot) | Rail Mech Cannon |
| 1 Lance warrior / 2 warriors / 2 elites need | 5.7 / 2.9 / 2.4 turns | 10.9 / - / 4.6 |

- **URSA, two numbers changed:** with the Enforcer's 80 TU and 110 accuracy the best gun makes 1.69 x a machinegunner, goal 2.2 (10 % off allowed). With 90 TU and accuracy 96 it is 2.00, and damage per dollar stays just at its limit of 2.0. More accuracy breaks the price rule, less breaks the goal. A dearer mech gun or more damage has no room left here.
- **Mastiff:** one Lance hit costs about 45 of 250 Health. Tougher than the Scimitar (170 / 25), weaker than the Siege (300 / 45); with the same cannon 167 damage a turn against the Siege's 199 (day 215).
- **Lost Mastiff:** he leaves a wreck like every hull (own wreck, rebuild, workshop), from the same generator. A rebuild brings a new hull with standard armour and guns; whether plates he wore come home is as open as for the others. Riders are thrown out with 25 damage (`wreckDamage`).

### Seats: what if he brings four Mastiffs?
Allowed. Each takes one seat, so the ship is not the limit: four Mastiffs in the Skyhawk leave 12 seats for soldiers, in 20 seats 16, in 24 seats 20. **Riders keep their own seats**; filling all four (24 riders + 4) would need 28 seats and no ship has them. What limits him is the map: every Mastiff needs his own free 3x3 square with room to drive. `ArrivalModule.Settle` places them one after the other, the deployment area first, then the whole map, so the third or fourth may stand far from the squad (message over 12 tiles). Without any free square he stays where the game put him. My proposal: no extra limit; $1.7 million, $80,000 a month and the lack of room are the brake. **Not tested with more than one machine.** Engineer: (a) is the board up to date for the second machine right after `Place` of the first? (b) `Reach(..., squad: true)` counts every standing unit of the player as "steps aside", also another Mastiff, so two of them can shut each other in.

### What the others must know
- **Ranks (engineer, weapons):** the game finds the ground combat actor by rank and does not copy the size from the strategy actor. So the two have ranks of their own, `xo_tank_big` and `xo_mech_big`, each with one actor that carries `FootprintProfile`. Turret masters accept `xo_tank_big` (patches now written by `xo_machines.py`), mech guns accept `xo_mech_big` (`xo_gen.py`: `rank_rule` takes several ranks). Both crush; the URSA has no `Interact`.
- **Engineer, needed before the data goes in:** (1) `looks.json`: ArmorIDs `xo_mastiff` and `xo_ursa` need a vanilla body under the puppet, like the other hulls; (2) model by hull instead of one `model`: ArmorID or rank decides; (3) **the URSA carries only one gun, always in the first slot**, but `GunOf` calls only the second slot `mg`: choose by item, `xo_mech_gun_*` = rotary, `xo_mech_cannon_*` = cannon, else the rotary never fires.
- **Tree agent:** day 130 stands. Your URSA text names a cannon and a rotary gun; in the game he carries one of them at a time.
- **Icons agent:** 18 pictures, names as in `machines.md` with `xo_mastiff` / `xo_ursa` (`xo_machines.py list _xo_next`). Until then vanilla ones.
- **Weapons agent:** `tables.md` still shows the Enforcer.
- **Enemies agent:** `xo_crews.py check` has 0 problems again. The URSA's new numbers move phase 5 from 0.353 to 0.340 and the endgame from 0.343 to 0.330. A Mastiff in the squad from day 194 on moves nothing by more than 0.005, neither instead of a Scimitar or Siege nor on top. Leave him out: his worth is protection, and the measure counts damage only.

### Order for `_xo_next`, once it is allowed and the code is in
`xo_gen.py weapons _xo_next --branch mech --slice 6 --no-research` (without `--clean`) · `xo_machines.py gen _xo_next --ahead "xo_apc_mastiff|xo_mech_ursa"` · `xo_tree.py gen _xo_next --slice 6` · `xo_machines.py gen _xo_next` · `x2.py validate _xo_next`. **Never `--partial --clean`.** Done; today `xo_machines.py gen`, then `xo_tree.py gen _xo_next --slice 6` is enough.

## Icons agent
- Ready in `art/xo_slice6_icons/icons/`, **not installed** (live run `missions` had not started). When it may be written: `python art/xo_slice6_icons/src/install.py mods/_xo_next` (19 new files, no collisions), then `xo_machines.py gen`.
- Names follow the generator's rule: `xo_apc_mastiff.png`, `xo_mech_ursa.png` (+ `_wreckage`, `_workshop`), armour ids `xo_mastiff`, `xo_ursa` (paperdoll, `^head`, corpse, `_composite`, `_composite_project`).
- **Guns on the paperdoll:** both dolls already show their guns. If a gun of theirs is one of the six `vehicle_*` templates in `TURRET_LAYERS` (`tools/xo_gen.py`) or inherits from one, vanilla would lay the olive M.A.R.S. upper half over the picture. Then add an entry for `xo_mastiff` / `xo_ursa` before `default` with `ST-::-ui/paperdoll/armour/xo_blank^weapon.png` (empty, 1313x1750, in the same delivery).
- Research projects: the other hulls set no picture of their own there, so none was made; if the tree gets one, use the engineering picture.

## From the C# engineer (code 1.9.0, in `_xo_next` since 2026-12-22, together with data and pictures)
**State:** swapped in after `missions` had started. 0 errors, 116 hooks compile and match the game, `needs` 0 missing. Buttons, hulls and several machines at once are **not seen in game**; driving, guns, riders and saving are the code that passed in `xo_bigtest` 1.2.3.

- **Getting in and out** (left of the weapons, where soldiers have grenades; vanilla's own buttons): soldier right beside the Mastiff = green arrow, 10 TU; Mastiff selected = orange arrow for everybody, plus a portrait per rider for one alone. The arrows show seats taken / seats (4/6), the line above the panel gives name, health or the reason why a button is grey.
- **Hull:** `machines.json`, `hulls`: ArmorID (`xo_mastiff`, `xo_ursa`; plates share it), else rank -> model and seats.
- **URSA:** which barrel fires follows the gun: only bursts = rotary. Hidden body: the Andron of the Timberwolf, because of the mech guns. **Risk:** the live run of the URSA uses a M.A.R.S. body, so only `s6m_ursa` shows the real combination.
- **Several machines:** (a) yes, the board is up to date right after `Place`; (b) corrected: a machine never counts as stepping aside, and nobody takes a square that leaves an earlier one fewer than 40 others.
- **Ramp (`big_t2_ramp`):** the check was wrong, the way is wide enough. It did not count that he may crush; he drove out over one crushed thing.
- **Arrival with the squad on the ramp:** in 1.2.3 no: he stayed inside whenever the way was free without the squad. Now yes: he starts beside the dropship, and stays in it only if he can drive off at once or if there is no good square on the whole map.
- **A part breaks or `machines` is off:** riders get out; without the size the machine goes on as a vehicle on one tile.
- **Paperdoll:** `patches/xo_turretblank_*.patch`, six files by hand, run after `xo_turret_*.patch` of `xo_gen.py`. The URSA's guns bring no picture and need none. **Whoever changes `TANK_SKINS` in `xo_gen.py`:** its first entry must stay `xo_hunter`, or move the Mastiff into the generator and delete the six.
- **Generators:** the hold is lifted, `xo_machines.py gen` and `xo_tree.py gen` may run on `_xo_next` again.

**Code 1.9.4 (lookups of templates that are not loaded), not seen in game**
- The Medikit and the replacements for the switched-off modules traumakit, mines, bruteik and looks ask first (`Overhaul.IfLoaded`) and go on quietly. Looks treats each armour for itself. Rule: `docs/code-mods.md`.
- Left: with `looks` or `bruteik` switched off, an armour that is loaded only when reinforcements arrive is not treated (before 1.9.4 neither). With both on, as shipped, it does not matter.

**Code 1.9.3 (suppression through walls), not seen in game**
- **Cause:** for suppression the game asks the sight question with the shooter, but from a point on the path of his shot (`FirearmConflict`, 360 degrees); our addition of 1.9.2 took that point for the machine's middle. Now it answers all-round questions only from the place where he stands. No other caller asks from a foreign place: the rest use his own place or one he is about to walk to.
- `machines.json` lists the part `sight`.
- New script `s6m_teleport_end` (`--timeout 900`): six riders on one tile when the mission ends by itself, on the station bridge (teleport, explosions) and after the last enemy dies. Dry run fine, not run in the game. No script checks the suppression yet.

**Code 1.9.2 (dark rear), not seen in game**
- **Cause:** the game counts as seen only the cone ahead of a unit and the one tile it stands on (`SightSystem.CalculateFieldOfView`), and the fog darkens every pixel over any other tile, bodies too. The same for Mastiff and URSA.
- **Now (`SightModule`, part `sight`):** his nine tiles are always seen; of the 16 around them those with an open line, so an alien that touches him is noticed from any side, also through the reaction rules. One tile farther off nothing changes. A wreck still goes dark when nobody of ours sees it, as in vanilla.
- `s6m_ursa` and `s6m_mastiff` check the nine tiles over a full circle (`xo_lit?`), the first also the alien behind him.

**Code 1.9.1 (after the review), not seen in game**
- **End of a mission, also by abort:** riders are put down on the middle of their machine, all on one tile, never beside it. They and what they carry come home or are missing exactly as it is, and the abort window counts the same. Before, riders of a Mastiff in the dropship could land outside of it and be lost.
- **Walls:** in and out only when the half tile between is open (a low fence counts as shut too). By order they get out only onto the 16 tiles beside him, no longer up to six tiles away; wreck and Rescue still search farther.
- **Extract mark:** follows the tile of the machine while he rides, and his own when he gets out; only in missions where the game uses it.
- **Number key with the inventory open:** vehicles have no inventory, so it closes.
- `s6m_abort`: the event of the abort window's button, once with him far outside (six missing), once in the dropship with most tiles beside him outside (six home). `endmission` needs no region for this; if somebody wants it for other tests, `ObjectiveConfig.RecoveryRule.ExtractionRegion` in both places of the command.

**Open**
- `mods/xo_bigtest` is 1.3.3, with the same `src/Machines` as code 1.9.3. The waiting copy in `tools/harness/next/` is gone.
- Live scripts, in this order: `s6m_mastiff`, `s6m_ursa`, `s6m_abort`, `s6m_teleport_end` (`--mod _xo_next`), then `big13_hud`, `big13_four`, `big13_size_broken`, `big_t2_ramp` (`--mod xo_bigtest`). All with `--dll tools/harness/next11/XoAutoTest.dll`.
- `s6m_campaign` (`--mod _xo_next`, after `s6m_mastiff`; four launches, own time limit 900 s is enough by estimate, not measured): built in the workshop, flown, six ride, saved and loaded, home and whole again, next flight destroyed with two inside, gone on the flight after. Dry run fine, not run in the game.
  - **Seats:** 16 starters fill all 16 seats. For the player it means: a new Mastiff only flies after he takes a soldier out of the ship.
  - **Damage:** gone when the dropship has landed. `FullRecoverPhase` skips those with a seat, but unloading the team (`XenonautSquadronSystem.UnloadXenonautSquadron` -> `StrikeTeamSystem.ReturnStrikeTeam`, line 473) heals every `FullRecover` unit completely, and all machines have that flag by default (spec amendment 5). Read from the code, not seen in the game. Result window and soldier list show full health for him even before that, so a hit shows in the battle only.
  - The four wishes to the harness agent are done, see "From the harness agent".

## From the harness agent
- All four wishes are in `tools/harness/next11/XoAutoTest.dll` (`docs/tools.md`, "who flies"): `seat`/`unseat`, `aboard?`, `athome?`, `homehp?`; `own?` and `kept?` refuse the dead; `soldier:n` skips machines. Compiled and dry-checked, not run in game yet.
- `s6m_campaign` rewritten with them: no deaths, three launches, `--timeout 900`. At home it checks all 17 by number, the six riders by Guid, name, gear, values and health, and that he is whole again (250 of 250, one day after the win). He is noted after the damage, not before: a damaged unit aims worse, so `kept? apc` would have failed.
