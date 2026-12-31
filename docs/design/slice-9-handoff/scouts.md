# Slice 9: answers to the scout questions

One section per question, `## <number>`: answer in one line, evidence with file:line, what it means for the build. Append only your own sections.

## 4 Which ids of the frozen slices are missing in the merged mod?
**None today** (`_xo_next`, 2026-12-22, after slices 1 to 6; slices 7 and 8 join the check by themselves once they are frozen).
- `python tools/xo_ids.py [MOD] [-v]`, 2.5 s, exit 1 if something is missing. Checked ids: 114 research and 278 engineering projects, 1084 other templates, 20 values in lists of the game (ranks, aircraft types, armour and equipment identifiers), 818 pictures, 190 bundle assets, 30 saved notes of the DLL (`xo.*`, `xobig.*`), 110 ids inside notes (skills, tracks with their number, serums, medals, awards, Caller reserve).
- There are 0 localisation keys of ours (new content uses plain names) and 0 component types of our own; the tool finds them if somebody adds one.
- Proof that it bites: fixtures with each kind missing alone, run before every check, and once a copy of `_xo_next` with a renamed project, skill, rank and note: all four reported.
- **For the build:** what goes away on purpose needs a line with its reason in `REMOVED` in the tool (empty today). Row `xo_autopsy_swarm_queen` never shipped, so it needs none. After step H 4 keep slice 1 as `mods/_xo_slice1`; otherwise the tool compares `xo_overhaul` with itself and says that slice 1 is not kept.
- **Not covered:** a changed meaning behind the same id, and names in saves that come from vanilla files we only patch.

## 5 Which Workshop originals are subscribed, and what do they also touch?
**None is installed.** `C:/Steam/steamapps/workshop/content/538030/` is empty and `appworkshop_538030.acf` lists no item. So nothing has to be switched off now. The table is read from our archive `reference/workshop/`, for the case that one comes back.
| Original | Also touched by us | Leave on? |
|---|---|---|
| Stronger Soldier 3698390282 | all 9 of its files (`masters/actor/combatant/human/xenonauts/...`), its whole files under our patches | **no**, bonuses count twice |
| Absolute Shots 3710938180 | 13 of its 18 weapon files; the rest are melee weapons and the grenade master | **no**, old copies of whole abilities against our fire modes |
| Impactful Medals 3701142758 | no file, but the same 8 methods: `get_Modifiers` of every medal | **no**, both add their bonus |
| Aircraft Hardpoint 3731134005 | no file, but the 3 interceptors and the weapon master it changes are the parents of 8 aircraft of ours | **no**, our planes inherit its power and slots |
| Weapons, Aliens & Tech 3700922198 | nothing: only new files | **no**, though it would not break: 45 of our weapon names appear twice, with a second set of projects outside our balance |
| Combat Droids 3717526026 | nothing: only new files | **no**, same reason: a second droid line outside our balance |
| Better Loot 3699978983 | not in the archive, never read | no (dropped by the user) |
| Ballistics Overhaul 3796497576 | nothing: its 7 hooks (`Projectile.Create`, `ProjectileConflict.ComputeChanceToHit`, settings menu, `InputSystem.ProcessInput`) and ours share no method | **the only one that may stay on, if the user wants it** (user decision 1) |
- **Ballistics Overhaul, what is known:** all its methods and hooks fit game 7.29 (`xo_hookcheck.py`), though it was made for 7.27.4. It was never run together with ours. It writes no save data, so it can be taken out again (read from its code).
- **What it changes for us:** each bullet flies its own line and hits what stands there, so hit chance, near misses and with them suppression no longer follow our tables; every balance number of ours is measured without it. A unit counts as at most one tile wide, so the Mastiff and the URSA (three tiles) are hit only in the middle. Its kill cameras slow the game down, with a pause of 30 seconds between two by default.
- **Advice:** play the final test without it. Its switches (`openxcomballistics.config.json`, settings menu) allow view and kill cameras alone, with `Enabled` = false for the ballistics; that is the smaller risk.

## 2 May a new profile with `UFOType` Battleship carry the two Dreadnought weapons, without any other file?
**No: leave the Dreadnought out.** The body would work, but it needs at least three more files, the two weapons fail our own gate, and the player would see an ordinary Battleship. Read in code and simulated; nothing run in game. (`D/` = `reference/decompiled/Assembly-CSharp/`)
- **What would work [V code]:** everything that switches on the type takes "Battleship": crash map (`D/Xenonauts.Strategy.Data.Missions/CrashSiteMission.cs:75`, scored in `D/Xenonauts.GroundCombat/MapRequirements.cs:101`), crash site from the profile's own component (`D/Xenonauts.Strategy.Systems/AlienSquadronSystem.cs:89-103`), achievement count (`D/Xenonauts.AirCombat.Achievement/ACAchievementSystem.cs:36`, `D/Xenonauts.Strategy.Systems/StrategyAchievementSystem.cs:45`). A missing gun anchor on the prefab falls back to the hull's centre (`D/Xenonauts.AirCombat.Abilities/ACProjectileAbility.cs:255`). Saves: no special case found for a new profile, same pattern as our six escorts; not proven by a load.
- **Not without other files:** the crew comes from the producer, not from the profile (`D/Xenonauts.Strategy.Data/AircraftProducer.cs:28`; first entry of a wing = leader, `AlienSquadronProducer`). Least set: profile, one producer (three for all crew races), a mission definition, a patch of `template/strategy/timeline/endless_war_pool/endless_war.json`.
- **Every third Battleship** would be a chance, not a count: weights 2 : 1 in that file's draws of `ufo^ground_attack_battleship` (`D/Common.Util/OddmentTable.cs:168`). It would reach running campaigns, because the pool is created anew for every wave (`D/Strategy.Systems/EndlessWarSystem.cs:56`). Changing the existing definition instead would also hit phase 5, which uses it too.
- **The weapons are leftovers:** beam 15 damage, range 4, five shots a second; cannon 40, range 7. Neither has armour wear or penetration, so both do nothing to a Gemini with its 60 armour until the escorts have stripped it. The beam's "0.75 against armour" is read by no code. They also inherit roll modifier 1.0 where the Battleship's guns have 0.2, so evading does not help in the auto-resolve.
- **Simulated** (`xo_airsim`, day 360, our wing of five, 40 runs; win % / health lost %). Gate: three Geminis win at least 50 %.

