# Scout C (slice 5 spec items 8, 9, 11 asset part)

Paths are relative to the workspace root `C:/workspace/xenonauts-mods/`. Tags: [V] read from file, [V code] read in `reference/decompiled/`, [?] not verified.

## 8. Ammo: large magazines, and a weapon with no clip

**Droid LMG (mod).** `mods/_xo_next/template/groundcombat/item/weapon/xo_droid_lmg_ballistic.json` [V]
- Parent `GC-::-item/weapon/ballistic_lmg.json`; `CompatibleAmmo` `["xo_droid_lmg_ballistic"]`; Damage 50; ArmourPenetration 15.
- `GCItemMeta` `"Reloadable,Integrated,HideAmmoSlot"`.
- Ammo `mods/_xo_next/template/groundcombat/item/ammo/xo_droid_lmg_ballistic.json` [V]: `AmmoStandard` `xo_droid_lmg_ballistic`, `Shots` 150/150, `Weight` 1/1. Only the ballistic one was read; gauss and laser follow the same shape [?].
- Droid weapon sits in the `Integrated` slot via `InventorySlotAddPrerequisites` (Rank `xo_droid`).

**MARS LMG (vanilla).** `reference/vanilla/template/groundcombat/item/weapon/vehicle_lmg_ballistic.json` [V]
- Parent `GC-::-masters/item/weapon/weapon_primary_vehicle_marsares.json`; `CompatibleAmmo` `["vehicle_lmg"]`; Damage 35.
- Ammo `reference/vanilla/template/groundcombat/item/ammo/vehicle_lmg_ballistic.json` [V]: `AmmoStandard` `vehicle_lmg`, `Shots` 100/100, `Weight` 1/1. Siblings `vehicle_lmg_{gauss,laser,plasma}` inherit it.
- Other large-magazine precedent: `reference/vanilla/template/groundcombat/item/ammo/alien_servitor_cell.json` `Shots` 999 [V].

**Weapon with no clip (vanilla precedent).** `reference/vanilla/template/groundcombat/masters/item/weapon/weapon_primary_alien_melee.json` [V]
- `GCItemMeta` `"Reloadable,ForceGibs,NeverGibs,HideAmmoSlot"`; no `CompatibleAmmo`; `InventorySlotsLink` list is empty (`"ManyLinkTemplates": {"Xenonauts.Common.Components.Item.InventorySlotsLink": []}`).
- Same in `.../masters/item/weapon/weapon_secondary_alien_melee.json` [V]. Children: `alien_biter_melee.json`, `alien_brute_melee.json`, `alien_reaper_melee.json`, `alien_zombie_melee.json` [V].
- Grenades (`reference/vanilla/template/groundcombat/masters/item/grenade.json` children such as `grenade_frag.json`) carry no `CompatibleAmmo` either [V].

**What the code does.**
- `reference/decompiled/Assembly-CSharp/Xenonauts.GroundCombat.Events/ConflictResolutionCommand.cs:103`: the "not enough ammo" check runs only when `abilitySource.CompatibleAmmo().Any()` [V code]. No `CompatibleAmmo` means no shots check.
- `Xenonauts.GroundCombat.Factories/GroundCombatArchetypes.cs:91`: `RequiresAmmo` = `ReloadCostComponent` + `CompatibleAmmoComponent` [V code].
- `Xenonauts.GroundCombat.Components/GCItemMetaComponent.cs:13-19`: Reloadable=1, Integrated=4, HideAmmoSlot=0x40 [V code].
- `Xenonauts.GroundCombat/GCWeaponSystem.cs:120`: `CanReload` fails with `ACTION_NOT_RELOADABLE` when the item is not `Reloadable` [V code].
- Reload button and ammo UI: `Xenonauts.GroundCombat.UI/GCItemFragment.cs:101-103` gives `AmmoSlot = None` when the item has no inventory slots, and `:379` hides the ammo box for `HideAmmoSlot` [V code]. Enabling reload hangs off the ammo slot listeners (`:149`, `:210-212`) [V code].
- Conclusion [V code + V data]: a hand weapon with no clip needs no `CompatibleAmmo` and an empty `InventorySlotsLink` (the melee pattern) to have no reload button and no ammo box. The firearm masters' slot chain (`masters/item/weapon.json` gives `InventorySlotType` Primary/Belt/Backpack) was not traced to the Ammo child slot [?].
- AI: `Xenonauts.GroundCombat.AI.Layers/AttackLayer.cs:171` checks `IsRequiringAmmo()` (meta `ConsumesAmmo`). The only writer seen is `Xenonauts.GroundCombat.Abilities/DetonateAbility.cs:48`; firearm abilities were not checked [?].
- Ammo regeneration: `GCItemFragment.cs:363-372` reads `RegenerateAmmoAbilityDefinition.Regenerate` from ammo `GCAbilityDefinitions` and shows it in the counter [V code]. No vanilla or mod file uses it (grep of `reference/vanilla` and `mods/` empty) [V]; the JSON token is [?].

