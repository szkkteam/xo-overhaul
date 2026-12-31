# Unit art: Praetor, Gundrone, combat droid

Owner: unit artist. All names below are final. Paths are under `mods/_xo_next/texture/groundcombat/` for `looks.json`.

## For the C# engineer: `looks.json`

Add to `material` (corpse pictures are named by the `corpse` part):

```json
{
  "template": "item/armour/xo_praetor",
  "corpse": "xo_praetor",
  "textures": {
    "brute_armoured": {
      "_MainTex": "actor/combatant/brute/xo_praetor/xo_praetor_clr.png",
      "_EmissionMap": "actor/combatant/brute/xo_praetor/xo_praetor_em.png"
    }
  }
},
{
  "template": "item/armour/xo_gundrone",
  "corpse": "xo_gundrone",
  "textures": {
    "cyberdrone_upper_heavy": {
      "_MainTex": "actor/combatant/drone/xo_gundrone/xo_gundrone_upper_clr.png",
      "_EmissionMap": "actor/combatant/drone/xo_gundrone/xo_gundrone_upper_em.png"
    },
    "cyberdrone_lower_heavy": {
      "_MainTex": "actor/combatant/drone/xo_gundrone/xo_gundrone_lower_clr.png"
    },
    "cyberdrone_organic": {
      "_MainTex": "actor/combatant/drone/xo_gundrone/xo_gundrone_organic_clr.png"
    },
    "cyberdrone_lower_emis": {
      "_MainTex": "actor/combatant/drone/xo_gundrone/xo_gundrone_glow_clr.png",
      "_EmissionMap": "actor/combatant/drone/xo_gundrone/xo_gundrone_glow_em.png"
    },
    "cyberdrone_engine_fx": {
      "_MainTex": "actor/combatant/drone/xo_gundrone/xo_gundrone_fx_clr.png",
      "_EmissionMap": "actor/combatant/drone/xo_gundrone/xo_gundrone_fx_em.png"
    }
  }
}
```

Add to the existing `body` entry of `item/armour/mechanical/xenonaut/xo_droid`:

```json
"textures": {
  "andron_warrior_red": {
    "_MainTex": "actor/combatant/mechanical/xo_droid/xo_droid_clr.png",
    "_EmissionMap": "actor/combatant/mechanical/xo_droid/xo_droid_em.png"
  }
}
```

- The droid body must stay `andron/default/andron_tier3`: the textures are painted for its mesh and its material `andron_warrior_red`.
- MK2 (`xo_droid_mk2`) inherits ArmorID `xo_droid`, and the lookup goes by ArmorID, so it needs no entry of its own (code read, not yet seen in game).
- Gundrone: the head shell belongs to the held item `xo_gundrone_shell` (material `cyberdrone_upper_heavy` too). `LooksSystem` now repaints when that item appears; to be seen in game.

## For the enemies agent: Gundrone gun (`item/weapon/xo_gundrone_twin`)

| Field | Value | State |
|---|---|---|
| `Prototype` | `GC-::-item/weapon/xo_gundrone_twin.prefab` (`dontInstantiate` true, `pool` false as now) | **yes**, own bundle `xo_gundrone_twin_assets` |
| `Portrait` | `GC-::-ui/item/weapon/xo_gundrone_twin.png` | **yes** |
| silhouette | `ui/item/weapon/xo_gundrone_twin_mask.png` (found by name) | **yes** |

All three are installed, so you can switch from the vanilla magnetic LMG now. Keep `Hands` MainHand and `ItemAnimationSetID` `invisible` from the cyberbeam parent: the prefab is still shown with them, and the drone needs no left-hand pose. Gun, shell and drone meet only in the right palm, so do not use the prefab for any other unit.

## Pictures

| File under `mods/_xo_next/texture/` | Size | State |
|---|---|---|
| `strategy/ui/portraits/character/xo_droid^head.png` | 500x500 | **installed** |
| `strategy/ui/paperdoll/armour/xo_droid^default^armour.png` | 1313x1750 | **installed** |
| `groundcombat/ui/item/corpse/mechanical^xenonaut^xo_droid^dead^default^default.png`, and `stunned` | 180x300 | **installed** |
| `groundcombat/ui/item/corpse/brute^default^xo_praetor^dead^default^default.png`, and `stunned` | 225x300 | **installed** |
| `groundcombat/ui/item/corpse/drone^default^xo_gundrone^dead^default^default.png` | 300x300 | **installed** |

**Mass LMG on Psyon Elite and Wraith Elite: OK** (Unity, not yet in game). Idle, aim, shoot and run match their own fusion rifle, left hand on the gun, no new clipping. Picture: `art/xo_slice4_units/renders/mass_lmg_pose.png`.
