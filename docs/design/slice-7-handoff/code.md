# Slice 7: code (owner: engineer)

State 2026-12-22: `_xo_next` code 1.10.0. T1 and T2 were proven in the game with the prototype `mods/xo_airtest` (`docs/live-tests.md`, 19:02).

- **Seen in the game:** five against five and four against four deploy, fight and end; launch window and result list hold five; the auto-resolve runs; the Corsair flies with its own drawing.

Everything below is read from code and prefabs [V] unless marked [GAME].

## Answers

- **Squadrons of five (scout question 2): small code, no Unity work.** The missing places are computed and added when a fight starts. By hand, redeployment and auto-resolve share this one spot. The windows only need copies of the empty places for cards.
- **The real limit is the screen of the fight.** Its keys are an array of three that is asked for every aircraft at every key press, so a fourth plane throws. Three cards fill the right edge. Fix: keys 4 to 9 added, and above three aircraft two columns of cards at 72 % [GAME: readable?].
- **Own aircraft without a bundle:** the profile names the Phantom's prefab; code swaps four pictures, size, hit shape and muzzles. One entry in `planes.json` per aircraft.

## For the data and art agents

- One stem per aircraft. 24 pictures: battle drawing (nose up, any size), battle icon 72x72, 11 health pictures 180x180 (`^000` to `^100`, filled from below), hangar pictures 1536x864 normal and under construction (nose right), base pictures 284x142 and 142x284 normal and under construction, 5 equipment layers 1536x864. `check_plane.py` in the mod's `src/Tools` checks them. The vanilla `_2x2` pictures are used by nothing.
- In the profile write out `Portrait`, `BuildingSprite`, `ACUIPortrait` and `AircraftFSM` in full; the vanilla file links them to each other inside itself.
- The Corsair's four equipment layers and weapons still use the Phantom's slot positions, and its engine, armour and tank layers are empty pictures.

## What each new aircraft needs

The crash of the aircraft screen was not a missing picture. These are all places that look something up by aircraft type or file name. **Crash** = the game stops with an exception when it is missing.

| What | Where | If it is missing |
|---|---|---|
| Type, one per airframe | patch on `data/common/enums/xenonaut_aircraft_types.json`. Corsair is there; Contrail, Lancer, Merlin, Z-1 and the AWACS are not | **Crash** when the profile is loaded |
| Name of the type | language row `DLE::null.null-::-xenonaut_aircraft_types::<Type>` | the raw value is shown |
| Map icon | `GeoscapeIconID`. Inherited from the parent (Corsair: Phantom). An own one needs a value in `data/strategy/enums/geoscape_icon_identifiers.json` and `texture/strategy/ui/geoscape/ufo_icons/<id>^normal.png` and `^inverted.png` (small letters, `_` for spaces) | **Crash** when the squadron is on the map |
| `BuildingSprite`, horizontal and vertical, normal and under construction (also in `AircraftFSM`) | base view, aircraft screen, cards of launch, squadron and interception windows | **Crash** in the windows with cards |
| `Portrait`, normal and under construction | aircraft screen. Its file name is the key of the equipment layers | picture missing; a missing layer is only not drawn |
| `ACUIPortrait` (battle icon) | fight, launch and interception windows. Its file name is the key of the 11 health pictures and of `planes.json` | health pictures fall back to the icon; without a `planes.json` entry it flies as its parent |
| Afterburner, Retreat and Maneuver, all three | the item in the hidden Engine slot (`afterburner_evasiveroll_*`; a plane that may not roll: `afterburner_xo_noroll`, `AllowedManeuvers: None`) | **Crash** when the fight opens (`ACAbilitySystem.FindAbilityOn` returns null, `AirCombatManeuverAbilityController.cs:109`) |
| `StrikeTeamUIPrototype`, `Prototype` (prefabs) | armory, map, fight | inherit them from the vanilla parent |
| Engineering project | `StartBuildAircraftEffect.AircraftType`, with Finish and Cancel effects as in `aircraft_interceptor_tier2.json`. Never build a plane without a project: aircraft screen, info panel and cancel button ask for it | **Crash** of the aircraft screen |
| The type in a running campaign | `AircraftRequisition` is filled at campaign start: CatchUp module for older saves | **Crash** when the project starts |
| Project, research and Xenopedia pictures and texts | named in each template; nothing is looked up by type | placeholder or empty |
| Engines, armour, tanks | `InventoryTemplate` of the profile; `aircraft_engineupgrade_*` name the engine items of each plane | the plane gets no upgrades |

A new **air weapon** needs its `AircraftEquipmentIdentifier` in that enum (else its layer lies behind the fuselage) and an `ACUIPortrait` (**crash** in the cards of launch and interception windows).

A delivered aircraft has empty weapons and no plating; the base fills both over some hours (vanilla).

The first cannon (damage 4, penetration 1) cannot hurt a Destroyer (plating 20) at all: tests of a fight need Fighters as targets.

## In `_xo_next` since 1.10.0

| Module | Switch in `modules.json` | What it does |
|---|---|---|
| `wings` | none, always on | fights, keys and windows hold five aircraft on each side. Needed for alien wings of four and five, and for a save with a squadron of five |
| `bigwings` | yes | **our** squadrons may have five aircraft. Off: three. A squadron of five in a save keeps flying and fights, nobody can join it |
| `ownplanes` | yes | draws the aircraft of `planes.json` in the fight |