## 9. Armour

**Buzzard (mod).** `mods/_xo_next/template/groundcombat/item/armour/human/xenonaut/xo_buzzard.json` [V]
- Parent `GC-::-masters/item/armour/armour_xenonaut.json`; `ArmorID` `warden`; HP 12; Weight 4; `Modifiers` +6 `UnmodifiedTimeUnits`.
- No jetpack component in the suit itself [V].
- Strategy project `mods/_xo_next/template/strategy/projects/engineering/xo_armour_buzzard.json` grants ST `item/attachment/module/simple/warden^jetpack.json` [V].
- Vanilla `reference/vanilla/template/groundcombat/item/attachment/module/simple/warden^jetpack.json`: ArmorID prerequisite `warden` [V].
- The mod's `combat^jetpack` module (`mods/_xo_next/template/groundcombat/item/attachment/module/simple/combat^jetpack.json`) requires ArmorID `combat`, so it does not fit the Buzzard [V].
- Mod NOTES.md:326 confirms the grant of `warden^jetpack` [V].

**Automed on a Colossus child.** `reference/vanilla/template/groundcombat/item/attachment/module/simple/colossus^automed.json` [V]
- Parent `GC-::-masters/item/attachment/human_simple_module.json`; `ModuleID` `extra_armour`; `GCModuleMeta` `ContributeToArmorIdentifier,ContributeToPaperdollIdentifier`.
- Fit prerequisite: slot owner has `ArmorID` = `colossus` (ComponentPq) AND carrier species `human` (BodyIDPq) [V].
- Effect: `Modifiers` adds `GCAbilityDefinitionsComponent` "Regenerate HP" `Regenerate` 3, `ReduceStun` 3 [V]. A module can carry the effect alone.
- Consequence [V]: a Colossus child keeps automed only if it keeps `ArmorID` `colossus`. A child with its own ArmorID (e.g. `xo_devastator`) loses automed unless the prerequisite is patched. Automed also contributes to the ArmorIdentifier, so the fitted suit's look key becomes `colossus_extra_armour`.
- Vanilla `colossus.json` `ArmorID` `colossus`, HP 50, Weight 60, APR reduction 20 [V].

**Exosuit (vanilla) for three children.** `reference/vanilla/template/groundcombat/item/armour/human/xenonaut/exosuit.json` [V]: Parent `masters/item/armour/armour_xenonaut.json`; `ArmorID` `exosuit`; HP 34; APR reduction 20; Weight 10; Name "Vanguard Armour".
- Body prefabs (asset index, [V]): `prefab/groundcombat/actor/combatant/human/xenonaut/exosuit^default^default.prefab`, `exosuit_jetpack^default^default.prefab`, `exosuit_extra_armour^default^default.prefab`, `exosuit_extra_armour_jetpack^default^default.prefab`.
- Strategy paperdoll (asset index, [V]): `texture/strategy/ui/paperdoll/armour/exosuit^default^bodysuit.png`; `texture/strategy/ui/paperdoll/armour_mask/exosuit^default^bodysuit_mask.png`; `texture/strategy/ui/paperdoll/armour/exosuit_extra_armour^default^bodysuit.png`; `texture/strategy/ui/paperdoll/armour_mask/exosuit_extra_armour^default^bodysuit_mask.png`; visor module layer `texture/strategy/ui/paperdoll/armour/modules/exosuit_sentinel_helmet^default^visor.png`.
- Portraits (asset index, [V]): `texture/strategy/ui/portraits/torso/exosuit^default^torso.png`; `texture/strategy/ui/portraits/torso/exosuit_extra_armour^default^torso.png`.
- Corpse (GC, [V]): `texture/groundcombat/ui/item/corpse/human^xenonaut^exosuit^dead^default^default.png`, `...^stunned^...png`.
- No collar, helmet or visor layers exist for exosuit (the Warden has them) [V].
- Vanilla modules: `exosuit^jetpack.json` prerequisite ArmorID `exosuit` [V]; `exosuit_sentinel_helmet.json` ModuleID `visor`, ArmorID `exosuit` [V]; `exosuit^extra_armour.json` contributes ArmorIdentifier, Portrait, Paperdoll, all identifiers [V].
- Consequence: a child with ArmorID `exosuit` inherits all layers above. The Sentinel Helmet and the jetpack are modules, not built into the body; "built in" in spec section D needs a child-level change [V data]. A child with a new ArmorID needs its own files under that key [V NOTES.md:325].

