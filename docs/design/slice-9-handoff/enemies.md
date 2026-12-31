# Slice 9, WP 4: crews of terror tiers 6 and 7 (applied 2026-12-23)

**In `mods/_xo_next` and `balance/enemies.csv` since 2026-12-23**, same numbers as in the draft; gates 2 and 3 of `xo_balance.py` hold, the duel baseline did not change. Ten rows, from `enemies_rows.csv`. First calculated in a scratch copy of `_xo_next` with slice 8 and the last tier (`last-tier.csv`, `last-tier.patch`) in it; nothing was tried in the game. The Dreadnought is out (amendment 7).

## Do they need to change? Yes, a little
With slice 8's crews and the last-tier items together, gate 2 of `xo_balance.py` **breaks by a hair**: day 300 falls 10 points, 10 are allowed. (The -9 in `items.md` was measured before slice 8 was merged.) Ten swaps repair it.
| Crew : strong squad, median | Slice 8 | + last tier | + these rows |
|---|---|---|---|
| phase 4 | 0.365 | 0.358 | 0.358 |
| phase 5 | 0.335 | 0.322 | **0.332** |
| endgame | 0.330 | 0.317 | 0.317 |
| gate 2, day 300 against phase 4 (limit -10) | -8 | **-10, broken** | **-7** |
| gate 2, endgame against phase 5 | -1 | -1 | -5 |

## The rows: one for one, on every difficulty, at `General`
| Crew | New | In place of | The idea |
|---|---|---|---|
| Tier 6 Psyon | Walker | 1 Secton Elite | machines: Walker and Goliath, two field officers |
| Tier 7 Psyon | Walker | 1 Secton Elite | the Psion Master (already there) behind Goliath, Gundrone and Walker |
| Tier 6 Sebillian | Praetor, Brute with Mass LMG | 2 Mantid Elites | the Praetor: his crew can be neither pinned nor panicked while he is near |
| Tier 7 Sebillian | Praetor, Brute with Mass LMG, Shieldbearer | 3 Mantid Elites | the same with a shield, beside the Brood Mother |
| Tier 6 Wraith | Andronx, Walker | 1 Andron Elite, 1 heavy Servitor | kill Andronx and all machines lose a turn |
| Tier 7 Wraith | Walker | 1 heavy Servitor | Andronx (there from Normal on) gets a machine worth the name |

- Nothing new to build: all actors and loadouts are shipped. Never Praetor and Psion Master in one crew, never two of either, never two Andronx.
- **No more bodies:** 45 / 54 / 56 (tier 6) and 52 / 62 / 65 (tier 7) on the hardest setting, as today.
- **Alien turns:** shots cost the time, not heads (`slice-8-handoff/scouts.md` 10). Attacks per turn stay within +-1 of today in all six crews (for example 73 -> 74 of 42 aliens), bullets within +-6. Calculated for units that stand and shoot; walking is not in it.
- **"Guard" is only a wish:** all of them stand at `General`, and the game picks the places. The rows cannot make the Brutes start beside the Praetor.

## Proof in the scratch copy
| Check | Result |
|---|---|
| `xo_crews.py check` | 0 problems, commanders unchanged; no crew outside these six moves |
| `xo_crews.py power` | the six crews +2 to +9 %, most on the easiest setting (Sebillian tier 6: +9 %) |
| `xo_balance.py crews`, `strikes` | both hold, all fixtures caught; against the weak player these six do at most 0.68 x his damage on Normal, limit 1.5 |
| `xo_tree.py check` | 0 errors |
| Undo | `enemies.csv` and all crew patches byte-identical to before |

## Apply (done; do not run it again, the rows would be in twice)
1. `tools/xo_crews.py`, in `SLICES`: replace `"_xo_next": 8` by `"_xo_slice8": 8, "_xo_next": 9`. `BASE[9]` and `BANDS[9]` are in already (terror 6-7: 0 to +10 %, every other crew: no change).
2. Then:
```
tail -n +2 docs/design/slice-9-handoff/enemies_rows.csv >> balance/enemies.csv     # once only
python tools/xo_crews.py write _xo_next
python tools/xo_crews.py check _xo_next              # 0 problems
python tools/xo_crews.py power _xo_next _xo_slice8   # only terror 6 and 7 move
python tools/xo_balance.py crews                     # gate 2 holds
python tools/x2.py validate _xo_next
```
**Back:** `sed -i '/^[a-z_]*,9,/d' balance/enemies.csv` (removes every row of slice 9), then `write` and `check` again.

- If the last-tier items change once more, run `xo_balance.py crews` again: the room is 3 points on day 300 and 5 in the endgame.
- **Only the game can show** whether a Walker finds its way on every terror map, and how long these turns feel.
