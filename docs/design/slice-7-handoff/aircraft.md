# Slice 7: aircraft and enemy air (owner: aircraft agent)

State 2026-12-22: **aircraft and enemy air are in `mods/_xo_next`**, written by `tools/xo_air.py gen`, proven by `check` (2 s) and `verify`. Nothing of it was seen in the game.

- Tables: `balance/air_aircraft.csv`, `air_weapons.csv`, `air_escorts.csv`, `air_ufos.csv`, `air_wings.csv`. Simulator: `tools/xo_airsim.py gates` (20 s, all pass).
- Escort guns `xo_ufo_*` (9 rows of `air_weapons.csv`) had no owner on the board: I build them.
- **Pictures:** `gen` takes our set of a plane once it is complete, else the vanilla parent's (the AWACS shows the Falcon, in the fight cards the Angel, as the Falcon itself does). Run `gen` again after pictures come in. Hangar set = 6 files, battle set = 12 files, both under the stem; project picture `ui/engineering/xo_air_<x>.png`. The Corsair's set is copied from `xo_airtest`.
- **Code (`planes.json`):** key `ac_combatant_<stem>`. Weapon slots stand in this order: full slots first, then half slots; give the muzzles in the same order. Corsair 2+2, Contrail 3+1, Lancer 0+5, Merlin 0+7, Z-1 1+1, AWACS none. More slots than muzzles do not crash (`ElementAtOrOptional`), the shot then starts at the plane's centre.
- **Engine and reactor:** ours carry `engine_gemini` (no project replaces it; the Phantom's engine project would set them to the Phantom's speed) and `armor_passiveregen` (the Plasma Reactor project replaces only the H4 planes' one).
- **Delivered with** (column `delivered_with`): tier 1 guns, missiles, torpedoes and plates, which the game's upgrade projects raise. Bought weapons (Point Defence and the like) are not given away with a plane.
- **No evasive roll is not "no slot":** the hidden Engine slot holds the item with Afterburner, Retreat and Maneuver, and the fight asks every plane of ours for all three (crash when one is missing, `code.md`). The AWACS has `afterburner_xo_noroll`: vanilla's item with `AllowedManeuvers: None`, which hides the roll buttons.
- **A plane without weapon slots, read against vanilla's Angel, Phantom and Gemini [V code]:** the AWACS has every component they have. Weapon list, range circles, AI, rearming and the return from the fight loop over the weapons and do nothing with none; the launch and interception rows show "-" or an empty picture for a missing weapon; the hangar panels hide themselves. By hand it can be steered, and Afterburner and Retreat work. In the auto-resolve it leaves in the first tick unharmed.
- Point Defence plays no part in the worth of Lancer and Merlin: without it the 18 gates of that time passed as well.

## For the code (CatchUp) and the research table
| Plane | `XenonautAircraftType` (enum value) | Shown name | Profile `template/strategy/aircraft/profiles/xenonaut/` | Project `template/strategy/projects/engineering/` | Vanilla parent | Research |
|---|---|---|---|---|---|---|
| Corsair | `Corsair` (vanilla's enum has it already) | Corsair | `xo_air_corsair.json` | `xo_air_corsair.json` | interceptor_tier2 | `xo_air_corsair` |
| Lancer | `Lancer` | Lancer | `xo_air_lancer.json` | `xo_air_lancer.json` | interceptor_tier2 | `xo_air_lancer` |
| Merlin | `Merlin` | Merlin | `xo_air_merlin.json` | `xo_air_merlin.json` | interceptor_tier2 | `xo_air_merlin` |
| Contrail | `Contrail` | Contrail | `xo_air_contrail.json` | `xo_air_contrail.json` | interceptor_tier3 | `xo_air_contrail` |
| Z-1 | `Z-1` | Z-1 | `xo_air_z1.json` | `xo_air_z1.json` | interceptor_tier2 | `xo_air_prototype` |
| AWACS | `AWACS` | AWACS | `xo_air_awacs.json` | `xo_air_awacs.json` | interceptor_tier0 | `xo_air_awacs` |

- Grants in `tech_tree.csv`: `build:aircraft/profiles/xenonaut/xo_air_corsair` and so on (Z-1: `build:aircraft/profiles/xenonaut/xo_air_z1` on `xo_air_prototype`).
- CatchUp already appends every profile of that folder to `AircraftRequisition` and holds a project back while its type is unknown; nothing in these files needs more than that.
- **Spelling changed against the board (`Z1`, `Awacs`):** the enum value is the shown name. The aircraft screen prints the raw value (`AircraftInfoController.cs:808`), and a mod cannot add language rows: a language file of ours either replaces the game's 10,000 rows or counts as a further language whose new rows are ignored (`XenonautsMain.LoadLocalizationFiles`). So there are no language rows in this slice.

## Enemy air
- **Guns:** nine `xo_ufo_*` items. **Escorts:** `xo_fighter_2/3`, `xo_interceptor_3/4`, `xo_defender_3/4` in `aircraft/profiles/alien/`, same UFO type and body as vanilla's, so a running campaign knows them. Each has two producers (escort and leader).
- **Wings:** 39 mission definitions by patch, the larger column (`wing_b`), at most five aircraft with the leader. Sizes with the leader: Destroyer, Observer 4 (3 Fighters) · Abductor, Bomber 4 (Fighter, Interceptor, Defender) · Cruiser 4 (Interceptor, 2 Defenders) · from day 304 Cruiser, Bomber, Harvester, Battleship 5 (2 Interceptors, 2 Defenders) · hunters 3, from day 194 up to 4. First changed day: 137. The lone Battleship of phase 5 and of the endless war gets an escort too; the escorted Battleship missions of vanilla are drawn by nothing.
- **Never more than five.** Four or more on a side throw in vanilla. The module `wings` makes the places and refuses to be switched off; `bigwings` limits only our own squadrons. Should `wings` fail in the game: `xo_air.py gen _xo_next --three` writes wings of three at most.
- **Hunters:** `xo_hunters_150` (days 150-214) and `xo_hunters_241` (241-303). In the timeline they take their share from the other hunters, so there are as many UFOs to shoot down over land as before.
- **Dropships are never hunted:** only air superiority missions hunt, and their code skips a squadron with a `DropshipID`.
- **Loot:** the cargo of all escorts lies at the leader's site (vanilla). Our escorts carry half the alloys and alenium (rounded down), so a wing of three or four brings no more than vanilla's two did. Each still carries its datacore.
- **Cruiser plating 71** (vanilla 40). First Cruiser: day 241. Base batteries hurt it less: upgrade them before that.
- **Angel H4:** hardpoints 3 and 4 refuse all torpedo tiers.
- **Running campaigns:** wings, escorts and the Cruiser reach every UFO that appears after loading. The hunters stand in the timeline and reach only new campaigns. An Angel H4 built in a campaign from slices 4 to 6 may still take four torpedoes (accepted).
- An alien Defender shoots at missiles, so also at our mines. No special case; its fire at a mine is fire not aimed at a plane.

## Three planes must win
**Rule (coordinator):** three vanilla planes of the day with their usual load win on Soldier against the wings we SHIP, four and five clearly. `gates` tests every mission of `air_wings.csv` with three, four and five planes; allowed exception: the Battleship.
- **What was wrong:** `wings` paired three planes only with the small wings (`wing_a`), which no player meets. Three Phantoms lost to every escorted Destroyer from day 145 to 213, three Geminis to the Cruiser, the Abductor and three groups of hunters from day 241.
- **Change:** `xo_fighter_2` plating 28 -> 14, gun 4.5-7.5 -> 3.5-6.5; one escort less at Destroyer, Observer, Abductor, Bomber; Cruiser (step 3) 2 Interceptors + 1 Defender -> 1 + 2; hunters of days 150, 194, 241, 274 and 289 smaller.

| Day | Against | Three planes: win / health lost |
|---|---|---|
| 137 | 3 Fighters | Angels 100 / 64 %, Phantoms 100 / 31 % |
| 145 | Destroyer + 3 | Phantoms 100 / 42 % (tier 2 cannons; with tier 1 cannons 0 %) |
| 241 | Abductor + 3 | Geminis 100 / 55 % |
| 257 | Cruiser + 3 | Geminis 95 / 54 % |
| 304 | Cruiser + 4 | Geminis 100 / 63 % |
| 334 | Harvester + 4 | Geminis 95 / 97 % |
| 320 | Battleship + 4 | Geminis 70 / 77 % (may be lost) |

Three Angels still lose to an escorted Destroyer on day 145; four win with 47 % lost.

## Pace of the fights
**Rule (coordinator):** a plane that flies straight lives about 4 s or longer after its first hit. `xo_airsim.py gates` tests it for every wing and hunter group , `pace` prints the comparison with vanilla. Middle value, nobody rolls or turns away, five of us with that day's standard plane and guns.
- The 2-4 s of the live test were vanilla's: that test had only vanilla's guns, UFOs and Angels in it. The simulator gives 2.9 s for the same fight.
- Step 4 is tough now instead of deadly: Interceptor guns at half damage, Interceptor 330 Health and 45 plating, Defender 220 Health, wings of 2 Interceptors and 2 Defenders. `xo_hunters_241` lost ships, because four Interceptors shot a plane down in 1.2 s: now two Interceptors and a Fighter.

| Day | Leader | Lives after the first hit, before -> now | Health lost in the auto-resolve, before -> now |
|---|---|---|---|
| 304 | Cruiser | 3.3 -> 4.9 s | 23 -> 27 % |
| 334 | Harvester | 1.1 -> 4.2 s | 39 -> 34 % |
| 349 | Battleship | 0.9 -> 4.6 s | 35 -> 28 % |
| 241 | `xo_hunters_241` | 1.2 -> 5.0 s | 67 -> 21 % |

Days 150, 222 and 274: 5.0, 5.5 and 5.8 s; there the auto-resolve costs five planes 18, 21 and 21 %.
- **Not covered:** the Corsair (130 Health, no plating) holds the 4 s against the wings of its own time, but lives 3.5 s against the Abductor (day 241) and 1.5 to 3.5 s against the wings from day 304 on. It is built to turn, not to fly straight. Three planes against a late wing of five also fall sooner.
- Limit of the simulator: one line, every gun always bears.

## Only the game can prove
1. A Merlin with seven single weapon slots: does the aircraft screen show all of them, and can each be filled?
2. Half slots without a partner accept missiles and torpedoes and refuse cannons (vanilla's Angel has two of them).
3. The AWACS: launch window; a fight by hand opens, shows no roll buttons, and Afterburner and Retreat work; in the auto-resolve it retreats at once.
4. Weapon layers on the hangar pictures: the places are the artist's (`art/xo_slice7_air/pivots.json`, compared by `check`). Drawn from our profile files with the rule of the game's code, they match the sheets; not seen in game.
5. The names Lancer, Merlin, Contrail, Z-1 and AWACS on the aircraft screen (raw enum value).
6. A wing of five aliens on the map, in the interception window and in the fight, with our escorts in it.
7. New hunters appear in a new campaign (days 162 to 207 and 241 to 289) and chase fighters, never a dropship.
8. The Angel H4 refuses a torpedo in hardpoints 3 and 4 and takes one in 1 and 2.
9. The pace of late fights by hand: about 4 s after the first hit for a plane that flies straight.
