# Unit art, slice 5

Owner: unit artist. **State: finished, checked in Unity, not yet in game. Nothing is installed.** After the slice 4 freeze: `python art/xo_slice5_units/src/install.py mods/_xo_next` copies all files to the paths below. All names are final. Paths are under `texture/groundcombat/actor/combatant/` for `looks.json`.

## Body check: `andron_tier2_large` with two-hand LMGs: passed (Unity, not yet in game)
- Vanilla set `animations^andron^2h^default^default`. Idle, aim, shoot, run and hit come from the set. "Down" is the controller's own clip, as on the other Andron bodies tested.
- Guns tried: `alien_fusion_lmg` (the Mass LMG's prefab), `alien_plasma_lmg`, `human_ballistic_lmg`, `human_laser_hmg`, `human_gauss_lmg`. In the aim check the left hand ends on the grip and the barrel on the target.
- In "aim" the left elbow lifts high. Tier 1 and tier 3 with the vanilla plasma rifle do the same in this check, so it is neither the body nor the LMG. Whether the game shows it is open.
- So the Andronx and Droid MK4 can both use this body.

## Looks (vanilla material -> property -> file)

| Unit | Body | Material | `_MainTex` | `_EmissionMap` |
|---|---|---|---|---|
| Psion Master `xo_psion_master` | `psyon/default/psyon_powerarmour_purple` | `psyon_large_armoured_purple` | `psyon/xo_psion_master/xo_psion_master_suit_clr.png` | none possible: emission colour is black |
| | | `psyon_large_red` (skin and undersuit) | `psyon/xo_psion_master/xo_psion_master_body_clr.png` | none |
| Andronx `xo_andronx` | `andron/default/andron_tier2_large` | `andron_guard_blue_dark` | `andron/xo_andronx/xo_andronx_clr.png` | `andron/xo_andronx/xo_andronx_em.png` |
| Scuttler `xo_scuttler` | `servitor/default/servitor` | `servitor` | `servitor/xo_scuttler/xo_scuttler_clr.png` | `servitor/xo_scuttler/xo_scuttler_em.png` |
| Brood Mother | `reaper/default/alpha` | `reaper_alpha` | `reaper/xo_brood_mother/xo_brood_mother_clr.png` | none possible |
| Broodling | `biter/default/biter` | `biter_clr` | `biter/xo_broodling/xo_broodling_clr.png` | none possible |
| Droid MK3 | `andron/default/andron_tier3` | `andron_warrior_red` | `mechanical/xo_droid/xo_droid_mk3_clr.png` | `mechanical/xo_droid/xo_droid_mk3_em.png` |
| Droid MK4 | `andron/default/andron_tier2_large` | `andron_guard_blue_dark` | `mechanical/xo_droid/xo_droid_mk4_clr.png` | `mechanical/xo_droid/xo_droid_mk4_em.png` |

**For the engineer**
- **MK3 needs its own ArmorID too, not only MK4.** `LooksConfig.Find` tries the ArmorID before the template path, so a plate that inherits `xo_droid` wears the MK1/MK2 paint. This corrects spec section G. Suggested: `xo_droid_mk3`, `xo_droid_mk4`, each with a `body` entry.
- Brood Mother and Broodling: if they wear the vanilla armour items `reaper_alpha` and `biter_biter`, a `material` entry on those templates repaints every Alpha and every Symbiote. That fits only if all of them are meant to change; otherwise they need armour items of their own.
- The Psion Master's helmet mesh (`psyon_officer_suit_helmet`) is switched off in the vanilla prefab, so it has no paint.

- Enemies: `material` entries by template, with `"corpse": "<name>"` as for the Praetor: `xo_psion_master`, `xo_andronx`, `xo_scuttler`, `xo_brood` (the Mother, as looks.json already names her), `xo_broodling`. Droids: `body` entries with their own ArmorID.
- Down: the Scuttler plays the vanilla Servitor's death clip and stays upright; the burst has to show that it is gone.

## Pictures

| File under `texture/` | Size |
|---|---|
| `groundcombat/ui/item/corpse/psyon^default^xo_psion_master^dead^default^default.png`, and `stunned` | 225x300 |
| `groundcombat/ui/item/corpse/andron^default^xo_andronx^dead^default^default.png`, and `stunned` | 180x300 |
| `groundcombat/ui/item/corpse/servitor^default^xo_scuttler^dead^default^default.png`, and `stunned` | 225x300 |
| `groundcombat/ui/item/corpse/reaper^default^xo_brood^dead^default^default.png`, and `stunned` | 225x300 |
| `groundcombat/ui/item/corpse/biter^default^xo_broodling^dead^default^default.png`, and `stunned` | 225x150 |
| `groundcombat/ui/item/corpse/mechanical^xenonaut^xo_droid_mk3^dead^default^default.png` (the wreck), and `stunned` | 180x300 |
| `groundcombat/ui/item/corpse/mechanical^xenonaut^xo_droid_mk4^dead^default^default.png` (the wreck), and `stunned` | 180x300 |
| `strategy/ui/paperdoll/armour/xo_droid_mk3^default^armour.png`, `xo_droid_mk4^default^armour.png` | 1313x1750 |
| `strategy/ui/portraits/character/xo_droid_mk3^head.png`, `xo_droid_mk4^head.png` | 500x500 |

- For machines (Andronx, Scuttler, droids) `stunned` is the same picture as `dead`; vanilla has no stunned picture for Androns and Servitors.
- Aliens have no portraits in vanilla, so there are none here. Their corpse picture is also the item `Portrait`.
- **Icon artist:** the droid paint changed. Run `python art/xo_slice5_icons/src/droid_pictures.py` again for `xo_droid_mk3.png` and `xo_droid_mk4.png`.

Sheets: `art/xo_slice5_units/renders/units.png` (Unity, beside the peers), `body_check_tier2_large.png`, `review/*_v1.png` and `*_v2.png` (before and after the gpt-6.3-astra pass). Sources: `src/build_<unit>.py`, `src/corpses.py`, `src/pictures.py`.

## Alien guns: Mass and Ion (textures on vanilla meshes)

Folder `texture/groundcombat/item/weapon/alien/`. The Mass entries in `looks.json` fit as they are. **Engineer: two changes for Ion.**

| Gun | Material | Maps |
|---|---|---|
| `alien_mass_rifle`, `alien_mass_lmg` | as listed in `code.md` | `mass/xo_alien_mass_{rifle,lmg}_{clr,em}.png`: no change |
| `alien_ion_rifle` | `alien_plasma_rifle` | as listed, **plus** `"_SpecGlossMap": "item/weapon/alien/ion/xo_alien_ion_rifle_spec.png"` |
| | `alien_plasma_rifle_glow` | as listed, no change |
| `alien_ion_pistol` (new entry) | `alien_pistol` | `_MainTex` `ion/xo_alien_ion_pistol_clr.png`, `_EmissionMap` `ion/xo_alien_ion_pistol_em.png`, `_SpecGlossMap` `ion/xo_alien_ion_pistol_spec.png` |
| | `alien_pistol_glow` | `_MainTex` and `_EmissionMap`, the same two files (no `_SpecGlossMap`) |

- Why a third map: the red of the vanilla Plasma guns is in the reflection map, not in the colour map. Without it the olive guns shine red.
- This one may be a loose PNG: it is a colour with the smoothness in alpha, the game works in gamma space, and the loader keeps the alpha. The rule "no loose PNG" stays true for normal maps.
- Glow factors of the pistol, read from the prefab: 3.68, glowing part 1.5.

Sheet: `art/xo_slice5_units/guns/renders/guns.png`. Sources: `art/xo_slice5_units/guns/src/` (`build_mass.py`, `build_ion.py`, `shots.py`, `jobs.py`, `sheet.py`, `install.py <mod>`).