## 11. Texture and material names (UnityPy, `tools/art/unity_extract.py prefab ... --all`)

Nothing written under `art/_reference/extracted/`; the extractor printed to stdout only.

- **servitor**: `prefab/groundcombat/actor/combatant/servitor/default/servitor^default^default.prefab` [V]. `SkinnedMeshRenderer` mesh `drone_MESH`, 7 bones, root `body`, 10644 tris. Material `servitor` (`<Standard>`): `_MainTex` `gun_drone2_clr` 2048 DXT1; `_BumpMap` `gun_drone2_nrm` 2048 DXT5; `_EmissionMap` `gun_drone2_em` 1024 DXT1. No AO or spec map.
- **alpha (Reaper)**: `prefab/groundcombat/actor/combatant/reaper/default/alpha^default^default.prefab` [V]. Mesh `reaper_alpha`, 44 bones, root `Bip001`, 17954 tris. Material `reaper_alpha` (`<Standard (Specular setup)>`): `_MainTex` `reaper_alpha_clr` 1024 DXT1; `_BumpMap` `reaper_alpha_nrm` 1024 DXT5; `_OcclusionMap` `reaper_alpha_ao` 1024 DXT1; `_SpecGlossMap` `reaper_alpha_spec` 1024 DXT5.
- **biter**: `prefab/groundcombat/actor/combatant/biter/default/biter^default^default.prefab` [V]. Mesh `bitermesh`, 54 bones, root `spine_EX`, 14389 tris. Material `biter_clr` (`<Standard>`): `_MainTex` `biter_alb` 2048 DXT5; `_BumpMap` `biter_nrm` 2048 DXT5; `_OcclusionMap` `biter_ao` 2048 DXT1. Note: material name `biter_clr` is not the texture name `biter_alb`.
- **andron_tier2_large**: `prefab/groundcombat/actor/combatant/andron/default/andron_tier2_large^default^default.prefab` [V]. Mesh `andronGuard_mesh`, 69 bones, root `hips_EX`, 24384 tris. One material `andron_guard_blue_dark` (`<Standard>`): `_MainTex` `andron_guard_clr_blue_dark` 2048 BC7; `_BumpMap` `andron_guard_nrm` 2048 BC7; `_EmissionMap` `andron_guard_emission` 512 DXT1; `_MetallicGlossMap` `andron_guard_metal` 256 BC7; `_OcclusionMap` `andron_guard_occlusion` 2048 BC7. A droid paint is a `_MainTex` swap only [V].
- **psyon_powerarmour_purple**: `prefab/groundcombat/actor/combatant/psyon/default/psyon_powerarmour_purple^default^default.prefab` [V]. Three skinned meshes:
  - `psyon_officer_body` (bones 25, root `Bip001 Spine1`): material `psyon_large_red`; `_MainTex` `psyon_officer_clr`, `_BumpMap` `psyon_officer_nrm`, `_OcclusionMap` `psyon_officer_ao`, `_SpecGlossMap` `psyon_officer_spec` (all 2048).
  - `psyon_officer_suit` (bones 38): material `psyon_large_armoured_purple`; `_MainTex` `psyon_officer_suit_clr_erik_purple` 2048 DXT5; `_BumpMap` `psyon_officer_suit_nrm` 1024 DXT5. This is the purple armour.
  - `psyon_officer_suit_helmet` (bones 3): material `psyon_large_armoured_red` (`_MainTex` `psyon_officer_suit_clr_erik` 2048, `_BumpMap` `psyon_officer_suit_nrm`) and `psyon_large_armoured_helmet` (`_MainTex` `psyon_officer_mediumarmour_color` 2048, `_BumpMap` `psyon_engineer_mediumarmor_normal` 2048).
  - Also a `dummy_rifle` mesh with `Default-Material` [V].

## Could not find
- A firearm (non-melee) vanilla weapon with no clip item: in the scan of `groundcombat/item/weapon/*.json`, every gun without its own `CompatibleAmmo` is a child whose parent names one. Non-clip items found are melee, grenades, shields, flare, fists and `c4_charge.json` / `c4_detonator.json` (`Reloadable,HideAmmoSlot,CannotBeActive`, no ammo) [V]. Scan skipped files with BOM errors only where the reader failed; re-scan with `utf-8-sig` gave this list.
- Any vanilla or mod use of `RegenerateAmmoAbilityDefinition` [V].
- The exact firearm slot chain that adds the Ammo child slot [?].
