# Slice 8 research (step 4), applied 2026-12-22

- Eight rows in `balance/tech_tree.csv`, `BUILD_SLICE = 8`, 129 research files in `mods/_xo_next`. Change list with reasons: `../slice-9-handoff/tree_changes.csv`, step 8.
- Xenopedia: `gen _xo_next --slice 8 --pages 8` writes only the eight pages of slice 8. The pages of slices 1-7 come with slice 9.

| Project | First day [?] | Points | Reward |
|---|---|---|---|
| xo_fs_artillery | 130 | 3,000 | artillery marker |
| xo_fs_airstrike | 130 | 3,000 | code `airsupport` |
| xo_liaison | 130 | 3,000 | code `locals`, funding +5,000 |
| xo_rally_doctrine | 130 | 0 | signal whistle, training 0.5 |
| xo_fs_heavy_battery | 170 | 3,000 | battery marker, vehicle mortar |
| xo_smoke_ladder | 170 | 0 | dense smoke grenade and HEVY round, thermal smoke grenade |
| xo_emp_cloud | 170 | 0 | HEVY EMP round, EMP rocket turret |
| xo_chem_gas | 194 | 0 | chemical grenade, chemical rocket turret |

Open projects with slices 1-8, 400 runs [?], mean / worst: day 200 9.6 / 17, 210 9.9 / 20, 230 12.2 / 21, 240 12.5 / 21, 250 12.9 / 22, 270 11.0 / 18, 300 11.2 / 19. The limit is a mean of 15.

Content review, 2026-12-22, applied:
- `xo_liaison` takes any officer interrogation, Cleaner or alien, as expert. Before, whoever took no Cleaner leader or commander alive lost airstrike, heavy battery and vehicle mortar for good.
- `xo_suppression_study` (day 45) warns of the lance from build 8 on: violet bands, violet tiles, one turn to leave.
- `xo_fs_airstrike` names the Falcon and the AWACS as unable; `xo_chem_gas` says that suits do not stop acid.
- `xo_black_market` (slice 2) closed the same way. It now also takes a captured alien officer as evidence and his interrogation as expert, so it comes later (day 130 on) instead of never.
- `xo_armour_jackal` (slice 2, 30 projects hang on it) also takes a Sebillian, Psyon or Wraith body (day 73 on) beside the Cleaner soldier (day 14).
- **Known difference to the frozen slices 2-7:** both changes stand in the column `later` with build 8, like the lance warning. `verify` of a frozen slice compares with the old gate and text, so it stays complete; the frozen mods still have both traps.

Spec: the artillery row also asked for `xo_spotter_beacon`; amendment 30 names only the heavy battery. Both now accept `alien_beacon`. Nothing here has been seen in game.
