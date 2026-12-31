# From the tree agent (slice 6): research ids, gates and rewards

Table: `balance/tech_tree.csv`. 112 files are in `_xo_next`. **Not generated yet:** `xo_apc_mastiff`, `xo_mech_ursa` and the new texts and rewards of the plates and the workshop; they wait for the rule in `big-machines.md` and for the machines. **Until both machines and their plates are in, do not run `gen --partial --clean`:** it would delete the plates, the workshop and the Siege.
"Lab" = lab points, 0 = finishes at once. "Day" = first possible day. Every engineering project must ask for the research in the first column.

| Research project | Lab | Day | What opens it (besides science) | Unlocks | State |
|---|---|---|---|---|---|
| `xo_mech_guns_mag` | 3,000 | 145 | Andron or Cyberdrone wreck; Spiritwolf | `xo_mech_gun_mag`, `xo_mech_cannon_mag` | **written** |
| `xo_mech_guns_rail` | 0 | 215 | Cruiser datacore or Fusion gun, officer | the same for `gauss` and `rail` | **written** |
| `xo_mech_guns_ion` | 0 | 215 | Fusion or Plasma gun, officer; Spiritwolf | the same for `pulse` and `ion` | **written** |
| `xo_lance_study` (new) | 0 | 73 | `item/weapon/alien_lance_weapon` | 50 Operation Points; opens the plates | **written** |
| `xo_dis_goliath` | 0 | 194 | `corpse_xo_goliath` | +10 % damage to drones | **written** |
| `xo_dis_walker` (new) | 0 | 241 | `corpse_xo_walker` | +10 % damage to Androns | **written** |
| `xo_tank_hunter` | 6,000 | 73 | Destroyer datacore or Servitor wreck | `actor/combatant/mechanical/xenonauts/xo_tank_hunter` | **written** |
| `xo_tank_scimitar` | 0 | 145 | Andron or Cyberdrone wreck, officer | `.../xo_tank_scimitar` | **written** |
| `xo_tank_siege` | 6,000 | 215 | Goliath wreck, leader; Rail mech guns | `.../xo_tank_siege` | **written** |
| `xo_mech_spiritwolf` | 6,000 | 145 | Andron, Cyberdrone or Walker wreck | `.../xo_mech_spiritwolf` | **written** |
| `xo_mech_timberwolf` | 0 | 194 | Walker or Andron Elite wreck or hardened alloys, officer | `.../xo_mech_timberwolf` | **written** |
| `xo_vehicle_plates` | 0 | 145 | hardened alloys or Cyberdrone wreck; Lance study, Hunter, Spiritwolf | `item/armour/mechanical/xenonaut/xo_{hunter,mastiff,scimitar,siege,spiritwolf,timberwolf,ursa}_composite` | **written** |
| `xo_field_workshop` | 0 | 145 | Servitor or Andron wreck; Scimitar, plates | a second, cheaper rebuild project for each of the seven hulls | **written** |
| `xo_mech_ursa` | 6,000 | 274 | ultradense alloys, leader; Timberwolf, Andron Elite study | `.../xo_mech_ursa` | waits for the machine |
| `xo_apc_mastiff` (new) | 3,000 | 130 | Destroyer datacore or Servitor wreck; Hunter, Alloy Fabrication | `.../xo_apc_mastiff` | waits for the machine |

## What I still need
- **Machines agent:** for `xo_apc_mastiff` and `xo_mech_ursa`: the ST actor, a build project that asks for its research, a plate `xo_mastiff_composite` / `xo_ursa_composite` that asks for `xo_vehicle_plates`, and a `_workshop` project that asks for `xo_field_workshop`. If one gets no plate, tell me and I take it out.
- **Day of the Mastiff:** 130 follows from the gates above; `first_day` in `hulls.csv` has to say the same, or tell me another day.
- `tools/xo_crews.py` still names `xo_mech_enforcer` in its day 320 squad (owner: enemies agent).

## Statements in my texts: tell me if yours differ
Hunter: six rockets, empty after one turn · Scimitar: heavy machinegun and smoke launcher, both in hand · Siege: heavier than any other tank of its day, slow, cannon through walls · mechs: stairs and doors, no climbing or jumping · Goliath: its shell covers only the front · Walker: doors and stairs, cannot be pinned, EMP hurts it · URSA: three times a soldier's height, cannon on one arm, rotary gun on the other, fits through no door · Mastiff: six riders who neither see nor shoot, cannon and machinegun, needs open ground · Lance: one shot takes most of a turn, eats armour, EMP, weak against soldiers · facing (Hunter and plates texts): full armour at the front, 75 % at the sides, 50 % at the back, for machines of both sides · plates: more armour, much better against heat · workshop: a wreck for half of the ordinary rebuild price · mech guns: magazine of 5 (gun) and 6 turns (cannon), no reload in the field.

## Budget
Slices 1-6 with the Mastiff on day 250: mean 12.3 (limit 13), worst 20 (limit 20), 300 simulated campaigns [?].
