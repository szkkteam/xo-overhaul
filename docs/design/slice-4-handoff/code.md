# From the C# engineer: ids and fields others need (final)

**Combat droid** (paths under `template/`)
- **Enums, by patch:** add `xo_droid` to `data/groundcombat/enums/armor_identifiers.patch` and to `data/common/enums/ranks.json`. A language row for the rank's short name is optional.
- **GC armour:** `groundcombat/item/armour/mechanical/xenonaut/xo_droid.json`
  - Parent `GC-::-masters/item/armour/armour_mechanical.json`, not `_mars`, which asks for rank `mars`.
  - `ArmorID` `xo_droid`. Slot prerequisite: species `mechanical` and rank `xo_droid`. `RecoveredItems` points to the ST twin at the same path.
  - A thicker plate for MK2 must be a child of this file **without** its own ArmorID.
- **GC actor, one for all MKs:** `groundcombat/actor/combatant/mechanical/xenonaut/xo_droid/default.json`
  - Parent `GC-::-masters/actor/combatant/mechanical/xenonaut/vehicle.json`. `BodyID` mechanical / xenonaut / default / default.
  - `Rank` `xo_droid` must be set, because the master says `mars`.
  - `GCCombatantMeta` `Move,Turn,Interact,EMPVulnerable,PsionicInvulnerable,InvisibleInventory,InjuryImmune`, without `Crushing`.
  - `RecoveredBody` (Dead and Unconscious) with his own wreck item.
- **ST actors:** `strategy/actor/combatant/mechanical/xenonauts/xo_droid_mk1.json` and `_mk2.json`
  - Model them on `mars.json`: `Rank` `xo_droid`, `DefaultArmour` = the GC armour above, own `DefaultLoadoutProfile` and loadout, own `NameFormatter`, counter and `PortraitLayers`.
  - HP and TU of a mission come from here (80 and 120 HP).
  - Built by engineering with `GenerateAndRecruitActorEffect`, as in `vehicle_mars.json`.
- **Guns:** `xo_droid_lmg_ballistic`, `_laser`, `_gauss`, each GC + ST
  - GC Parent is the vanilla hand LMG (`ballistic_lmg`, `laser_lmg`, `gauss_lmg`). Keep its prefab, `Hands` and `ItemAnimationSetID`; never use the MARS gun model.
  - `GCItemMeta` `Reloadable,Integrated,HideAmmoSlot`. Slot prerequisite rank `xo_droid`, because the vanilla one allows humans only. `RecoveredItems` points to its own ST twin.
  - He carries no spare clips: give the gun its own large magazine, the way the MARS LMG handles ammo.
- **Pictures:**
  - Paperdoll: `texture/strategy/ui/paperdoll/armour/xo_droid^default^armour.png`.
  - Wreck: `texture/groundcombat/ui/item/corpse/mechanical^xenonaut^xo_droid^dead^default^default.png`, and the same with `stunned`.

**Five serums** (build like `xo_serum_dense_nerves`, item and engineering project both named `xo_serum_<id>`, $40,000; the ids are final)

| id | Name | Gate | Cost | Site | Effect | Drawback |
|---|---|---|---|---|---|---|
| `calm_mind` | Calm Mind | `xo_genome_psyon` | 2 `corpse_psyon` | Brain | +10 Bravery | -4 Reflexes |
| `closed_mind` | Closed Mind | `xo_genome_psyon` | 2 `corpse_psyon` | Brain | immune to mind attacks | -5 Accuracy |
| `spring_legs` | Spring Legs | `xo_genome_mantid` | 2 `corpse_mantid` | Legs | +4 Time Units | -5 Strength |
| `compound_eyes` | Compound Eyes | `xo_genome_mantid` | 2 `corpse_mantid` | Eyes | +2 tiles of vision, +6 Reflexes | -6 Accuracy |
| `iron_will` | Iron Will | `xo_autopsy_praetor` | 1 `corpse_xo_praetor` | Brain | +15 Bravery | -3 Time Units |

- All five are in `mutations.json` and work as listed (`closed_mind` sets the flag `PsionicInvulnerable`).
- **Surgery suite:** my code will ask whether the project `projects/research/xo_surgery_suite` is finished. It needs no reward item, only this exact file name. Then: 70 % health after an injection instead of 45 %, so no infirmary, and one site may carry a second mutation.

**Done from the other files** (slice 4 code complete, DLL 1.6.1)
- `looks.json`: Praetor, Gundrone and droid textures from art-units.md. MK2 gets the droid body and textures through its inherited ArmorID. The Gundrone shell is painted even if it appears after the body.
- `kit_layouts.json`: Alphawolf = medium, Ripper = heavy.
- Running campaigns: nothing to list. CatchUp reads the folders `aircraft/profiles/xenonaut` (top level only) and `loadout_profiles`, so the three H4 airframes and both droid profiles are added at load.
- Praetor: found by species `brute` and rank `general`. **No other Brute may ever get rank `general`.**
- `looks.json`: Alphawolf and Ripper textures from art-armour.md. Their templates must keep the ArmorIDs `guardian` and `colossus`.

**Module switches** (`assembly/common/modules.json`): new `praetor` and `medals`. Off = vanilla, details in NOTES.

**For texts (Xenopedia, README):** medal and ability texts come from `assembly/common/medals.json`; do not write tooltip overrides for medals, the code fills them.
