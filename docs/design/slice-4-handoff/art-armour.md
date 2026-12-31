# Outfit artist: Alphawolf and Ripper looks (for the C# engineer)

Textures are installed in `mods/_xo_next/texture/groundcombat/actor/combatant/human/`. Please add to `looks.json` under `material` (paths relative to `texture/groundcombat/`):

```json
{
  "template": "item/armour/human/xenonaut/xo_alphawolf",
  "textures": {
    "xenonaut_guardian": { "_MainTex": "actor/combatant/human/xo_alphawolf/xo_alphawolf_guardian_clr.png" }
  }
},
{
  "template": "item/armour/human/xenonaut/xo_ripper",
  "textures": {
    "xenonaut_colossus_erik": {
      "_MainTex": "actor/combatant/human/xo_ripper/xo_ripper_colossus_clr.png",
      "_EmissionMap": "actor/combatant/human/xo_ripper/xo_ripper_colossus_emi.png"
    }
  }
}
```

- The armour templates must keep vanilla ArmorID `guardian` (Alphawolf) and `colossus` (Ripper).
- Prefab materials: Guardian body and helmet = `xenonaut_guardian`; jetpack = `jetpack` (left vanilla). Colossus (male, female, extra armour: all the same mesh) = `xenonaut_colossus_erik`; its second slot `draw_increment_stencil` stays.
- Both Ripper maps are needed: the colour map alone leaves the visor glow red.
- Review sheets: `art/xo_armour_fox/renders/alphawolf_vs_guardian.png`, `ripper_vs_colossus.png`.
