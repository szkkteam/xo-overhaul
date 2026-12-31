# Slice 6 facts from the game data (scout, 2026-12-22)

Questions 2, 3 and 6 of `docs/design/slice-6-spec.md`. `V/` = `reference/vanilla/`. Data only; what the C# does with ranks and repair is in `scout-code.md` or still open.

## 2. Free rank for the Walker: `sniper`
- `andron/default/sniper` does not exist (vanilla has elite, praetorian, soldier, warrior). Vanilla uses the rank only for human loadout profiles. No AI, spawn or loot data names it.
- `gundrone_heavy`: only in `ranks.json` and `armor_identifiers.json`; free, goes to the Goliath as planned.
- `warriorelite` is spelled `warrior elite` in the enum; do not use it.
- Open: whether C# (AI, UI) treats `sniper` specially.

## 3. Slot rules
- **Turrets** `vehicle_cannon_*`, `_lmg_*`, `_rocket_*`: `V/template/groundcombat/masters/item/weapon/weapon_primary_vehicle_marsares.json`, operator Any, rank `mars` or `ares`, no species check. `vehicle_smg_*`: the same in `weapon_secondary_vehicle_marsareas.json` (vanilla's spelling).
  - Smallest patch (proposal, not tested): add a third entry with rank `xo_tank` to `/$content/0/Prerequisite/Delegate/prerequisites/-` in both masters. Covers all turrets.
- **Smoke launcher and rangefinders** ask only for species `mechanical`: any of our machines may carry them.
- **MARS plates**: `masters/item/armour/armour_mechanical_mars.json`, operator All: species `mechanical` and rank `mars`. No list-add possible; our hulls bring their own armour items anyway, with their own rule on the item (as `xo_droid.json` in slice 4).
- **Hands:** default `MainHand`, but `vehicle_lmg_gauss`, `_laser`, `_plasma` and `vehicle_smokelauncher` are `TwoHanded`. The spec's "keep Hands MainHand" is wrong for these four: a hull with one of them cannot fill a second hand slot. Check before planning the Scimitar (LMG and smoke).
- New rank and ArmorID: enum patches as in `mods/_xo_slice4/patches/xo_droid_ranks.patch` and `xo_droid_armor_identifiers.patch`.

## 6. Upkeep and repair
- **Upkeep differs per hull by data:** `Expense` on the strategy actor (master `mechanical.json` 5000, `sentry.json` overrides it to 2000), booked under `Expenses/Vehicles`. The period is taken to be a month, not proven.
- **Repair speed:** not in the data. Unknown whether code can set it per hull.
