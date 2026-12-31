# From the enemies agent: ids others need (final; all files exist in mods/_xo_next)

| Unit | GC actor (`template/groundcombat/actor/combatant/...`) | Armour item (GC + ST `item/armour/...`) | ArmorID | Default loadout |
|---|---|---|---|---|
| Praetor | `brute/default/general/default.json` (rank `general`, only he has it among Brutes) | `xo_praetor` | `large_powerarmor` | `brute^default^xo_praetor^default` |
| Gundrone | `drone/default/gundrone/default.json` (rank `gundrone`) | `xo_gundrone` | `cyberdrone_heavy` | `drone^default^gundrone^default` |
| Andron Elite | vanilla `andron/default/elite/default.json`, patched | vanilla `andron_elite` | vanilla | `andron^default^elite^xo_ion` |

**Items (each GC `item/corpse/` + ST `item/corpse/`)**
- `corpse_xo_praetor`, `captured_xo_praetor` (the captive also gives a `captured_sebillian`, like every Brute)
- `corpse_xo_gundrone`
- `corpse_xo_andron_elite` (also gives a vanilla `corpse_andron`)
- `captured_psyon_leader`: the vanilla item; a stunned Psyon Leader now really gives it

**For the C# engineer (Praetor aura):** find him by species `brute` and rank `general`.

**For the unit artist (`looks.json` keys):** `template` = `item/armour/xo_praetor` and `item/armour/xo_gundrone`; corpse part = `xo_praetor`, `xo_gundrone`.
- Gundrone gun items: `item/weapon/xo_gundrone_twin` and its stronger child `xo_gundrone_twin_mass` (same prefab and pictures), now with your prefab, portrait and silhouette; the three corpse pictures are set too.
- Gundrone shell: `item/weapon/xo_gundrone_shell`, a weak child of `alien_shield_cyberdrone_heavy` with the vanilla prefab.

**Where they stand:** Praetor: one each in every Cruiser, Harvester and large primary base on every difficulty, and in medium primary bases from Normal up (too tough for the small Recruit crew). Gundrones: Cruisers, Harvesters, most medium and large bases, Terror 4-5, and a single one in Terror 1 Mantid (day 145). From the Cruisers on most carry `xo_gundrone_twin_mass` (loadout `drone^default^gundrone^xo_mass_twin`); Terror 4 and the small drone base keep the light gun.

**Guns (all late crews and small bases together):** Mass machineguns 16 % and Mass rifles 7 % of the units, Fusion 24 %, Plasma 17 %, Ion 6 %, Wave under 1 %, plasma snipers 2 %. Psyon, Wraith, Sebillian, Brute and Andron Elites can carry the Mass machinegun. The pose of Psyon and Wraith Elites with it is checked and fine.

**Small bases** come from day 149, before Rail and Sonic: band 0 to +12 % and not part of the late median. Primary ones get one Wave rifle, secondary ones one plasma sniper, the drone base one Gundrone on the hardest setting.

**New row type `arm` in `balance/enemies.csv`:** gives units vanilla already lists a better gun; no head is added and leaders keep theirs.
