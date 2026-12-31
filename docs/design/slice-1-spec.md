# Slice 1 build spec (reviewed 2026-12-21)

From the `mod-director` review of `docs/slice-plan.md`, checked against vanilla data and decompiled code. Nothing here is proven in game yet. All mod files go to `mods/xo_overhaul/`. `V/` = `reference/vanilla/`.

## What a new campaign really plays, in order [V `template/strategy/timeline/starting_pool/timeline_invasion.json`]
| Date | Mission | Crew file |
|---|---|---|
| 1 Jan | ATLAS base reclaim (**first tactical mission**) | `cleaner/atlas_base_reclaim` |
| 8–10 Jan | Secton abduction | `abduction/abduction_sectons` |
| 15–17 Jan | Rescue soldiers (3 join you) | `cleaner/crew_rescue_soldiers` |
| 24–26 Jan | Cleaner ambush or data raid | `cleaner/crew_*_month1` |
| 1–3 Feb | second abduction (mantids, cleaners) | `abduction/abduction_second` |
| 8–10 Feb | eliminate or extract VIP | `cleaner/crew_*vip*` |
| 15–17 Feb | first landed Scout | `ufos/crew_scout_phase1^{psyon,mantid}` |

`starting_raid_secton.json` is not referenced anywhere.

## Crews (alien and Cleaner numbers)
- Scale only entries whose `spawnRegionTarget` is General, Defender, Patroller, CommanderGuard, Defend, Level2_Defender, Level2_Patroller.
- Never scale: targets Commander, CommanderNoncom, Noncombatant, Level2_Noncombatant, VIP, Rescuee, Spawner*/Spawn*; species human, spawner, eternal, mentarch, sentry guns; ranks commander, leader, archon, vip; entries with `actorDataRef`; quantity 0; `squadCombatRole` parent (scale the child).
- Never touch `abduction_tube_civilian` or `components/{xenonaut_soldier, friendly_vip^journalist, enemy_vip*, cleaner_vip, extractitem_cleanerfacility}`.
- Per file **and per difficulty gate**: new total = ceil(1.75 × eligible total), spread over the existing entries by largest remainder, General first. Reinforcements the same at 1.5. `replace` on `_min/_val/_max` with `test`. Files use `$id/$ref`: touch numbers only; an added entry must contain no `$ref`.
- Overflow: a unit without a spawn tile is skipped with a WARN `[Spawning] Skipped`, never stacked. **Units spawn last-listed first** (`GroundCombatInitialization.SpawnActorsForPlayer` uses a stack) [V code], and commanders are listed first, so on a full map the commander would be the one skipped. The DLL's **SpawnOrder** module places mission-critical units first.
- Reinforcement files are scaled ×1.5 as well (their `Spawn*` targets are allowed there; decided 2026-12-21).
- Secton Warden: from the Secton abduction on (`abduction_sectons`), plus phase-1 Scouts. Rows live in `balance/enemies.csv`; one patch per crew file, written by the crew generator.

## Squad, base, vehicles
- Seats `InventorySlotSize` 8/10/12 → 16/20/24 in **both** slot blocks; `StrikeTeamSlotPreferredPositions` extended to match. Skyhawk board 6×3 stays; Dragonfly 5×3 must become 20+ cells; Pegasus 6×7 stays. A seat cell is a real tile offset inside the hull, and the spawn code does not check walls: new cells must lie on the dropship floor.
- Vehicle limits 1/2/3 → 16/20/24; `uoo_teleporter` seats 12 → 16, both teleporter limits → 16.
- Start roster 12 → 16 (`starting_pool/soldiers`, loaded by directory). Living quarters `PersonnelCapacity` 10 → 16, or hiring is blocked.
- Starting weapons and ammo are infinite, starting cash is enough: no change.
- MARS: $250,000, buildable repeatedly, first available from the ATLAS token. Not gated (Armada rule).
- Built 2026-12-21: extra starter files do join the list (`AssetDirectoryDescriptor` merges folders across packs [V code]). Two starting quarters hold 36 with adjacency; 29 are used after the rescue mission. Patches run on raw JSON before `$valuereference` resolves, so a board is patched only in the block with `$valueid`. The Dragonfly cabin has 15 tiles, so 5 of its 20 seats stand on open ground beside the hull; its board is 6×5 and it borrows the Pegasus loading screen (soldiers drawn slightly off, cosmetic).
- `WreckageSiteMission.CreateStrikeTeam` throws above 16 recovered crew [V code]: handled in the DLL (BigSquads).
- These values are copied into the campaign when it starts, so they reach **new campaigns only**.

## Firefight
- Patch **owners only**; `*_v2`, `*_local`, `*_soviet`, `ak47`, sentries inherit. Never patch `masters/item/ammo.json`: add `Shots` on `ballistic_rifle` and `ballistic_smg` clips.
- Flat TU reference: **52** for human-usable and vehicle weapons, **60** for alien weapon masters. Stay on percentages: all melee, servitor cannon, cyberbeam, mentarch cannons, psi amp, biter launcher.
- No burst larger than its clip. Lasers are precision bursts, not hoses: laser rifle clip 5 → 15 with burst 3 and auto 5, pistol 5 → 8, sniper 3 → 5, LMG 30 → 45.
- Parity: alien rifles get a burst 3, alien LMGs a burst 10 (they have no real automatic fire today); Cleaner rifles the same auto as ours.

## For later slices
- Every vanilla combatant stands on **one tile**. Corrected 2026-12-22: the board does support larger footprints as data (`FootprintProfile`, half tiles); pathfinding, melee reach, crushing and spawning still use the middle tile and need code. See `slice-6-handoff/scout-big-machines.md`.
- Directional armour needs code. A delayed blast from a thrown item exists as data (`masters/item/grenade_delayed.json`; countdown trigger 124); the marked area and off-map fire need code.
- Allied troops reuse the vanilla `player/local_forces`. A new faction would not exist in old saves.
- Hangar `AircraftCapacity` is 3. If slice 7 needs more per hangar it must be raised in slice 1, because start hangars are created with the campaign.
