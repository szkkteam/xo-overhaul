# Xenonauts 2 modding format — cheat sheet

Game 7.29.0 (build 26492558). Evidence tags: **[V]** seen in `reference/vanilla` · **[D]** official X2-Modding docs · **[G]** confirmed working in game · **[?]** hypothesis — confirm in game, then retag `[G]` (the `learn` skill does this).

## Where things live
- Live profile: `C:/Users/szkkt/Documents/My Games/Xenonauts 2/` (the game logs "Profile & Save path selected" in `Player.log`) [V]. Its `Mods/` holds installed mods. Enable state lives in `Settings/contentpacks.json` (see "Enabling" below); `Settings/mods.json` (`{"DeveloperMode": false, "Mods": [...]}`) is the pre-7.29 legacy file [V code]. **[G] 7.29 migrates the profile once to `AppData/LocalLow/Goldhawk Interactive/Xenonauts 2/`** (writes `Mods/.migration`, `Logs/.migration`). From then on Mods, `Settings/contentpacks.json` and `Logs/output.log` live there only. `x2.py profile_dir()` detects the marker.
- Base pack: `C:/Steam/steamapps/common/Xenonauts2/Assets/Assets/xenonauts/` with `moddable_content.zip` (13.2k files: template/, data/, parameters/, text/). Extracted read-only copy: `reference/vanilla/` [V].
- We never use the READ.ME "extract the zip into the install" method — it edits the install and slows loading. Mods go through the Mods folder.