| Leader | 3 Geminis | 4 | 5 | 3, one tier behind |
|---|---|---|---|---|
| Battleship today | 78 / 74 | 100 / 43 | 100 / 28 | 0 / 100 |
| both weapons as they are, 850 / 100 | **0 / 100** | 100 / 69 | 100 / 43 | 0 / 100 |
| both, roll modifier 0.2, 850 / 100 | **2 / 99** | 100 / 50 | 100 / 28 | 0 / 100 |
| Battleship's guns, 1100 health / 110 armour | 62 / 79 | 100 / 44 | 100 / 28 | 0 / 100 |

  Every other place tried for either weapon also gave three Geminis 0 %. The weak player already loses to today's Battleship, so there is no room below it.
- **Nobody could tell it apart:** type name, cover picture and crash site title all come from the type (`D/Xenonauts.Strategy.UI/AirUFOInfoElement.cs:141, 152`, `CrashSiteMission.cs:41`). A type of its own is missing in `data/common/enums/ufos.json` and has no map or cover.
- **For the build:** nothing to do, no `air.md`. The one version that passes (Battleship's guns, more health) plays like today's Battleship. If the endless stretch needs more bite, change the wing in `balance/air_wings.csv` instead.

## 1 Xenopedia: shape of an entry, link to the project, fixed at campaign start?
**The page names its project, the project knows nothing. Pages are fixed when a campaign starts, and CatchUp already adds ours to an old save. A picture must have the shape 750x876.** Read from code and data, not seen in game. D = `reference/decompiled/Assembly-CSharp/`, V = `reference/vanilla/template/common/`.
- **Shape:** `V xenopedia_entries/<name>.json`, parent `NL-::-masters/xenopedia_entry/xenopedia.json` or a child of it that adds stat boxes (weapon, armour, UFO, vehicle; filled by `ScribanContext`). Parts: `Name`, `Description`, `Portrait`, `Prerequisites`, `SortOrder` (default 100, vanilla's highest 150), `XenopediaParent` = one of 11 files in `categories/`. The master carries translations, so a page of ours needs an empty `LocalizableGUID`, or its text is replaced. A new page with the plain master needs nothing else.
- **Link:** `Prerequisites` with one `ProjectPq`, `Finished`, `Unlocks` (90 of vanilla's 99 pages). After every finished project and every clock step all locked pages are asked (D`Xenonauts.Strategy.Systems/StrategyXenopediaSystem.cs:44-97`). One project can have several pages. Six vanilla projects have none.
- **Fixed at the start:** the list of pages is part of the new-game parameters (D`Xenonauts.Strategy/NewGameParameters.cs:224`), created once. A mod's files are in the list by themselves. On load only lookups are filled, with `Single()` on the parent (D`Xenonauts.Common.Xenopedia/XenopediaSystem.cs:97-107`): **a page without its category breaks the loading of a save.** CatchUp leaves such pages out (`HasParent`).
- **Unread:** a page is marked unread the moment it unlocks, if it has an `Unlocks` condition and no child pages (`StrategyXenopediaSystem.cs:132`). `XenopediaMeta` = `UnlockNotification` (the master's default) also opens a window at once, and that window marks every page in it read (D`Strategy.UI.Elements/XenopediaEntryUnlockedElement.cs:93`). With an empty `XenopediaMeta` there is no window and the page stays unread in the list until somebody opens it.
- **Picture:** drawn at 750x876 without keeping its proportions, 750x750 of it visible [read from the vanilla prefab]. Vanilla's are 1500x1750. An item icon (560x224) would be stretched to four times its height, so the generator sets icons on a ground of the right shape.
- **Our three pages** are patches of vanilla pages (Brute autopsy, magnetic weapons, lasers): text replaced, the translation of the text removed. They belong to vanilla projects and stay as they are. The Brute's page lies in `deprecated/`, which the game reads as well.

**For the build**
1. Pages can come from the generator with data alone. No new code is needed for new campaigns.
2. **Old save, WP 6:** after CatchUp adds the pages, the next clock step unlocks all pages of finished projects together: one window with up to 130 pages to click through. Better: CatchUp unlocks those pages itself, with their category, once the screen is shown (`OnScreenRevealed`) and before the clock runs. Then there is no window and they stay unread.
3. Every finished project of ours now opens a window, instant ones too, as vanilla's do.
4. A changed text of a page or project reaches new campaigns only (`docs/modding-format.md`), so in an old save our patched vanilla pages keep the old text.
