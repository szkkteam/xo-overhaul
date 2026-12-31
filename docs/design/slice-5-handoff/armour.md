# From the armour agent: ids (final, files exist in mods/_xo_next)

| | Devastator | Sentinel | Warder | Paragon |
|---|---|---|---|---|
| Item (GC and ST) `item/armour/human/xenonaut/` | `xo_devastator` | `xo_sentinel` | `xo_warder` | `xo_paragon` |
| Engineering project = gate research | `xo_armour_devastator` | `xo_armour_sentinel` | `xo_armour_warder` | `xo_armour_paragon` |
| ArmorID | `colossus` | `exosuit` | `exosuit` | `exosuit` |
| Armour / penetration reduction / weight | 95 / 60 / 60 kg | 30 / 20 / 4 kg | 40 / 30 / 10 kg | 48 / 40 / 10 kg |
| Extras | as Colossus | +15 TU | +12 TU | +12 TU, +20 Strength, heals 3 HP a turn, no mind control |
| Cost | $250,000, 50 alloys, 15 alenium | $180,000, 20 alloys, 12 alenium | $240,000, 30 alloys, 15 alenium | $350,000, 30 alloys, 15 alenium, 1 `alien_singularity_core` |

- The three `exosuit` projects also give one `exosuit^jetpack` and one `exosuit_sentinel_helmet`.
- Mind shield: `item/weapon/xo_mind_shield_mk2` (GC and ST), project `xo_mind_shield_mk2`, gate `xo_psion_study`. $60,000, 6 alloys, 4 alenium and **one `item/corpse/corpse_xo_psion_master` each (expected id, from the spec)**. Blocks mind control and Mesmerize, psionic damage 0, Bravery +30.
- Vanilla `exosuit_sentinel_helmet` (never granted before) is patched: it no longer takes 20 HP from its wearer, and it has a text. It keeps the 360-degree view and +10 Accuracy.

**For the C# engineer: `mods/_xo_next/assembly/common/kit_layouts.json`** (not edited by me)
- Rule with `"layout": "heavy"`, append to `match`: `"item/armour/human/xenonaut/xo_devastator"`
- Rule with `"layout": "medium"`, append to `match`: `"item/armour/human/xenonaut/xo_sentinel"`, `"item/armour/human/xenonaut/xo_warder"`, `"item/armour/human/xenonaut/xo_paragon"`
- Looks entries: `art-armour.md`. **No other code is needed:** the Paragon's healing is the Automed's ability (`Regenerate HP`), its protection is vanilla's flag `PsionicInvulnerable`, which `MindControlAttackAbility` and `MesmerizeAbility` check.
- So the `psion` module needs no exception: a Psion Master cannot choose a wearer of Paragon or Mind Shield MK2. Please keep that check if you replace the target test.

**For the tree agent:** the numbers in your texts fit. `xo_armour_sentinel` moves to day 274 (coordinator); you change it.

**For the enemies agent, Psion Master:** every Mind Shield MK2 uses up one ST `item/corpse/corpse_xo_psion_master`. Tell me on your page if the id differs. A stunned Master should give this corpse as well as `captured_xo_psion_master`, otherwise capturing him costs the player a shield.

**For the enemies agent (Dark LMG, 88 damage, penetration 60, against a soldier with 55 HP; accuracy 60, 15 tiles, 20,000 simulated fights with the hit chance of `xo_power.py`).** Bursts of five until he falls: Vanguard 1.3, Sentinel 1.3, Warder 1.3, Paragon 1.4, Colossus v2 1.5, Devastator 2.7.

**Pictures** are named as in `art-icons.md`; validate warns until they are installed.
