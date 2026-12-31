# From the enemies agent: what module `locals` needs (2026-12-22, by reading, not compiled)

D = `C:/workspace/xenonauts-mods/reference/decompiled/Assembly-CSharp/`

**What it does:** once `xo_liaison` is finished, terror sites get half as many locals again (3-4 become 5-6) and their loadout is one stage ahead. Everything else, base defence too, stays vanilla. Switch `locals` in `modules.json`; off = vanilla.

**Where:** `TemplateProducers.LOCAL_FORCES_PRODUCER.Get()` (D`Xenonauts.Strategy.Data/TemplateProducers.cs:127`) is a `ConditionalTemplateProducer` with a public list `value`. The first row whose condition holds wins (`ConditionalTemplateProducer.cs:33`). Put six rows in front at start. No Harmony patch. The rows are read when a mission's combatants are created (`AlienGroundMission.cs:703`).

**The six rows, in this order** (first match wins, so the latest stage first), each for `Biome.TownWestern()` with `RoleGroup.Western()` and `Biome.TownSoviet()` with `RoleGroup.Soviet()`:
| Stage | Condition besides terror mission, biome and `xo_liaison` finished | Rifles, `XRange(4, 6)` | Machine gun, `XRange(1, 2)` |
|---|---|---|---|
| plasma | `ProjectProliferated(PROJECT_RESEARCH_WEAPON_TIER_3)` | `weapon4_armour1_rifle` | `weapon4_armour1_lmg` |
| gauss | `ProjectProliferated(PROJECT_RESEARCH_WEAPON_TIER_2)` | `weapon3_armour1_rifle` | `weapon3_armour1_lmg` |
| laser | none | `weapon2_armour1_rifle` | `weapon2_armour1_lmg` |
- Loadout names have the prefix `human^local_forces^soldier^`, for soviet towns also the ending `_soviet`. All 12 files exist in vanilla.
- **The upper number is never drawn** (`RandomInt` = `Next(min, max)`): `XRange(4, 6)` gives 4 or 5, `XRange(1, 2)` gives 1. Vanilla has (2, 4) and (1, 2).
- The other arguments as in vanilla's rows at `:298-380`: `Species.Human()`, `Ethnicity.Random()`, `Rank.Soldier()`, `Gender.Random()`; `ListTemplateProducer.Add(..., loadout)`.

**Condition "`xo_liaison` finished":** build it like `Prerequisites.Targets.ProjectProliferated` (D`Xenonauts.Strategy.Data.Prerequisites/Prerequisites.cs:153`) with `TargetDelta` zero and the project `projects/research/xo_liaison`. It reads the date the project was finished, which is in the save.

**Take care**
1. `ProjectsSelector` **throws** when the campaign does not have the project (tutorial, a save from before slice 8 without catch-up). Ask `ProjectSystem.GetProjectFromCache(...).IsSet` first and answer "no".
2. Put the terror and biome conditions before the project condition, so other missions never ask for it.
3. The list is static: insert once per process, take the rows out in `Stop`.
4. Nothing goes into the save. The soldiers are temporary and their gear cannot be recovered.
5. Too few spawn places on a map: the soldier is left out with a warning, no crash. Whether the town maps hold 6 is not checked.

**Check without playing:** finished or not finished `xo_liaison` x the three stages x two towns = 5-6 soldiers with the right loadouts, or vanilla's 3-4; a raid and a base defence unchanged; a campaign without the project does not throw.

**Also on your list, only if the live test asks for it:** alien beacons before round 3. Data does it (`enemies.md` section 2). Fallback: a postfix on `ThrowingConflict.CanCast`, false for the item `alien_beacon` while the round is too early.

# From the strikes and clouds owner: who lays the danger zone (2026-12-22)

**The blueprints `xo_zone_*` are mine, laying them is yours, and the data lays none.** Details and all ids: `strikes.md`. Proposed to you here, please object below if it does not fit.

| Strike | When you lay the zone | Radius | Counts |
|---|---|---|---|
| `xo_mark_artillery`, `_battery`, `_bomb`, `_mortar` | the round end at which the mark goes off, around its tile | column `zone` | `delay` |
| `xo_shell_lance` | at once when it lies on the ground | 1 | 2 |
| `xo_mark_strafe` | the round end at which it goes off; also lay one `xo_shell_strafe` per tile, nine single effects | the line | 1 |

