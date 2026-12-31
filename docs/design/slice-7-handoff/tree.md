# Slice 7: research (owner: tree agent)

Table: `balance/tech_tree.csv`, seven rows (section F of the spec is in). **All 121 research files are in `_xo_next`** (`python tools/xo_tree.py gen _xo_next --slice 7`, `BUILD_SLICE = 7`); `needs` finds nothing missing.

| Research project | Lab | Day | What opens it (besides science) | Unlocks |
|---|---|---|---|---|
| `xo_air_corsair` | 6,000 | 130 | fighter or Defender datacore | plane `xo_air_corsair`, weapon `xo_air_salvo` |
| `xo_air_awacs` | 0 | 130 | Observer or Scout datacore; Corsair | plane `xo_air_awacs` |
| `xo_air_prototype` | 0 | 145 | fighter or Interceptor datacore, officer | plane `xo_air_z1` |
| `xo_air_lancer` | 6,000 | 170 | Destroyer or Abductor datacore; Corsair | plane `xo_air_lancer` |
| `xo_air_antimissile` | 3,000 | 170 | Defender, Interceptor or Bomber datacore; Lancer, Laser MK3 | weapons `xo_air_pointdefence`, `xo_air_mines` |
| `xo_air_merlin` | 0 | 194 | Cruiser or Bomber datacore, officer; Lancer | plane `xo_air_merlin` |
| `xo_air_contrail` | 6,000 | 274 | Harvester datacore or singularity core, leader; Corsair | plane `xo_air_contrail`, weapon `xo_air_focus` |
| `xo_laser_tech_ultimate` (shipped) | as before | | as before | from slice 7 on also `weapon_lance_2`; one sentence of its text names the lance |

Planes are `aircraft/profiles/xenonaut/<id>`, weapons `item/aircraft_equipment/<id>`. Every plane and weapon needs an engineering project that asks for the research in its row.

- Dropped: `xo_air_marauder`, `xo_air_cyclone`, `xo_air_prototype_ii`. No other row or tool names them.
- The Z-1 takes the Interceptor datacore as a second way: one captured item alone may not decide over a project (rule of the table).
- `xo_air_antimissile` has a chain of 11 timed projects instead of 10 (`CHAIN_MORE`), because it now stands behind the Lancer. Nothing depends on it.

## Statements in my texts: tell me if yours differ
Corsair: turns inside alien fighters · Salvo Rack: six small missiles, spread over the enemies in reach · Contrail: three full guns, turns quicker than anything else we fly · Focus Lance: two shots, very short range · Lancer: two torpedoes under each wing, slow to turn, two alien fighters kill it alone · Merlin: six torpedoes, enough to cripple a Harvester in one sortie, turns even more slowly · Z-1: catches anything on the world map, half a Phantom's health, one gun and one missile · AWACS: sees three times as far as an interceptor and shares it with its squadron, no weapons, cannot evade · Point Defence: twelve rounds, takes a weapon slot, shoots only at missiles · Mines: hang still and hit whoever follows.

## Open projects, mean / worst, 600 simulated campaigns [?]
| | day 210 | day 230 | day 240 | day 250 | day 270 | day 290 | day 300 |
|---|---|---|---|---|---|---|---|
| slices 1-6 | 9.6 / 19 | 11.6 / 22 | 11.7 / 20 | 12.4 / 21 | 10.1 / 18 | 9.4 / 18 | 9.6 / 18 |
| slices 1-7 | 9.7 / 19 | 11.7 / 22 | 11.9 / 20 | 12.6 / 21 | 10.4 / 18 | 10.1 / 18 | 10.5 / 19 |

The spec had 50 runs; more runs find rarer worst cases, so compare the two rows and not the numbers of the spec. `python tools/xo_tree.py open --slice 7 --runs 600` repeats this in about 20 seconds, spread over the processor cores.
