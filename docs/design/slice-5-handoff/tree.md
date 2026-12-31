# From the tree agent: research ids, gates and rewards (final)

Table: `balance/tech_tree.csv`. **Complete:** `python tools/xo_tree.py gen _xo_next --slice 5` writes 99 research files, 19 of them of this slice, and every reward exists. If you rename an item or change a number that a text names, tell me and I generate again.

## Which project unlocks what
"Lab" = lab points; 0 = finishes at once. "Day" = first possible day.

| Research project | Lab | Day | What opens it (besides science) | Unlocks | Owner |
|---|---|---|---|---|---|
| `xo_plasma_tech_ultimate` | 6,000 | 274 | Fusion gun or ultradense alloys, leader | `xo_plasma_{pistol,rifle,shotgun,sniper,heavy}_mk3` | weapons |
| `xo_antimatter_tech` | 6,000 | 274 | Dark gun (`item/weapon/alien_dark_weapon`) **and** Harvester datacore or ultradense alloys, Rail or Sonic | `xo_antimatter_<class>_mk1`; `item/xo_core_anti` from `xo_strip_dark` | weapons, items |
| `xo_antimatter_tech_advanced` | 0 | 274 | Dark gun, Harvester datacore or Eternal, officer | `xo_antimatter_<class>_mk2` | weapons |
| `xo_antimatter_tech_ultimate` | 6,000 | 274 | the same, leader | `xo_antimatter_<class>_mk3` | weapons |
| `xo_antimatter_tech_ancient` | 6,000 | 290 | MK3 finished; singularity core, captured Eternal or Battleship datacore; leader | `xo_antimatter_<class>_mk4` | weapons |
| `xo_ares_weapons` | 0 | 274 | Harvester datacore | `item/weapon/xo_vehicle_cannon_rail`, `item/weapon/xo_vehicle_lmg_sonic` | weapons |
| `xo_air_plasma_weapons` ("Aircraft Fusion Weapons") | 3,000 | 274 | Harvester datacore | vanilla `item/aircraft_equipment/{cannon,missile,torpedo}_tier4` | items |
| `xo_singularity_harness` | 6,000 | 300 | singularity core or Battleship datacore, leader | `item/aircraft_equipment/xo_reactor_plasma` (H4 only); +5 % research (done by the research file) | items |
| `xo_droid_mk3` | 6,000 | 274 | Harvester datacore, leader | `actor/combatant/mechanical/xenonauts/xo_droid_mk3`; `item/weapon/xo_droid_lmg_plasma`, `xo_droid_lmg_rail` | items |
| `xo_droid_mk4` | 6,000 | 290 | Andronx wreck, Eternal or Harvester datacore, leader | `.../xo_droid_mk4` | items |
| `xo_genome_eternal` | 0 | 290 | Eternal, dead or alive | `item/xo_serum_eternal_flesh` | items |
| `xo_psion_study` | 0 | 290 | captured Psion Master, Eternal or Psyon Leader | `item/weapon/xo_mind_shield_mk2` | armour |
| `xo_armour_devastator` | 6,000 | 274 | ultradense alloys or Andronx wreck, leader | `item/armour/human/xenonaut/xo_devastator` | armour |
| `xo_armour_sentinel` | 0 | 274 | Harvester datacore or ultradense alloys, officer | `.../xo_sentinel` | armour |
| `xo_armour_warder` | 6,000 | 274 | ultradense alloys or antigrav emitter, leader | `.../xo_warder` | armour |
| `xo_armour_paragon` | 6,000 | 290 | Warder finished; singularity core or Eternal, leader | `.../xo_paragon` | armour |
| `xo_dis_andronx` | 0 | 290 | Andronx wreck | +10 % damage to Androns (done) | - |
| `xo_dis_scuttler` | 0 | 274 | Scuttler wreck **and** Harvester datacore or ultradense alloys | +10 % damage to drones (done) | - |
| `xo_brood_study` | 0 | 300 | Brood Mother, dead or alive | +10 % damage to Reapers (done) | - |

The four suits open one after the other (100 simulated campaigns, median day): Sentinel 288, Devastator 309, Warder 311, Paragon 323; never all on one day.

## What the others still owe me
Nothing. The augments are cut and parked in `docs/backlog.md`.

## Checked against your files
AntiMatter MK2: same cell as MK1, lighter, reloads faster · MK3: fewer Time Units, except the pistol · MK4: 999 shots, one singularity core each · Plasma MK3: a bigger cell · Droid MK3: a plasma machinegun · Droid MK3: two bursts · Droid MK4: repairs 20 Health · Eternal Flesh: 10 Health a turn, -10 % maximum Health · Rail Cannon: replaces every older vehicle cannon · Mind Shield MK2: one Psion Master corpse each.

## No Xenopedia pages
None of our research projects has a Xenopedia page, in this slice or an earlier one. What a player learns stands in the project text alone; where the spec or the README of this board says "Xenopedia", read "project text". The pages are planned in one go for slice 9 (`docs/backlog.md`).

## Plasma Reactor in older campaigns
A campaign saves its own copy of every aircraft profile, and CatchUp only adds missing ones. If it knew the H4 airframes in slice 4, both the H4 aircraft it owns **and the ones it builds later** hold `armor_passiveregen`, so `xo_air_reactor_plasma` finds nothing to upgrade [V code, not seen in game].
- **No code is written for it, on purpose** (coordinator, 2026-12-22): the player goes from slice 1, which has no H4 airframes, straight to the final version. CatchUp then adds the current profiles, and the reactor works. Player texts never mention builds or versions of the mod.
- If slices are ever installed one by one: data cannot repair it, because `UpgradeItemsEffect` picks by item only and the ordinary Phantom and Gemini hold the same item. It would take a CatchUp step for aircraft of type `Phantom H4` and `Gemini H4`, before the finished upgrades are repeated: `armor_passiveregen` -> `xo_reactor_hp4`, in the campaign's `AircraftRequisition` entries and in the aircraft the player owns.
