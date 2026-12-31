# From the armour agent: ids (final, files exist in mods/_xo_next)

| | Alphawolf Armour | Ripper Battlesuit | Hardened Plates (belt insert) |
|---|---|---|---|
| Item (GC and ST) | `item/armour/human/xenonaut/xo_alphawolf` | `item/armour/human/xenonaut/xo_ripper` | `item/weapon/module_insert_tier4` (vanilla, patched) |
| Engineering project | `xo_armour_alphawolf` | `xo_armour_ripper` | `xo_hardened_plates` |
| Gate research | `xo_armour_alphawolf` | `xo_armour_ripper` | `xo_alloy_hardening` |
| ArmorID | `guardian` | `colossus` | - |

**For the C# engineer: `mods/_xo_next/assembly/common/kit_layouts.json`** (not edited by me)
- In the rule with `"layout": "medium"`, append to `match`, after `"item/armour/human/xenonaut/xo_direwolf"`: `"item/armour/human/xenonaut/xo_alphawolf"`
- In the rule with `"layout": "heavy"`, append to `match`, after `"item/armour/human/xenonaut/colossus_v2"`: `"item/armour/human/xenonaut/xo_ripper"`

**For the research tree:** the three gate projects must exist under exactly these names. Until then validate reports one error for each.

**For the outfit artist: the prefab textures are the vanilla Guardian and Colossus ones, nothing else.**
- Alphawolf: one material `xenonaut_guardian` for suit and helmet, in every variant (plain, Heavy Armour, jetpack, male, female). The jetpack has its own material `jetpack`. Same setup as Direwolf, whose `looks.json` entry replaces `_MainTex`.
- Ripper: one material `xenonaut_colossus_erik` in every variant. Textures: `_MainTex` `colossus_clr`, `_BumpMap` `colossus_nrm`, `_EmissionMap` `colossus_emi`, `_OcclusionMap` `colossus_ao`.
- Suggested paths, by analogy with Direwolf: `actor/combatant/human/xo_alphawolf/xo_alphawolf_guardian_clr.png`, `actor/combatant/human/xo_ripper/xo_ripper_colossus_clr.png`.

**Pictures: installed and named by the templates.**
- Engineering projects `xo_armour_alphawolf`, `xo_armour_ripper`: `ST-::-ui/engineering/soldier_armour_xo_alphawolf.png`, `soldier_armour_xo_ripper.png` (also `icon` in `balance/armour.csv`).
- Insert (item and project `xo_hardened_plates`): `GC-::-ui/item/weapon/xo_module_insert_tier4.png`, our own plate instead of vanilla's.