## A mod
```
Mods/<mod_name>/            lowercase_with_underscores                       [D]
  manifest.json
  template/<screen>/...     same relative paths as the base pack (case-sensitive) [D]
  data/... parameters/...   (also mirrored)
  patches/*.patch           multi-target patches                              [D]
  assembly/common/*.dll     code mods (Harmony available: 0Harmony.dll)       [D]
```
- `manifest.json`: `{"version":"0.0.4","asset":{Name, UID, Description, Author, Website, Tags, Version, optional Dependencies[{UID,MinimumVersion,MaximumVersion}], MinimumVersion, MaximumVersion, "$t":"14"},"$t":"15"}` — same shape as the core manifest [V][D]. UID = fresh UUID per mod (`x2.py new` does it). Never reuse a UID (the two official examples share one — don't copy them).
- Enabling: in game, Main Menu → Mods → tick → Apply Changes. Restart for code mods [D]. Load order = order in the Mods list; base pack last; first match wins for whole files [D].
- **Enable state file (7.29) [V code, decompiled `ContentPackSettings`, `ContentManager.ReconcilePreferences`, `ModSettingsToContentPackSettingsMigration`]:** `Settings/contentpacks.json` = `{"Packs":[{"UID":"<manifest UID>","Path":"C:/…/Mods/<name>","Enabled":true}, …]}`, written by fullserializer (UTF-8 BOM, 4-space pretty JSON, CRLF; extra fields make the load fail → defaults). At boot: discover packs → reconcile preferences **by UID** (a wrong `Path` is corrected) → packs without an entry are added (mods disabled, core enabled) → save → apply `Enabled`. List order = load order (mods first, DLC, core last). `mods.json` is read only once, to migrate, when `contentpacks.json` does not exist (legacy entry: `{"Manifest":{"Descriptor":{"path":"<manifest path>"}},"RequestedState":"Enabled"}`). Write it only with the game closed: `python tools/x2.py enable|disable <mod>` [?→G after the first session].

## Template files
```json
{"version":"0.1.0","asset":{
   "Parent":{"$content":"GC-::-masters/item/weapon/weapon_primary.json","$t":"ar_Template"},
   "Name":"ballistic_rifle",
   "_components":[ {"_min":0.0,"_val":34.0,"_max":3.402823E+38,"$t":"Damage"}, {"$content":"Ballistic Rifle","$t":"Name"}, ... ]},
 "$t":"15"}
```
- Files are minified one-liners with a UTF-8 BOM [V]. Read them with `python tools/x2.py show <path> --brief`. We write ours pretty-printed (fine).
- `Name` usually equals the filename stem but 47% of vanilla templates differ (e.g. `global_variables/doomsday_counter.json` Name=doomsday) [V] — the docs' "must match" is wrong; references go by file path. Keep them equal for new templates. `$t` = short type key (240 distinct in vanilla); long `$type` names are also accepted [D]. Wrappers: `"15"` asset envelope, `"4"` component list [V].
- Inheritance: the Parent chain is merged; a child component **replaces** the parent's component of the same `$t`; anything not mentioned is inherited [D].
- Reference prefixes: `GC-::-` groundcombat, `ST-::-` strategy, `NL-::-` common/difficulty, `MM-::-` main menu [V][D]. Long form `xenonauts-:-Xenonauts.GameScreens.GroundCombat-::-item/...` appears in parameters/loadouts [V]. `xenonauts-:-` pins the base pack (skips mods) [D].
- **Overriding a file at its own path:** `"Parent":{"$content":"$next-:-GC-::-item/weapon/ballistic_rifle.json","$t":"ar_Template"}` and list only the changed components [D]. A bare Parent pointing at its own path is circular [D].

## Items come in pairs
- Ground combat: `template/groundcombat/item/<kind>/<name>.json` — stats (Damage, ReloadCost, SuppressionDamage, ShortRangeBonus, GCAbilityDefinitions = fire modes, CompatibleAmmo, HitPoints for armour, ArmorID/WeaponID, Portrait, Prototype prefab) [V].
- Strategy: `template/strategy/item/<kind>/<name>.json` — LocalizableGUID, Name, SortOrder, SItemMeta [V].
- Linked by the shared `Name`/filename, not by a field. Ammo links via `CompatibleAmmo: ["<ammo name>"]`; RecoveredItems points at `ST-::-item/...` [V].
- Masters: `template/groundcombat/masters/item/weapon/weapon_primary.json → weapon.json`; armour masters under `masters/item/armour/` [V]. Strategy masters: `ST-::-masters/items/weapon_primary.json` [V].

- **Fire modes** (`GCAbilityDefinitions`, `$t "114"`): `FireMode` is a data enum from `data/groundcombat/enums/fire_modes.json` = snap, normal, aimed, scoped, burst, burst3, burst5, burst10. In code it is only the button `IconKey` and the default crosshair (`crosshair_<mode>`); shots, cost and accuracy come from `Shots`, `AbsoluteCostTimeUnits`/`PercentageCostTimeUnits`, `Accuracy` [V code: `ProjectileAbilityDefinition`]. An extra "Full Auto" mode therefore reuses `burst10` (vanilla LMG Long Burst). `GCAbilityDefinitions` is one list component: a child that sets it replaces the whole list.
- **Throws** [V, not tried in game]: the cost stands once, in `masters/item/grenade` (`GCAbilityDefinitions`, `$t "101"`, 51 % of the thrower's TU). `masters/item/alien_grenade` inherits it, so whoever changes it must pin the aliens (and the two `grenade_*_tutorial`) with an own copy. Proximity grenade (`"115"`, 25), flare (`"119"`, 16), C4 (5) and medikit are flat in vanilla. The game adds flat + percent, applies modifiers such as `TUCost.Throwing.*`, then rounds up. 51 % also forbade a second throw; a flat cost does not. Ours: `throws()` in `tools/xo_fire.py`.
- **Clip size** = the ammo's `Shots` component, with `_max` = `_val` (master ammo 20/20); `Weight` likewise has `_max` = `_val`. Weapons point at ammo by `CompatibleAmmo: [<AmmoStandard>]` — the ammo's `AmmoStandard` string, not its file name [V].
- Strategy masters: `ST-::-masters/items/default.json` carries a `LocalizableGUID` whose GUID is in **no** locale CSV, so children of a master without their own GUID show their plain `Name` (the Expansion relies on this) [V]. Children of a vanilla *item* inherit that item's translated GUID → override with `{"$content": [], "$t": "LocalizableGUID"}` [?].

## Research / unlocks
- **Weapon research grants unlimited ammo**: vanilla `weapon_lasers` ends with `ProjectFSM.EntryEffects.Finished` = an `AManyDelegateEffect` (selector `GEntitySe` Group `Xenonauts.Strategy.Components.GeoBaseGroup`) of `DeltaItemEffect` Quantity `Infinity` per ST ammo item, plus an `ADelegateEffect` (selector `TaggedEntitySe` Tag `Xenonauts.Common.CampaignTag`) of `AddItemToGeoBaseRequisitionEffect` Quantity `Infinity` per ammo item. Ammo is never manufactured [V].
- **Engineering projects** (`projects/engineering/weapon_<item>.json`, Parent `engineering_duration<N>`): `Prerequisites` list (all entries required) = `ADelegatePq`(PlayerSe) `CashPq` · `ProjectPq` Finished/Unlocks on the research · `ADelegatePq`(MyGeoBaseSe) `ItemsPq` Consumes alloys/alenium; output = `ProjectFSM` Finished `DeltaItemEffect` +1 ST item into `MyGeoBaseSe` Stores; `SortCategoriesReference` `ST-::-sort_categories/project/engineering/soldier_weapons.json`. Vanilla v1 laser engineering also has `LogicPq Operator None` on the upgrade project, i.e. v1 production disappears once v2 is unlocked [V]. Accelerated (ballistic v2) weapons unlock from research `alien_weapons_magnetic` [V]. `tools/xo_gen.py` emits exactly these shapes.
- `template/strategy/projects/research/*.json` and `projects/engineering/*.json`; Parent sets the duration (e.g. `ST-::-masters/projects/research/research_duration3.json`) [V].
- Components: Name, Description, LocalizableGUID, Prerequisites, LogicPq [V]. What a project unlocks sits in `Prerequisites`: `AggregateItemsPq` with `"Variant":"Unlocks"`, `"Consumes":false`, `"SlotType":{"$content":"Stores","$t":"MainBaseSlots"}`, `"Item":{"$content":"ST-::-item/weapon/alien_plasma_pistol.json","$t":"ar_Template"}` wrapped in `ADelegatePq` under an `Any` operator [V]. Copy this block from a vanilla project instead of writing it from memory.
- `AggregateItemsPq` with `Quantity: 0` (what vanilla writes) means "was ever in the stores": closed while no stack exists, open from the first item on, and it stays open when the stack is used up to 0 (`AggregateItemsPrerequisite.cs:71`) [V, seen in our automatic run].

## Display text (localisation)
- Templates carry a plain `Name`/`Description` `$content` **and** a `LocalizableGUID` component whose entries (`GUID`, `TargetComponent: Common.Components.NameComponent|DescriptionComponent`, `Request: Translate`) are resolved from `data/common/localization/locales/<locale>.csv` (header `GUID,Key,Text,Translation`; Key = `Xenonauts.GameScreens.GroundCombat-::-item/weapon/ballistic_rifle.json#/Name/value`) [V].
- New content: give it plain `Name`/`Description` and **omit `LocalizableGUID`** so no CSV lookup overrides the text [?]. Renaming vanilla content: patch-remove `<LocalizableGUID>` and replace `Name` [?]. Do not ship a copy of the 10k-line locale CSV.

## JSON patches (`.patch`) [D]
```json
{ "$version": 1,
  "target": "template/groundcombat/item/weapon/ballistic_rifle.json",
  "operations": [ { "op": "replace", "path": "/_components/<Damage>/_val", "value": 45.0 } ] }
```
- Single-target patch: same path as the target with `.json` → `.patch`; ship only the `.patch`. Multi-target (`"target": [...]` or globs `*`, `**`): put it in `patches/`. Not allowed under `assetbundle/`.
- Ops: RFC 6902 `add remove replace move copy test` + `merge sequence conditional`.
- Selectors: `<Damage>` = element whose `$t` is Damage; `<id=pistol>` = by id. Must match exactly one element; case-sensitive. Insert positions `<X>-` (after) / `<X>+` (before).
- Flag-list components (`$content` sets such as SItemMeta) compose with add/remove/merge; plain `replace` clobbers them.
- All enabled mods' patches apply in load order; same field → last writer wins. Bad paths/selectors are **skipped with a `[JsonPatch]` warning** — that is silent at the default log level (see below).
- Paths are relative to the template's `asset` object (`/_components/...`) per the docs example [D] — first patch mod in game should confirm → [G].

Facts found while building slice 1 [V code, 2026-12-21]:
- A failed `test` op drops the **rest of that patch** (inside a `sequence` or `conditional`: the rest of that branch). A wrong path or selector skips **only that op**. Put all `test` ops first, so a patch applies fully or not at all. `x2.py validate` applies every patch in memory and reports both cases as errors.
- Wildcard targets: `*` does not match `^`, `-` or `.`; use `**` for those. Several patches on one file run in the order of their own lower-case paths.
- A patch in `patches/` may also have a single target. `patches/...` sorts before `template/...`, so it runs first: useful for hand-made ops on a file whose own `.patch` is generated.
- Medikits have no heal amount in data: `MedikitAbility.Apply` always heals to the current maximum and clears all stun and bleeding. "Heals a little" needs code.
- `Resistances` on armour or plating is a percentage per damage type, applied before armour. A missing key counts as 0. EMP damage ignores resistance and armour.
- `SItemMeta` in the base stores: `ExcludeFromBaseStoresSell`, `ExcludeFromBaseStoresTransfer`, `Sellable`, `Transferable`. Vanilla's unlimited items use the first two. An item built piece by piece needs `Transferable`, or it can never leave its base.
- Selling [V `TradingSystem.cs`]: each piece sold takes `SellPriceTransactionDelta` off the price of the next, never below `SellPrice` x `SellPriceMin` (0.4); the price recovers by `SellPriceMarketUpdateDelta` (1000) a **month**. Vanilla guns have a delta of an eighth of the price. Planes and hulls have delta 0. `SellPrice` has nothing to do with the build cost: vanilla's plasma guns sell for 94 to 105 % of theirs.
- Dated effects [V]: `projects/phases/phase2|2b|3|4|6.json` are automatic projects that end on a fixed date (day 87, 89, 180, 250, 505; day 0 = 1 January 2020). An effect added to `<ProjectFSM>/EntryEffects/Finished` happens then for every player, such as `DeltaRangeEffect` on `FlatRelationsFunding` over `RegionsSe`, as phase 2b does. Funding is paid on the first of the month [V code]. Not tried in game.
- Crew files use `$id`/`$ref`: change numbers in place, and never put a `$ref` in an added entry (`tools/xo_crews.py check` verifies this).
- A crew entry that names an actor without a ground-combat template throws when the mission starts. The actor is found by its rank folder (`actor/combatant/<species>/default/<rank>/default.json`).
- Abilities are stored **by Name**: of two `GCAbilityDefinitions` entries with the same name only the last survives (vanilla's alien LMG loses its 3-shot burst this way). Tooltips print only names that have a translation, so reuse vanilla mode names.
- `SuppressionDamage` applies **per bullet**, on near misses too (about 83 % at 8 tiles, 68 % at 15). Balance it per turn.
- The proximity trigger of `grenade_proximity` counts every entity in its area, friends and itself included, so the item is unusable as it is.
- Changed `ScribanContext` texts (Xenopedia) lose their translations, because the lookup key is made from the text itself.
- Resource items (alloys and the like) need only a strategy template. Their picture is the `Portrait` of an engineering project (`ST-::-ui/engineering/<x>.png`, 248×165).
- Items flagged Junk are sold by "auto sell junk"; remove the flag from anything a project consumes.
- The combat ability bar shows **4 fire modes** at most (5 columns, one is reload).
- The AI scores an attack as hit chance × damage × shots × `ImportanceScale` and ignores recoil, so long bursts need an `ImportanceScale` below 1. Flat TU costs are handled correctly.
- `Recoil` is not clamped at 0 after the strength bonus: with too low a value a strong shooter gains accuracy with every shot of a burst.
- To hide a project, replace its prerequisites with `BlockPq` (vanilla's "Always Blocked").
- Prerequisite shapes seen in vanilla: `Quantity: 0` = "owned once"; `ADelegatePq` with `Operator: Any` = OR.
- Research, engineering and Xenopedia entities, starting soldiers, buildings and aircraft are created when a campaign starts. Changed values reach new campaigns only; missing projects need the CatchUp module.

## Logs & debugging
- `Documents/My Games/Xenonauts 2/Logs/output.log` (rolls at 10 MB ×5) and `AppData/LocalLow/Goldhawk Interactive/Xenonauts 2/Player.log` [V]. `python tools/x2.py log` filters the last session.
- Release builds log only ERROR (`Assets/Configuration/log4net.xml`: root level **and** each appender's `<threshold>`, all ERROR) [G]. `[JsonPatch]` and `[Mod]` warnings need WARN/INFO: `python tools/x2.py logging warn` (edits the install — ask the user first; Steam "verify files" restores it).
- Grep for `[Mod]`, `[JsonPatch]`, `fsResult`, `ContentRuntimeException`, "produced the following errors", "Error during harmony patch application" [D].
- No hot reload: restart the game (or change screens) after deploying [D]. Launch flags: `-cheatmode`, `-showDebugUI` [D].

## Art references
Template refs to art/prefabs/sounds resolve as `XX-::-<rest>.<ext>` → `<type by ext>/<screen>/<rest>` in the core bundles (99.4% of vanilla refs) [V]; loose mod files at the same path override/extend [D]. Full detail, tiers and tooling: `docs/art-pipeline.md`.

## Engine facts from the decompile (7.29.0, details `docs/code-hooks.md`)
- `BoardParams` = `[floors, width, depth, slotDiameter, slotHeight]`; floors 0 = no grid. Belt `[1,5,5,1,1]` = 5×5 cells [V code].
- `InventoryMovementS` entries `{source,target,cost}` are checked in order and the first match wins. Cost is in TU. `$t "103"` = slot-type target, `$t "92"` = any [V code].
- Loadout grids: the UI cell grid is a `GridLayoutGroup` with **5 fixed columns** (56 px cells, 280 px column) in both the Armory and GC. A Belt/Backpack `BoardParams` width other than 5 wraps wrongly unless code changes `constraintCount`. The Backpack view exists in both prefabs but its row is inactive (code switches it on) [V prefab].
- Slot-type enums (`data/common/enums/inventory/*.json`) are `DataLoadedEnum`s read from data, but a new slot type gets no UI and isn't carried into GC. That needs code [V code].
- TU discounts in data: `TUCostModifier` (`$t 190`: `Pattern` `TUCost.<Conflict>.<ItemAnimationSetID>.<ability>`, `*` wildcard; `WrappedModifier` = `FloatModifier` `$t 189` `{OperationType, Value, Rounding}`), added to the wearer's `ModifiersComponent` by an armour `Modifiers` entry with `_modificationType` `Common.Components.ModifiersComponent` + `Added: [...]` (vanilla Colossus) [V].
- An item can change **another** item of its wearer: `RetargetedModifier` (`$t 39`: `Selector` + inner `Modifier`). Vanilla uses it only in `module_insert_tier1..4` (belt item adds HP to the item in the Armour slot, through `RandomEntitySe`, which throws when that slot is empty) [V code, not seen in game].
- Rank `Progress` in `rank/*.json` = starting progress points for generated recruits. Promotion thresholds are code [V code].
- **Changes inside a change are held back** (`Artitas/World.cs` `MutateComponentOnEntity`): the changed component is new at once, then the family listeners (`ComponentAdd/Update`, `EntityAdd/Remove`) run, and every component, group, tag or link that they or the game set in there is applied only afterwards. A listener, or a hook on a method that is one (e.g. `SuppressionSystem.JoinLeaveSuppressedState`), therefore reads the **old** group: `Has<SuppressedGroup>()` is still false in the hit that pins. Queue it (`World.QueueTask`) and ask there. Acts, phase steps and queued events run at top level and read true values [V code; G for suppression, test run a6].

## Not yet known
- Whether a `contentpacks.json` written by `x2.py enable` is honoured exactly as decompiled.
- Whether `.patch` files under `data/` (not `template/`) are applied.
- Whether plain-text Name without LocalizableGUID displays as expected [?].
- How a mod adds new locale rows cleanly (CSV append/merge semantics) — read the unread wiki pages (`docs/sources.md`) when needed.

## Confirmed in game — Phase 0 probe (2026-12-21) [G]
- `.patch` files on ground-combat templates apply: ballistic rifle Damage 34→35 (kinetic) shows in the item info.
- New items via Engineering projects with no unlock requirement can be built on day 1. Plain-text `Name` shows correctly. Loose PNG icons show in Engineering and the Armory.
- **A mod AssetBundle prefab works:** the Division Rifle MK-1 renders in the soldier's hands with correct grip and aim. Stub game scripts + `xenonauts` asset prefix + X2PrefabFactory/X2BundleBuilder are proven (tier D pipeline end to end).
- Belt `BoardParams` 5×8 shows in the loadout screen. The backpack board exists but has no UI panel (code needed, see `docs/code-hooks.md`).
- Skyhawk Crew 8→16: the strike team screen shows `12/16`, and 14 assigned soldiers all deployed into the tactical mission, so ≥14-soldier squads work by data.

## Weapon animation sets and hands (2026-12-22; from code and clips, not seen in game)

- **Which clips a unit plays** [V code]: prefab `animation/weapon_override/animations^<family>^<1h|2h>^<ItemAnimationSetID of the main weapon>^<set of the off-hand item>`. Each part takes the exact name, else `default`. No match = an error in the log and the unit keeps its earlier clips (after a spawn: the plain clips of the controller). `<family>` is on the body prefab (`_unitAnimationFamily`), not in the template.
- **Sets per family** [V]. A gun with a missing set needs another `ItemAnimationSetID` in a patch or a copy (`rifle` works for alien snipers and shotguns).

| Family | Bodies | 1h | 2h |
|---|---|---|---|
| `human` | soldiers, cleaners | pistol, melee_swing, throw, both also with shield | rifle, sniper, lmg, heavy |
| `psyon_officer` / `psyon_basic` | Psyon / Secton | pistol | rifle |
| `sebillian_warrior` | small Sebillians | pistol, melee; pistol + shield is a copy of pistol, **no real shield clips** | rifle |
| `sebillian_brute` | Brutes | pistol, **pistol + shield (real clips)**, melee_swing + shield | rifle, lmg |
| `wraith` | Wraiths | pistol | rifle, sniper |
| `andron` | all Androns | `default` for every gun, no shield | `default` for every gun |
| `mars`, `ares` | vehicles | one set for everything | - |

- **Only humans and Brutes can carry a shield.** The Brute has 28 shield clips. Vault, jump, climb and ladder are his plain pistol clips, so any shield passes through him there. Grenade throw has no shield set.
- **`Hands`** [V code]: `MainHand` = right palm, `OffHand` = left palm, `TwoHanded` = right palm, and no off-hand item can be held with it. With an off-hand item the left hand does not grip the main weapon.
- **Vehicle parts:** a turret weapon needs `Hands` `MainHand`, because the turret is the right palm. A part that inherits `TwoHanded` or carries its own `Hands` override can remove the turret weapon when it is selected. So check `Hands` on every new MARS weapon and module.
- **Shields and species** [V]: `masters/item/shield.json` has an `InventorySlotAddPrerequisites` entry with species `human`. The cyberdrones inherit it and still carry shields from their loadout, so it does not seem to stop spawned aliens [?].
- **Damaged look** [V code]: the held or dropped item's prefab may carry `DestructibilityDataBehaviour`; the game switches it to `Damaged` when half of the maximum hit points is lost (`DamageStateComponent.IsUndamaged`). No vanilla shield has it. At 0 HP the item is removed, so there is no broken shield to show. See `docs/art-pipeline.md` (X2ShieldFactory).

## EMP and item upgrades

- [V code] Weapon component `EMPDamage` adds to HP damage on `EMPVulnerable` units (MARS, cyberdrone, servitor, sentry gun, all Androns) and ignores every resistance.
- [V code] A unit holds one ability per ability name (`GCAbilitySystem.UpdateAbilities`): two `GCAbilityDefinitions` with the same `Name`, for instance `Regenerate HP` from a suit and from a module, do not add up; the last one wins.
- [V code] `UpgradeItemsEffect` converts only the exact `From` item. A new item that should be upgraded by a vanilla project needs its own entry there. When it runs, it also removes every order in work whose effects deliver the `From` item (`DeltaItemEffect`), and the hours are lost: a long project must not deliver an item that a later project upgrades.
- [V] An interceptor's Engine and Reactor slots are `Hidden` and already filled; the player cannot fit anything there. Such an item changes only through `UpgradeItemsEffect` (vanilla: the engine projects). To upgrade one aircraft type only, give its profile an item of its own in that slot. The Reactor slot holds `armor_passiveregen` (armour repair) on every aircraft, UFOs too.
- [V code] EMP is HP damage, never stun (`SingleTargetDamage.cs:228-231`). It also hurts alien machines.
- [V code] `damageLocation` unset (`Value: null`) = the game rolls a body part and multiplies direct, stun, suppression and EMP by its x0.5 to x1.5; `"everywhere"` (`IsSet: true`) is always x1. Armour damage is not scaled, and worn armour and resistance do not read it (only a shield does). Set it wherever a text promises a fixed number.
- [V code] Order of one hit (`SingleTargetDamage`): resistance by the clip's damage type, then armour minus penetration, then EMP on top. The armour loses `ArmourDestruction` after the hit it was read for.
- [V code] A blast of `explosionRange` r reaches tiles up to r tiles away. The centre takes all, a tile at distance d takes 0.5 + 0.5 x (1 - (2 x floor(d) + 1) / (2r)) (`ExplosionSlot.cs`, `FlatExplosion.cs`). Blast damage has no 50-150 % spread.
- [V code] All tiles of one `spawnInExplosion` entry become one effect entity per floor. An `ExplosionDamage` with target `Effect` on it goes off once, in the middle of the footprint, not once per tile. For several blasts use one entry per blast, each with its own child template and its own `Priority` (recipe: `docs/design/slice-8-handoff/scouts.md`, section B).
- [V code] An environment effect with `Priority` removes another one with equal or lower priority from its tile (`SpawnExplosionEffects`).
- [V code] An environment effect **without** a `Priority` component shares its tile with every other effect, removes none and is removed by none. Parent `masters/blueprints/simple/minimal.json`; `effect.json` already carries Priority 0.
- [V code] All tiles of one `spawnInExplosion` entry become **one** entity with a common footprint: its own blast happens once, in the middle. The entity itself stands at the centre of the parent blast, only the footprint lies on the tiles, also for a single tile: its prefab needs `SimplePrefabFootprintVisualization` (`ExplosionDamage.cs:404-429`). Several separate blasts need one entry each, with child templates of different `Priority`. With `Quantity` the first tile of the list (the rim) is always taken, the rest are random.
- [V code] Countdown trigger (`$t` 124): only one per blueprint, all share one `Turns`. An effect born during a round end is not counted in that round end. A countdown that ends in a blast exists nowhere in vanilla [?].
- [V code] `SpawnStyles` needs `SpawnAsGas`, or a spawn is refused on tiles where a unit stands. The AI's wish to throw = `AIWorth` x rounded radius x `Chance`: a radius up to 0.5 rounds to 0, 0.6 still reaches one tile only.
- [V code] The AI avoids an effect tile only if the effect has a movement trigger with a `SingleTargetDamage` (`HazardLayer.cs`). The field `morale` counts there and is never applied to anybody. Keep it at 40 or less: above that the AI treats the tile as one it may not stop on.
- [V code] Building parts take 25 % of kinetic, 34 % of shock and chemical, 100 % of energy and 200 % of thermal damage (`masters/blueprints/simple/simple.json`); UFO walls take 1 % of kinetic. Most walls have 25 HP.

## Special enemies

- [V] The Symbiote (`biter`) kills itself after 3 round ends (`EnvironmentEffect` with `KillEnvironmentEffect`). A child of it that should stay must replace `EnvironmentEffect`.
- [V code, offline proof] Two `DeltaSpeciesDamageModifiersEffect` in ONE project: only the last counts. The effect copies the component, changes the copy and adds it, and an Add waits until the project has finished. `_xo_next` repairs it in code (`SpeciesBonus.cs`); without that code put one such effect into a project. Two projects in the same moment lose nothing.
- [V code] The AI uses mind control on any actor that has the abilities, `PsionicStrength` > 0 and `DamageEquivalance` > 0. No behaviour is tied to the ranks `alpha`, `elite` or `general`.
- [V code] A Servitor child inherits a kinetic death blast and `Auto Heal` for friendly organic units near it.
- [V code] `Auto Heal` never heals its owner. `Regenerate HP` (118) does, at the end of the owner's turn, for any unit with hit points (no species or `Healable` check). An armour or module gives it to its wearer through `Modifiers` (`GCAbilityDefinitionsComponent`, vanilla `colossus^automed`); not seen in game on a machine.
- **Turning has no per-unit cost** [V code `TurnAct.cs`]: 1 TU per 45 degrees for everybody (`TIME_UNIT_ROTATE_45`), and a unit of the AI player turns free of charge when it shoots (`IsFreeTurn`). A "slow turret" needs code. In data only sight and shield depend on facing.
- **`VisionAngle` is half of the view cone** in degrees (default 45, so 90 in all) [V code `LineOfSight.cs`].
- **A loadout item may carry a chance** [V code `ChanceItemRequestStrategy`; seen in a live test 2026-12-24]: `{"Chance": 0.3, "Strategy": {"$ref": ..}}` in its `ItemRequest` leaves it out in 7 of 10 spawns, without a log line. Most vanilla Sebillian and Wraith grenades have it: whoever swaps the item in a copied loadout keeps the chance. For "always" write the plain `{"$t": "ItemRequest", "$valuereference": ..}` of the neighbours.
- **`RandomInt` in a crew file leaves out its maximum** [V code]: 1 to 3 gives 1 or 2. Every entry rolls for itself, so many entries give an average, never "up to 40 % more of the whole crew"; that takes one roll per mission in code (`MoreEnemiesModule`).
- **The game drops whoever finds no free tile in the spawn regions of the map, with a warning nobody sees** [V code `SpawnActorsForPlayer`; G 2026-12-29: 12 of 30 on `ambush_tropical_1`]: a region gives at most its `Number`, and ambush maps have few. Bigger crews need more places.
- **Civilians and local soldiers do not come from the crew file** [V code `AlienGroundMission`]: `TemplateProducers.CIVILIANS_PRODUCER` / `LOCAL_FORCES_PRODUCER` by mission; none on an abduction or a data raid. In a mission both belong to `LOCAL_FORCES`, civilians by rank `civilian`.
- **Vanilla alien grenades sell for $5,000 each.** A copy that only enemies carry has an empty `RecoveredItems` (pattern of vanilla's `_local` items).
- **Vanilla smoke has `AIWorth` 0: the computer never throws it.** With a value it throws smoke on our men whenever that beats a shot; when it makes sense has to be decided in code (`src/Tactics/Throws.cs`).
- **Size of a blast or cloud** [V code `FlatExplosion`, live 27, 13 and 12 tiles]: `Range` n reaches n whole tiles from the centre along the axes (2 = 13 tiles, 3 = 29 on free ground). A shot loses the `AccuracyReduction` of every cloud tile on its line, the tiles of shooter and target included.
- **An off-hand shield covers the front** [V code `SingleTargetDamage.ChanceOfHittingTheShield`]: full `StoppingChance` up to 45 degrees off the front, falling to a fifth of it at 90, nothing behind. It takes the damage before resistance.
- **EMP damage ignores armour and resistance** and touches only units with `EMPVulnerable`: a little of it on an alien gun makes it an anti-machine gun without making it stronger against soldiers [V code; `tools/xo_hulls.py`].

## Aircraft and unit projects

- [V code] `aircraft/profiles/xenonaut/*.json` (this folder only, no subfolders) is read into the campaign's `AircraftRequisition` at campaign start. `StartBuildAircraftEffect` takes the **first** profile whose `XenonautAircraftType` equals its `AircraftType`. A new airframe therefore needs its own value in `data/common/enums/xenonaut_aircraft_types.json`; with a shared value the vanilla project may build the new aircraft. The value itself is the shown name when no language row exists.
- [V] Weapon slots of interceptors are **pairs**: `SerializedLinkID` + `SerializedLinkTargeting` (`InventorySlotPairLink`) join two slots, and `PairedSlotAircraftEquipmentWidthPq` counts the width of both. So a pair holds one Full or two Half weapons. Removing both link components gives two independent slots.
- [V] A full weapon uses 2 `EquipmentUsage`, a missile 1. The airframe's `EquipmentCapacity` is 4. Raise the capacity on one airframe instead of lowering the usage of every weapon.
- [V code] The hangar picture and its equipment layers are found by the file name of `Portrait`, not by aircraft type.
- [V code] `GenerateAndRecruitActorEffect` fills the default loadout from the stores of the building base at once. Items the unit needs must be delivered by an earlier effect of the same project. Any `KeyedCounter` key works; it is created on first use.
- [V code] `RecoveredBody` on a **strategy** actor replaces the one of its GC actor (`StrategyToGCMissionStartParameters.SetupCombatant`; vanilla: `vip_journalist`). So several units can share one GC actor (found by species / group / rank) and still leave different wrecks. `Expense` on the strategy actor = monthly upkeep.
- [V code] `RangeComparisonOperatorPq` compares one field of a range component with a number: `ComponentType` (full type name), `RangeFieldType` `Value|Minimum|Maximum`, `ComparisonOperatorType` `GreaterThan|LessThan|EqualTo|...`, `Value`. Inside the slot rule of an item it can tell units of one rank apart by `Common.Components.UnmodifiedHitPoints`. Vanilla does not use it; form taken from the class [?].
- [V code] A new aircraft needs its pictures under **one file stem**: battle icon `ui/aircombat/combatants/ac_combatant_<stem>.png` (also the key for `ui/aircombat/aircraft/ac_combatant_<stem>^000..100.png`, health in steps of 10, rounded down), `Portrait` `ui/aircraft/portrait/normal/<stem>.png` (key for `ui/aircraft/equipment/<item>^<stem>^<default or engine>.png`). While under construction only the portrait is drawn, without layers.
- [V code, crash seen in game] A plane in the state UnderConstruction must be linked to the project task that builds it (`StartBuildAircraftEffect` does it). `AircraftOverviewController`, `AircraftInfoController` and `XenonautAircraftController` ask for `Constructor()` and throw without it. In a test start the project; do not call `BuildAircraft`. The full list of what a new aircraft needs: `docs/design/slice-7-handoff/code.md`.
- [V code] Crash without its picture: `GeoscapeIconID` (`ui/geoscape/ufo_icons/<id>^normal|inverted.png`), `BuildingSprite` (both orientations), `ACUIPortrait` of an air weapon.
- [V code] **A mod cannot add language rows.** An extra csv in `locales/` counts as a further language whose new rows are ignored, one at vanilla's path replaces all 10,000 rows (`XenonautsMain.LoadLocalizationFiles`). Where the game prints an enum value (aircraft type), choose the value so that it reads well.
- [V] A weapon slot needs no partner: `PairedSlotAircraftEquipmentWidthPq` with `Width` Full or Half and no `SerializedLinkTargeting` (vanilla's Angel has two half ones). A profile lists its slots twice with the same count: `InventoryTemplate` (with items and rules) and `TemplateRelationships` (bare).
- [V code] The cargo of ALL aircraft of a shot-down alien squadron ends at the leader's site (`AlienSquadronSystem.OnAlienSquadronCrashed`): more escorts mean more loot.
- [V code] What a UFO carries is in its profile, `InventoryTemplate` -> `Value` -> `TemplateRelationships` -> slot `Cargo` -> one entry per item with `Quantity`. It is filled when the UFO is made, so a patch reaches running campaigns for new UFOs only, and it is paid in full when the site is won. Props of a map can pay as well (`RecoveredItems` on the blueprint), unless they are destroyed.
- [V] Squadrons of a mission: `data/strategy/mission_definitions/<family>/<name>.json`, `Participants` ... `Elements` = weighted squadrons, each a list of producers (`data/strategy/template_producers/`), the first one leads. `"ST-::-x.json"` with `$t` `ar_ITemplateProducer` is such a producer and not a template.
- [V code] Only air superiority missions chase our squadrons, and they skip any squadron with a dropship in it (`AirSuperiorityMission.IsValidTarget`).
- [V code] Air damage: `max(0, damage - max(0, plating - penetration))`. The first cannon (4, penetration 1) does nothing to a Destroyer (plating 20).
- [V code] The plane in a fight is a flat picture on the prefab. `ACSelectionSystem.SetupAircraft` runs once per plane and is the place to swap it. The fight loads no assets of its own: ask for them in `GetRequiredAssets(Section.Strategy)`; `Section.AirCombat` is never asked.
- [V code] `ACAttackMode` `AllEnemies` fires at one enemy per reload in a fight flown by hand (the first shot starts the reload, `CanCast` refuses the rest) and at all of them in auto-resolve. To spread fire in both, use `RandomEnemy` with a short reload. `TargetEnemy` fires only at the plane's own target, and every move order clears that target (`ACDestinationSystem`): use `TargetOrClosestEnemy` for whatever must work while the player flies away. A weapon is silent while afterburner or retreat is on unless its ability has `CastWhileAfterBurnerActive` / `CastWhileRetreatActive`.
- [V code] Air projectiles: `ACFuel` is the life in seconds; `ACSpeed` 0 is safe and gives a mine; they die at the first hit; `ACTurnSpeed` maximum above 0 makes them homing. `ACTargetModeS` filters targets only by hand: auto-resolve ignores it and has no missiles.
- [V code] Hangar layers are drawn in the order of `data/strategy/enums/aircraft_equipment_identifiers.json`; vanilla's weapons stand before `fuselage`, so insert a new weapon there and do not append it. A layer without a picture is skipped.
- [V] `aircraft_lance_tier3` upgrades only `weapon_lance_1`. A new step in the middle of an upgrade chain needs a patch on the next step.
- [V code] A shot-down aircraft is not lost: it goes home as `Replacing` (`AircraftMeta.CanBeReplaced`).

## Squadrons and the air fight (2026-12-22; from code and prefabs, not seen in game)

- [V] A formation has three places (odd squadron) or two (even). They sit in the map prefabs `aircombat/maps/{default,ambush,tutorial}`; one aircraft too many throws a null reference. Fights by hand, redeployment and auto-resolve all get them from `StrategyToACMissionStartParameters.CreateFormationsAndSpawnPointsForPlayer`.
- [V code] `StrategyConstants.SQUADRON_MAX_SIZE` is `static readonly`: Mono copies its value into a method at the first compile. Raise it in `OnWorldCreate(Strategy)` (before the windows run) and replace the read in the two gates by a transpiler.
- [V code] Windows hang pooled cards into `memberInfoContainers`; on screen the order is 1, 0, 2. Copy the empty places before the first `OnEnter`.
- [V code] `AirCombatElement.SELECTION_INPUT_MAPS` has three entries and is read for every own aircraft at every key press: a fourth aircraft throws there.
- [V code] **Endless war is the exception to "timelines are fixed at campaign start":** `EndlessWarSystem` creates a random template of `template/strategy/timeline/endless_war_pool/` anew for every wave (10 to 14 days apart), so a patch there should reach running campaigns with the next wave.

## Base building (2026-12-22; from code, not seen in game)
- `BuildingGridInBoundsPq`, `...MutualExclusivityPq`, `...AdjacencyPq` test the building in the hand of the open build screen (`ConstructBuildingElement.TargetBuilding`), not the one passed in. `CanConstructBuildingSlow` throws when that screen is closed, also with `ignoreAfford`.
- A building without construction: `Create`, `AddBuildingGrid`, `AddOrientation`, `AddPosition`, `AddRotation`, `LinkToBuildSite`, trigger `GoTo` with `Enabled`. No price, no popup. `GoTo Constructed` (start base) then enables it only if the power suffices, else it stays `Disabled` and does not count as a hangar.
- Start base: grid 6x6, 13 cells used, room for 10 more hangars; power 160, 150 used, a hangar needs 10. So a player can run **one** more hangar before he needs a generator.
- Windows with `ForceOpen` (list in `StrategyConstants`, `NotificationID`) open by themselves: UFO detected, mission detected, squadron intercepted UFO, aircraft arrived. Auto-resolve runs two simulations, 20 s of real time at most each, then the UFO "escaped".

## Guns and their first clip (2026-12-22; from code, not seen in game)

- [V code] `GCItemMeta` `Reloadable` only controls reloading and taking a loaded clip out by hand. Without it the gun still starts loaded, is saved loaded and can be dropped and picked up; no vanilla gun with a clip leaves it out.
- [V code] The first clip comes from the strategy gun's `DefaultAmmo` when the gun is equipped, also through a saved loadout profile. The base does not store `Shots`: every mission starts with full clips.
- [V code] Swapping a gun in the base also swaps the spare clips the soldier carries for the default clip of the new gun, if both clips are in the store.

## Medals, morale and movement (2026-12-22; from code, not seen in game)

- **Tooltips [V code; Placeholder seen in game 2026-12-23].** A project shows its own `TooltipReference`, else that of the first item it makes; an item that of its ground-combat twin (same path), else its own. `ST masters/items/default.json` hands down `tooltip_placeholder.prefab`, which only says "Placeholder"; `tooltip_none.prefab` shows nothing. For plain text add `Name`, `Description` and `TooltipReference` = `NL-::-ui/tooltip/concept/tooltip_concept.prefab` (`$valuetypekey: ar_GameObject`). The stores have no tooltips, the armoury hides `ExcludeFromArmory`.
- **Medals are code, not data [V code].** Eight classes in `XenonautsConstants.Medals.DEFINITIONS`; condition and bonus (+1 to every stat) are in the class. Only the tooltip is a template: `template/common/tooltips/medals/medal_*.json`. A medal type of a mod in a save would need its DLL to load.
- **Points of a medal earned in a mission survive the results [V code].** `CombatMission.ApplyCombatantModifications` writes the components in the order of `XenonautsArchetypes.CombatantCopiedToStrategy`; `MedalsComponent` comes after all stats, so `MedalSystem.OnActorEarnedMedals` adds to values that are already the final ones. Time Units are not copied back at all.
- **Whoever holds a shield cannot vault or climb up** [V `masters/item/shield.json`: a modifier removes `VaultAscending, VaultEqual, ClimbAscending`; live log 2026-12-23: 51 TU for the way round]. All human shields inherit it.
- **No vanilla map has stairs** [V: all 262 maps in `generated_map_groundcombat` and all building blueprints searched, 2026-12-24; ladders and vines as control were found in both]. The stair blueprints (`townsov_stairs_*`, `apartment01_stairs_*`) exist but nothing places them; the `Staircase` slots on boards are sloped roofs. Soldiers reach roofs by ladders, vines and containers, which needs the climb flags in `GCCombatantMeta`; stairs would need none [V code `PathingSystem.CheckStaircaseAndAddFloorTransition`]. A unit without climb flags therefore stays on the ground floor (teleporters not checked).
- **`RoundingType.Round` rounds down** [V code `RoundingTypeExtensions`; live log: 31 x 0.8 = 24]. It is the same as `Floor`.
- **Movement costs are constants in code [V code]:** step 3, diagonal 4, vault 5, climb 8, difficult ground x2. No template can change them per unit. All paths shown to the player, the range display and the movement itself search through `PathingSystem.PositionContext` and pay `PathAction.Cost`.
- **Pinned** = suppression at or above Bravery. **Panic** is only rolled below 50 morale. Losses of morale are reduced by Bravery percent [V code].
- **Immune to mind attacks** = flag `PsionicInvulnerable` in `GCCombatantMeta` (works for any unit) [V code].

## Maps, spawn regions and teams (2026-12-22; from data and code, not seen in game)

- **No generated xenonaut soldiers inside a mission** [G log 2026-12-22 for the exception, V code for the cause]: `ActorGenerationSystem.GenerateActor` gives a portrait to everyone of group `xenonaut` with a combat rating above 0 through `StrategyPortraitLayerManagementSystem`, and `GroundCombatScreen` does not register that system (NullReferenceException). M.A.R.S. templates count too (`CombatRating` 1). Way round: wrap the actor template with `CombatRating(0,0,0)`; the rating is set by rank right afterwards. Aliens and civilians are not touched by this.
- **A conscious, controlled unit that is not on the map** (passenger) must keep its `FieldOfView` component [G log 2026-12-22 for the exception]: `SightSystem` and the AI layer `GroupLOSLayer` read it from every conscious unit in `Controlling()`. Empty it instead of removing it. The way of `ExtractionAct`: `LeaveOnBoard`, `SightingState` Hidden; every other state is turned to Visible when the unit gets an address or a turn begins. Set `TurnStatus` Finished, or Tab finds it. Full list of listeners: `docs/design/big-machines.md` [V code].
- **Dropships** [V]: blueprints `common/dropships/exports/<ship>`; region `extraction` = their floor. Skyhawk and Dragonfly are 3 tiles wide inside and at the open end, flat floor. Pegasus: 7 wide inside, front door 3 wide, automatic, shut at the start.

- [V] Built maps are readable: the bundle `generated_map_groundcombat` holds `map/groundcombat/authored/release/**/<map>.json`. Components sit in `ComponentMatrix`: value `k` of `ComponentAliases` belongs to the entity ids in `ComponentIndicesV2[k]`, stored as differences. The player's region is not in the map but in a parcel it places (`dropship_master*`, `spawn_area_interior`, `alien_orbital_spawnzone`).
- [V code] **No free spawn point left = the unit is left out**, with a warning only (`SpawnActorsForPlayer`), no crash. AI units fall back from their `Target` to `General`, then to any region of their player; our soldiers do not.
- [V] Alien spots per alien base map (counted in the room files, leanest layout): small 116 to 187, medium 143 to 156. There is no large map: a large base uses the medium ones.
- [V code] **Base defence**: every squad of the raiding crew (`squadGuids`) breaches one room of ours and may only stand there (region General, 13x13 tiles, about 110 or more free of furniture). Units without a squad all take the first breached room in the list until it is full, so they stand together in one room.
- [V code] A parcel variant with `DropshipID` is chosen by the team's dropship type. A team without one (both teleporters) gets a random type out of those the map allows.
- [V code] The seats of a strike team or dropship are the list `StrikeTeamSlotPreferredPositions` in **`TemplateRelationships`**. `InventoryTemplate` repeats them as a description. A child file without its own `TemplateRelationships` uses the parent's seats.

## Units on several tiles, hidden riders (2026-12-22; from code, not seen in game)
- `{"tiles":[x,floor,z,width,height,depth],"$t":"FootprintProfile"}` in half tiles from the middle; 3x3 = `[-2,0,-2,5,1,5]`. The board takes it for units too, but rotates it with the unit (ragged at 45 degrees), and `PathingSystem` tests only the middle tile and finds the unit's own other tiles occupied.
- **The black map border is made of real tiles [V, and seen in our own live picture `art/xo_live/marks_body_and_map_edge_9c.png`]:** three rows of `Playable.False` + `Impassable` (`blueprints/common/common/export/shroud_outerborder_*`) that keep the ground's `Walkable`. Code that puts something on tiles must ask for `Playable.False` as well; two rows lie under the striped floor (what is put there stays unseen), the third shows it on pure black.
- `Board.StepOff/StepOn(entity, slots, natures)` takes a unit off the board and back without any event: usable around a path search.
- A GC actor template with its own `Name` is found by that name on the strategy unit (`CombatantTemplateKey`: folder species/group/rank, file name). Inside a mission a loadout must use `CreateItemRequestStrategy`; the vanilla vehicle loadouts use `GeoBaseItemRequestStrategy`, which needs a base.
- A strategy unit whose size differs needs an own **rank** folder with its own GC actor: `FootprintProfile` is not among the components copied from the strategy actor (`CombatantCopiedToGroundCombat`), and a `NameFormatter` name such as `Mastiff-1` never equals a file name, so the lookup by name falls back to `default` [V code]. Slot rules by rank (turret masters, mech guns) must then name the new rank too.
- A unit without `OnBoard` keeps only what is added again: `LeaveOnBoard()` drops Address, Direction and Footprint. Address + Direction + FootprintProfile makes the board build a footprint again; much code loops over `Footprint()` without a null check, so a hidden unit needs an empty one.
- Every item entity has its own `Ability.Metadata`; `FaceToUse = false` there stops the turn before a shot for that weapon only. The dictionary is rebuilt on loading.
- **Own model with own clips on a hidden vanilla unit** (from code): a child object with its own Animator and a manual `PlayableGraph`, evaluated in `LateUpdate`, does not disturb the unit's Animator. `forceRenderingOff` hides the vanilla renderers; the game only touches `enabled`.
- Speed of one unit: divide `deltaTime` in prefixes on `MoveAnimationAct.UpdateActive`, `TrySuspend`, `TryInterrupt` for that actor. `CombatantAnimations.speedMultiplier` belongs to an animation set shared by all units with that weapon, and is exchanged with the weapon. A turn takes 0.05 s per 45 degrees (`TurnAct`, private `_animation.Speed` after `OnActivated` changes it). Every single shot passes `FirearmAbility.FireProjectile`.
- **Own buttons on the soldier panel** (from code): `GCUsablesItemFragment` (grenades, flare) is opened for every selected unit, vehicles too, where it is empty: 4 x 2 cells left of the weapons. A second `UILayoutController<GCOperationButtonController, GCOperation>` on its `ContainerOperations` with `CONTROLLER_PROTOTYPE` adds buttons without touching the game's list. The order is any `IOperationAction` (`Execute`, `IsBlocked`); `IHasTooltip` fills the line above the panel. The buttons come from a pool: remove everything of yours on release. In deployment the mode is `DisplayOnly`.
- **Room to drive:** the pathfinder lets a unit with `Crushing` go through crushable objects, so a count of free squares must do so too.
- `AddFootprintProfile` on a living unit makes the board recompute its tiles at once.
- Sight of a unit = its cone plus the one tile of its address, whatever its footprint (`SightSystem.CalculateFieldOfView`); the fog darkens every pixel over other tiles, bodies too. A unit on several tiles needs its own ones added there and in `CalculateIsAddressVisibleFor` (read in code; the dark rear was seen in game). That method is not only about where the unit stands: suppression asks it with the shooter, 360 degrees, but a point on the flight path as `source` (`FirearmConflict`), so a hook there must compare `source` with the address of the unit.
- **Armour and direction** (from code): all single-target damage ends in `SingleTargetDamage.HandleInterveningArmourDamage`, for the worn armour and for a shield. `conflict.AttackerAddress` is the attacker's place; the report's origin is the blast. Effects (fire, gas, mines) use the ability key `NOT SET`.

## Loadout slots and armour effects (2026-12-23; from code and a crash log)

- `InventorySlotsLink` in a loadout **replaces** the parent's list: a loadout that lists only `slot_armor` and `slot_primary` has no second weapon slot, whatever its parent has.
- Every armour under `ST-::-masters/items/armour/xenonaut.json` inherits an `InventorySlotAddEffects` that unlocks the wearer's `Secondary` slot. Without that slot, changing the armour in the armoury closes the game. Give the loadout `slot_secondary`, or the armour `{"$content": [], "$t": "InventorySlotAddEffects"}`. The validator warns.
- An exception while an item request is processed always ends the game (`ItemRequestSystem.ProcessItemRequests` -> `ExitGame`).

## Xenopedia pages (2026-12-22; from code, data and prefab, not seen in game)
- A page is `template/common/xenopedia_entries/<name>.json` with the parent `NL-::-masters/xenopedia_entry/xenopedia.json`. It names its project (`ProjectPq`, `Finished`, `Unlocks`); the project does not name the page. New pages need an empty `LocalizableGUID`, or the master's translation replaces the text.
- `XenopediaParent` must be an existing page, normally `NL-::-xenopedia_entries/categories/category_*.json`: the game looks it up with `Single()`, and a missing one breaks starting and loading.
- `Portrait` is drawn at 750x876 (vanilla 1500x1750) and stretched to that; the middle 750x750 is visible.
- `XenopediaMeta` `UnlockNotification` (default) opens a window and marks the page read; with an empty value there is no window and it stays unread in the list.
- The research list is sorted by `SortOrder` (low = top), then by name. Vanilla's masters go from 20 (longest) to 150 (autopsies).