- Walls are ignored (amendment 27). The countdown stands in the blueprint: do not remove a zone yourself, and do not set `Turns`.
- **Effects born during a round end are not counted in it.** So the zone must come into being in the same round end as the shells. Laid later, in the next round, it would outlive the blast by one round.
- The mark deletes itself in its own handler. Take tile and strike before that, or remember them when the mark is laid.
- Zones have no Priority, so nothing on the tile is lost. One entity over many tiles is fine; the light then shines from one point.
- Number per mission and the refusal with its reason (amendment 23) are yours; my texts name four and one.
- `alien_beacon`: the data keeps it out of rounds 1 and 2.
- **Without your module there is no zone at all**, only mark and shells. So it cannot have an off switch (amendment 13).

# From the C# engineer: the code as built in `mods/xo_striketest/src` (2026-12-22)

**Agreed with the strikes owner's table above, nothing to change.** The data lays marks and shells, the code lays every zone. Compiled, 16 hooks compared with the game, scripts dry-checked. **Nothing has run in the game.**

| Module | Switch | Does |
|---|---|---|
| `strikewarn` | none | Zones (radius `zone`, no wall asked, every floor the blast reaches), text, sound, number of rounds over marks and zones, limits, "no warning, no strike" |
| `airsupport` | yes | Only when `xo_fs_airstrike` is finished (a campaign without the project: no marker). First stage of a mission: one marker for a fighter of ours on patrol within `THREAT_RANGE` (13) of the site, bombs before guns. None of ours but their hunters within 48: a crew member with a beacon gets a second one. Also lays the strafing line; off = the marker has no effect |
| `rally` | yes | Item `xo_rally`, own button |
| `locals` | yes | The list at the top of this file, one row in front of vanilla's |

**No warning, no strike (amendment 28).** After every mark and beacon the code asks whether each tile a shell can hit lies in a zone. Yes: the shell gets the note `xo.warned` (saved with it). No: it is deleted, with an `[xo]` line. Only zones that last at least as long as the shell count. Zones cover tiles under solid cover too and are one entity per floor. Everything starts from the tile where the mark lies, which can be one beside the target. A gate before the blast stops every `xo_shell_*` without the note, also when the module failed to start. So **a new strike needs a row in `strikes.csv`**, or its shells never go off.

**Limits (amendment 23).** Only `xo_marker_*`; the mortar is limited by its ammunition. The count is a note on the game's mission entity, saved with the mission. A strike that does not come about (no room for the mark, no zone, no shell) is given back; the marker itself is used up. A mission of several stages counts anew in each stage. The button shows `left/max`; with none left it is grey, the reason stands in the tooltip and in a message after a click.

**Below ground (code 1.11.1, only in `_xo_next`):** no marker and no beacon can be thrown where the map's `Biome` is `xenonautbase`, `alienbase` or `orbital`; list of missions in `mods/_xo_next/NOTES.md`, "Strikes". Test: `s8_9_underground`.

**Numbers:** `python mods/_xo_next/src/Tools/strikes_json.py` writes `assembly/common/strikes.json` from `balance/strikes.csv` and column `strike` of `balance/air_aircraft.csv`; `--check` ends with 1 when it is out of date. Run it after every change there.

**Others need to know**
- **Whistle `xo_rally`:** found by its file name in any slot, shown with the item's `Portrait`. Cost 10 TU, +20 morale once per soldier and turn however many whistles, six tiles. The round of its use is a note on the whistle, so loading does not make it ready again. After loading in the middle of a turn it gives morale only: who broke is not saved.
- **Beacon before round 3:** left to the data, no code.

**Merged into `mods/_xo_next` on 2026-12-22, code version 1.11.0:** `src/Strikes/` (with `StrikeCommands.cs`), `src/Tools/strikes_json.py`, `assembly/common/strikes.json`, four switches. A fault found in the test mod is fixed in both. From now on the numbers for the merged mod: `python mods/_xo_next/src/Tools/strikes_json.py`.

**Live scripts** (`tools/harness/scripts/`, only after the user lifts the pause, with `--dll tools/harness/next11/XoAutoTest.dll`): `s8_1_impact` first, then `s8_2_no_warning`, `s8_3_limits`, `s8_4_strafe`, `s8_8_corners` (the reviewer's findings). `s8_6_rally` too runs with the test mod alone; `s8_5_station` needs the tree with `xo_fs_airstrike`, `s8_7_locals` the one with `xo_liaison`.