- **Alien wings do not follow the switch:** with `bigwings` off we fly with three against the wings the data sends. More than five on one side was never tested.
- **`planes.json`:** no entry, or no picture file in the mod = the plane flies as its parent. All six have entries (2026-12-22); check with `python mods/_xo_next/src/Tools/check_planes.py art/xo_slice7_air`. **The numbers belong to the parent's prefab:** `hardpoints` = world units / its scale (Phantom 0.6, Gemini and Falcon 0.5), `collider` = our size / its drawing (Phantom 0.425 x 0.548, Gemini 0.443 x 0.499, Falcon 0.342 x 0.499). The key is the file name of the plane's own battle icon; never use a vanilla name, it would repaint every vanilla plane of that kind.
- **Muzzles** in the order of the profile's `Hardpoint` slots. The prefab has six; more entries create more points (Merlin has seven weapon slots). A weapon without a point fires from the middle of the plane.
- The test commands `air.*` are in the mod too and do nothing without the harness. `mods/xo_airtest` is no longer needed for a test.

## Running campaigns

- **Aircraft, items, projects, research, pages:** CatchUp adds all of them without a change: every profile in `aircraft/profiles/xenonaut`, every item below `item/` (also `aircraft_equipment`). Name counters like `XENONAUT_CORSAIR` create themselves. A project waits while its aircraft or item is unknown. [V code]
- **Scout question 6: mission definitions, producers and escort profiles are read from the files whenever a UFO appears.** They work in a running campaign; UFOs already on the map stay as they are. [V code]
- **New timeline entries do NOT reach a running campaign.** The timeline becomes part of the save at the start of the campaign. So change the definitions which vanilla's timeline names, as `tables/wings.csv` does, and add no entries.
- **Angel H4 with two torpedoes [?]:** the save holds its own copy of each airframe's slots, taken when the campaign began. In a campaign from slices 4 to 6, newly built Angel H4 probably still take four. A new campaign has the limit.

## Hangar picture: the fitting rule (all six planes)

Canvas 1536x864, nose right. Measured on vanilla's pictures, solid parts and shadow, y counted from the top:

| Plane | x | y | Height |
|---|---|---|---|
| Angel | 236 to 1237 | 77 to 767 | 690 |
| Phantom | 274 to 1211 | 46 to 796 | 750 |
| Gemini | 193 to 989 | 69 to 772 | 703 |
| Corsair now, too big | 392 to 1144 | 34 to 829 | 795 |

- **Box:** everything visible, shadow and wing tips included, lies within **x 200 to 1240 and y 77 to 767**, so at most 1040 x 690. Scale until the first of the two limits is reached.
- **Middle:** vertical middle of the plane at y 422 (10 above the middle of the canvas), horizontal middle near x 740, up to 30 to each side.
- **Why:** at 1600x900 the window shows the canvas at 0.833. The top bar covers everything above y 48, the weapon panels everything below y 798; the side panels end at x 115 and begin at x 1320. The box leaves about 30 on top and at the bottom.
- **Corsair:** scale 0.868, then move its middle to (740 to 768, 422).
- **Move together:** the picture "under construction" and all full-size layers (engine, armour, tank) get the same scale and shift. Weapon layers have their own size and hang on `PaperDollPivot` in the profile (share of the canvas, counted from the lower left): the aircraft owner sets these again afterwards.
- Check: `Image.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()` must lie inside the box.

## Answers to the leftovers

- **Blue plane in the base view: not our picture.** The view sets a hangar's picture only when it draws the building again, and it does so when an aircraft enters or leaves the hangar, not when it is finished. The test finished it while the base view was open. In play the clock stands still outside the globe, so nobody sees this; vanilla planes do the same. The script now leaves the base view and comes back. [V code]
- **`air.doll?` said NO:** a fault of the check, the picture was right. It compared the small picture of the first aircraft in the list (the Angel) with the Corsair's. Repaired.
- **Weapons:** I checked `weapons.md` against the code and agree on all three points: speed 0 stands still and ends with its fuel, point defence with `Missile` alone never fires at planes, `AllEnemies` by hand hits one target per reload. One more thing: the mine keeps the flag `Missile` of the torpedo, so an alien Defender can shoot it down. If you do not want that, set `ACCollisionFlags` to `Bullet`.

## Only the game can prove

Scripts `t1_corsair_*` and `t2_wing_*`, now with `--mod _xo_next` alone. Dry runs pass; none has run with this build.
1. `t1`: the Corsair is researched, built and flown inside the overhaul; the finished plane is grey in the base view.
2. `t2_wing_off` (new): a save with five opened as if `bigwings` were off. Fight, keys, cards and windows work, the launch window offers three places.
3. A save from slice 6 loads and offers the new research, planes and weapons.
4. A Merlin fires from seven points, once it has a `planes.json` entry.
5. Fights are short: planes die 2 to 4 s after the first hit when nobody turns. Compare with vanilla before the escorts' guns get stronger.
6. Ten cards readable at 1600x900.
