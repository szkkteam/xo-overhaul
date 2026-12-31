# Outfit artist: slice 5 armour looks

Status: installed in `mods/_xo_next/texture/groundcombat/actor/combatant/human/` (four suits, two jetpacks). `looks.json` is not edited: these entries are yours to add. Sources `art/xo_slice5_armour/`; sheets `renders/trial_sheet.png` (older Paragon) and `renders/paragon_row.png` (current friend-or-foe row).

`looks.json` `material` entries (paths relative to `texture/groundcombat/`). Paragon has its own jetpack (`xo_jetpack_paragon`: silver wings, cyan strip):

```json
{ "template": "item/armour/human/xenonaut/xo_devastator",
  "textures": { "xenonaut_colossus_erik": { "_MainTex": "actor/combatant/human/xo_devastator/xo_devastator_colossus_clr.png" } } },
{ "template": "item/armour/human/xenonaut/xo_sentinel",
  "textures": { "xenonaut_exosuit": { "_MainTex": "actor/combatant/human/xo_sentinel/xo_sentinel_exosuit_clr.png" },
                "jetpack": { "_MainTex": "actor/combatant/human/xo_jetpack_steel/xo_jetpack_steel_clr.png" } } },
{ "template": "item/armour/human/xenonaut/xo_warder",
  "textures": { "xenonaut_exosuit": { "_MainTex": "actor/combatant/human/xo_warder/xo_warder_exosuit_clr.png" },
                "jetpack": { "_MainTex": "actor/combatant/human/xo_jetpack_steel/xo_jetpack_steel_clr.png" } } },
{ "template": "item/armour/human/xenonaut/xo_paragon",
  "textures": { "xenonaut_exosuit": { "_MainTex": "actor/combatant/human/xo_paragon/xo_paragon_exosuit_clr.png" },
                "jetpack": { "_MainTex": "actor/combatant/human/xo_jetpack_paragon/xo_jetpack_paragon_clr.png" } } }
```

For the C# engineer:
- `jetpack` is a second material of the same looks entry (the pack is a `MeshRenderer` inside the `exosuit_jetpack` / `exosuit_extra_armour_jetpack` prefabs, so `SkinBinder.Repaint` should reach it; not proven in game). If it cannot be reached, drop that line: the suits were also checked with the khaki pack. The entry must then still apply when the pack is absent (`Repaint` skips names it does not find).
- ArmorID stays vanilla: `colossus` (Devastator), `exosuit` (the other three). The Devastator keeps the vanilla red visor glow (no `_EmissionMap`).
- The exosuit material has no emission map: visor and cyan lines are painted only.
- In the vanilla `exosuit*` prefabs only `Xeno_Exosuit` (and the jetpack) is active.
