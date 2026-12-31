# Weapon ladder of the whole campaign (weapons agent)

Made by `python tools/xo_ladder.py table --md`; `python tools/xo_gen.py scale` prints every broken rule as `ERROR` (now 0). Nothing here is tried in game.

**How to read it**
- Day = the earliest possible day (`xo_tree.py show`). "Per turn" = `tools/xo_power.py` for a soldier with 50 TU / 50 accuracy and one with 60 / 65, five turns with reloads.
- "Armour of the day" = the armour the crews of the 45 days after the opening really wear, on Reduced and Normal (`balance/worn.csv`, from the timeline and the crew files in `mods/_xo_next`; `xo_ladder.py worn --write` after a crew change). Resistances are not counted.
- "x best so far" = against the best gun listed above it, vanilla guns included, cheap side lines not. A specialist can be below 1.00 there: then the note says what it gives at the armour it is built for, against everything the player has from an earlier day.
- The four values at 0 / 20 / 40 / 60 armour are for the 60 TU soldier.

**Rules, all for both soldiers**
1. No gun is worse than what the player already has: on the armour of the day (Division), or at the armour the branch is built for (Laser, Pulse, Sonic 0; MAG, Rail 20; AntiMatter 60).
2. No jump above 1.35 x between a gun and the best one before it. No MK step below 1.00 or above 1.25 x.
3. **Cheap side lines** may be weaker than the best gun, because they cost half as much: vanilla Gauss and Plasma, Gauss MK3, Plasma MK3.
4. Vanilla's lasers were a step back from Division MK1 (0.81 to 0.94 x at armour 0). They are patched: see the list.

**Known limits**
- Weakest AntiMatter MK1 against 60 armour: sniper 1.08 x and cannon 1.07 x Rail MK3 (goal 1.10; before 1.01 and 1.03).
- Sniper and cannon: Rail MK1 and MK2 are up to 5 % behind Sonic of the same MK at 20 armour, ahead from 30 on.
- AntiMatter MK1, and some MK2 and MK3, are below Rail and Sonic MK3 on ordinary enemies. That is their job description (spec D); MK4 beats every gun before it on the armour of its day.
- Some MK steps look large at 40 armour before day 215. Hardly anybody wears more than 35 then, so they are not judged there.

## Armour of the enemies

| From day | Mean | Share of the enemies per armour value |
|---|---|---|
| 0 | 2.6 | 0: 78 % · 5: 7 % · 15: 13 % |
| 7 | 2.9 | 0: 75 % · 5: 8 % · 15: 14 % |
| 45 | 3.3 | 0: 74 % · 5: 7 % · 10: 5 % · 15: 12 % · 25: 2 % |
| 130 | 7.3 | 0: 50 % · 5: 11 % · 10: 17 % · 12: 3 % · 20: 9 % · 25: 5 % · 30: 4 % |
| 145 | 8.4 | 0: 49 % · 5: 6 % · 10: 15 % · 12: 3 % · 20: 13 % · 25: 5 % · 30: 5 % |
| 194 | 9.8 | 0: 49 % · 10: 12 % · 12: 3 % · 15: 3 % · 20: 18 % · 25: 4 % · 30: 4 % · 35: 5 % |
| 215 | 10.8 | 0: 51 % · 10: 7 % · 12: 2 % · 15: 7 % · 20: 14 % · 25: 3 % · 30: 7 % · 35: 8 % |
| 257 | 11.8 | 0: 52 % · 10: 4 % · 15: 8 % · 20: 9 % · 25: 3 % · 30: 12 % · 35: 8 % |
| 274 | 12.4 | 0: 51 % · 10: 3 % · 15: 10 % · 20: 6 % · 25: 3 % · 30: 13 % · 35: 9 % |
| 290 | 12.6 | 0: 53 % · 15: 11 % · 20: 3 % · 25: 4 % · 30: 15 % · 35: 8 % · 45: 2 % |

## Ladder per class

### Pistol, 8 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 28 / 0 | 15 | 0 | 46 / 68 |  | 75 · 23 · 0 · 0 |  |
| 7 | Division MK1 | 35 / 4 | 18 | 16 | 60 / 89 | 1.32 / 1.32 | 94 · 51 · 11 · 0 |  |
| 45 | Division MK2 | 36 / 7 | 18 | 24 | 65 / 96 | 1.10 / 1.10 | 101 · 64 · 17 · 0 |  |
| 45 | Laser (vanilla) | 38 / 0 | 8 | 25 | 59 / 87 | 0.90 / 0.90 | 95 · 45 · 10 · 0 | built for armour 0+: 1.01 / 1.01 x |
| 45 | Laser v2 (vanilla) | 44 / 0 | 8 | 25 | 69 / 102 | 1.06 / 1.05 | 110 · 60 · 19 · 1 | built for armour 0+: 1.18 / 1.17 x |
| 130 | Division MK3 | 37 / 10 | 20 | 32 | 68 / 101 | 1.08 / 1.10 | 109 · 80 · 26 · 1 |  |
| 130 | Laser MK3 | 48 / 0 | 8 | 38 | 73 / 108 | 1.07 / 1.07 | 127 · 74 · 28 · 4 | built for armour 0+: 1.14 / 1.16 x |
| 130 | Pulse MK1 | 39 / 5 | 30 | 62 | 84 / 129 | 1.16 / 1.20 | 148 · 91 · 27 · 1 | built for armour 0+: 1.28 / 1.34 x |
| 130 | Pulse MK2 | 40 / 5 | 30 | 78 | 93 / 142 | 1.11 / 1.09 | 161 · 101 · 32 · 1 | built for armour 0+: 1.41 / 1.46 x |
| 145 | MAG MK1 | 40 / 20 | 18 | 75 | 70 / 102 | 0.77 / 0.74 | 104 · 104 · 52 · 13 | built for armour 20+: 1.08 / 1.04 x |
| 145 | MAG MK2 | 42 / 22 | 18 | 94 | 77 / 113 | 0.85 / 0.83 | 116 · 116 · 66 · 21 | built for armour 20+: 1.18 / 1.15 x |
| 145 | MAG MK3 | 44 / 24 | 18 | 112 | 86 / 127 | 0.95 / 0.92 | 128 · 128 · 82 · 30 | built for armour 20+: 1.32 / 1.28 x |
| 145 | Pulse MK3 | 42 / 5 | 30 | 94 | 103 / 145 | 1.14 / 1.06 | 169 · 109 · 38 · 3 | built for armour 0+: 1.13 / 1.05 x |
| 194 | Gauss (vanilla) | 50 / 10 | 12 | 50 | 82 / 118 | 0.83 / 0.84 | 131 · 105 · 53 · 16 | cheap side line |
| 194 | Gauss v2 (vanilla) | 57 / 10 | 12 | 50 | 95 / 136 | 0.95 / 0.97 | 149 · 123 · 71 · 29 | cheap side line |
| 194 | Rail MK1 | 55 / 30 | 9 | 125 | 98 / 142 | 0.99 / 1.01 | 143 · 143 · 117 · 65 | built for armour 20+: 1.13 / 1.11 x |
| 194 | Rail MK2 | 61 / 32 | 12 | 156 | 115 / 164 | 1.15 / 1.16 | 165 · 165 · 143 · 89 | built for armour 20+: 1.32 / 1.28 x |
| 215 | Gauss MK3 | 61 / 10 | 12 | 75 | 106 / 152 | 0.93 / 0.93 | 168 · 141 · 86 · 39 | cheap side line |
| 215 | Sonic MK1 | 56 / 5 | 9 | 125 | 113 / 163 | 0.99 / 0.99 | 191 · 140 · 73 · 26 | built for armour 0+: 1.11 / 1.13 x |
| 215 | Sonic MK2 | 57 / 5 | 9 | 156 | 129 / 189 | 1.13 / 1.15 | 221 · 163 · 87 · 32 | built for armour 0+: 1.26 / 1.31 x |
| 215 | Sonic MK3 | 62 / 5 | 11 | 188 | 144 / 214 | 1.12 / 1.13 | 248 · 188 · 108 · 47 | built for armour 0+: 1.39 / 1.47 x |
| 257 | Rail MK3 | 63 / 35 | 12 | 188 | 131 / 192 | 0.92 / 0.92 | 193 · 193 · 178 · 117 | built for armour 20+: 1.04 / 1.03 x |
| 274 | Plasma (vanilla) | 63 / 15 | 8 | 100 | 98 / 144 | 0.70 / 0.69 | 157 · 145 · 95 · 49 | cheap side line |
| 274 | Plasma v2 (vanilla) | 75 / 15 | 8 | 100 | 119 / 174 | 0.85 / 0.84 | 187 · 175 · 125 · 76 | cheap side line |
| 274 | Plasma MK3 | 84 / 15 | 10 | 110 | 140 / 200 | 1.00 / 0.96 | 214 · 201 · 150 · 99 | cheap side line |
| 274 | AntiMatter MK1 | 80 / 90 | 5 | 150 | 126 / 180 | 0.90 / 0.86 | 180 · 180 · 180 · 180 | built for armour 60+: 1.58 / 1.54 x |
| 274 | AntiMatter MK2 | 87 / 90 | 5 | 188 | 144 / 214 | 1.03 / 1.03 | 214 · 214 · 214 · 214 | built for armour 60+: 1.81 / 1.83 x |
| 274 | AntiMatter MK3 | 95 / 90 | 5 | 225 | 157 / 238 | 1.09 / 1.12 | 238 · 238 · 238 · 238 | built for armour 60+: 1.98 / 2.04 x |
| 290 | AntiMatter MK4 | 97 / 90 | - | 300 | 182 / 279 | 1.16 / 1.17 | 279 · 279 · 279 · 279 | built for armour 60+: 1.16 / 1.17 x |

### SMG, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 25 / 0 | 30 | 0 | 29 / 45 |  | 50 · 12 · 0 · 0 |  |
| 7 | Division MK1 | 31 / 4 | 30 | 19 | 37 / 58 | 1.31 / 1.31 | 62 · 30 · 4 · 0 |  |
| 45 | Division MK2 | 32 / 7 | 40 | 28 | 40 / 63 | 1.09 / 1.09 | 66 · 39 · 7 · 0 |  |
| 130 | Division MK3 | 33 / 10 | 40 | 38 | 40 / 62 | 1.08 / 1.08 | 68 · 47 · 12 · 0 |  |
| 130 | Pulse MK1 | 30 / 5 | 30 | 75 | 45 / 68 | 1.12 / 1.09 | 81 · 40 · 5 · 0 | built for armour 0+: 1.25 / 1.22 x |
| 130 | Pulse MK2 | 31 / 5 | 40 | 94 | 50 / 73 | 1.12 / 1.07 | 86 · 44 · 6 · 0 | built for armour 0+: 1.40 / 1.30 x |
| 145 | MAG MK1 | 32 / 20 | 30 | 90 | 40 / 62 | 0.82 / 0.89 | 64 · 64 · 24 · 2 | built for armour 20+: 1.34 / 1.35 x |
| 145 | MAG MK2 | 34 / 22 | 30 | 112 | 49 / 69 | 1.02 / 0.99 | 71 · 71 · 33 · 5 | built for armour 20+: 1.64 / 1.49 x |
| 145 | MAG MK3 | 35 / 24 | 30 | 135 | 56 / 76 | 1.13 / 1.09 | 77 · 77 · 42 · 9 | built for armour 20+: 1.84 / 1.62 x |
| 145 | Pulse MK3 | 33 / 5 | 40 | 112 | 52 / 75 | 0.94 / 0.99 | 91 · 50 · 9 · 0 | built for armour 0+: 1.06 / 1.07 x |
| 194 | Rail MK1 | 46 / 30 | 17 | 150 | 62 / 86 | 1.12 / 1.14 | 86 · 86 · 68 · 31 | built for armour 20+: 1.10 / 1.12 x |
| 194 | Rail MK2 | 51 / 32 | 20 | 188 | 72 / 95 | 1.16 / 1.11 | 96 · 96 · 81 · 43 | built for armour 20+: 1.27 / 1.24 x |
| 215 | Sonic MK1 | 43 / 5 | 35 | 150 | 62 / 87 | 0.86 / 0.92 | 108 · 70 · 25 · 3 | built for armour 0+: 1.06 / 1.13 x |
| 215 | Sonic MK2 | 45 / 5 | 35 | 188 | 67 / 99 | 0.94 / 1.04 | 121 · 81 · 32 · 5 | built for armour 0+: 1.14 / 1.27 x |
| 215 | Sonic MK3 | 47 / 5 | 40 | 225 | 74 / 107 | 1.04 / 1.08 | 130 · 88 · 37 · 7 | built for armour 0+: 1.25 / 1.36 x |
| 257 | Rail MK3 | 54 / 35 | 20 | 225 | 78 / 109 | 1.08 / 1.05 | 110 · 110 · 100 · 59 | built for armour 20+: 1.09 / 1.15 x |
| 274 | AntiMatter MK1 | 70 / 90 | 10 | 180 | 60 / 85 | 0.76 / 0.78 | 85 · 85 · 85 · 85 | built for armour 60+: 1.41 / 1.44 x |
| 274 | AntiMatter MK2 | 77 / 90 | 10 | 225 | 66 / 93 | 0.84 / 0.86 | 93 · 93 · 93 · 93 | built for armour 60+: 1.55 / 1.58 x |
| 274 | AntiMatter MK3 | 78 / 90 | 10 | 270 | 78 / 113 | 1.00 / 1.04 | 113 · 113 · 113 · 113 | built for armour 60+: 1.85 / 1.92 x |
| 290 | AntiMatter MK4 | 85 / 90 | - | 360 | 85 / 137 | 1.09 / 1.21 | 137 · 137 · 137 · 137 | built for armour 60+: 1.09 / 1.21 x |

### Rifle, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 34 / 0 | 30 | 0 | 51 / 75 |  | 81 · 34 · 4 · 0 |  |
| 7 | Division MK1 | 43 / 4 | 30 | 25 | 66 / 98 | 1.32 / 1.32 | 102 · 64 · 23 · 2 |  |
| 45 | Division MK2 | 45 / 7 | 40 | 38 | 75 / 103 | 1.14 / 1.07 | 107 · 76 · 32 · 6 |  |
| 45 | Laser (vanilla) | 42 / 0 | 30 | 40 | 65 / 95 | 0.87 / 0.93 | 104 · 54 · 16 · 0 | built for armour 0+: 1.02 / 1.01 x |
| 45 | Laser v2 (vanilla) | 48 / 0 | 30 | 40 | 75 / 110 | 1.00 / 1.07 | 118 · 69 · 26 · 4 | built for armour 0+: 1.17 / 1.16 x |
| 130 | Division MK3 | 47 / 10 | 50 | 50 | 81 / 110 | 1.15 / 1.09 | 117 · 92 · 43 · 11 |  |
| 130 | Laser MK3 | 49 / 0 | 30 | 60 | 79 / 115 | 0.98 / 1.05 | 135 · 80 · 32 · 5 | built for armour 0+: 1.16 / 1.14 x |
| 130 | Pulse MK1 | 45 / 5 | 50 | 100 | 92 / 136 | 1.14 / 1.18 | 152 · 101 · 40 · 6 | built for armour 0+: 1.28 / 1.28 x |
| 130 | Pulse MK2 | 47 / 5 | 80 | 125 | 110 / 146 | 1.19 / 1.07 | 162 · 110 · 46 · 9 | built for armour 0+: 1.51 / 1.37 x |
| 145 | MAG MK1 | 49 / 20 | 50 | 120 | 88 / 119 | 0.83 / 0.84 | 122 · 122 · 72 · 29 | built for armour 20+: 1.08 / 1.10 x |
| 145 | MAG MK2 | 52 / 22 | 60 | 150 | 99 / 136 | 0.93 / 0.96 | 138 · 138 · 90 · 41 | built for armour 20+: 1.21 / 1.25 x |
| 145 | MAG MK3 | 54 / 24 | 60 | 180 | 103 / 168 | 0.97 / 1.19 | 170 · 170 · 120 · 59 | built for armour 20+: 1.26 / 1.54 x |
| 145 | Pulse MK3 | 48 / 5 | 80 | 150 | 128 / 163 | 1.20 / 0.97 | 186 · 128 · 55 · 12 | built for armour 0+: 1.19 / 1.15 x |
| 194 | Gauss (vanilla) | 60 / 10 | 24 | 80 | 89 / 126 | 0.72 / 0.76 | 137 · 114 · 69 · 31 | cheap side line |
| 194 | Gauss v2 (vanilla) | 69 / 10 | 24 | 80 | 103 / 147 | 0.84 / 0.88 | 158 · 135 · 89 · 48 | cheap side line |
| 194 | Rail MK1 | 75 / 30 | 44 | 200 | 128 / 189 | 1.04 / 1.13 | 190 · 190 · 165 · 114 | built for armour 20+: 1.23 / 1.12 x |
| 194 | Rail MK2 | 78 / 32 | 51 | 250 | 146 / 204 | 1.14 / 1.08 | 205 · 205 · 184 · 131 | built for armour 20+: 1.40 / 1.20 x |
| 215 | Gauss MK3 | 73 / 10 | 24 | 120 | 118 / 168 | 0.81 / 0.82 | 183 · 158 · 108 · 61 | cheap side line |
| 215 | Sonic MK1 | 72 / 5 | 30 | 200 | 142 / 183 | 0.97 / 0.90 | 207 · 164 · 106 · 56 | built for armour 0+: 1.09 / 1.01 x |
| 215 | Sonic MK2 | 75 / 5 | 30 | 250 | 157 / 210 | 1.08 / 1.03 | 236 · 189 · 126 · 70 | built for armour 0+: 1.21 / 1.15 x |
| 215 | Sonic MK3 | 81 / 5 | 35 | 300 | 185 / 235 | 1.18 / 1.12 | 262 · 214 · 149 · 89 | built for armour 0+: 1.41 / 1.28 x |
| 257 | Rail MK3 | 86 / 35 | 51 | 300 | 170 / 232 | 0.93 / 1.00 | 232 · 232 · 219 · 165 | built for armour 20+: 1.02 / 1.09 x |
| 274 | Plasma (vanilla) | 77 / 15 | 18 | 160 | 103 / 145 | 0.57 / 0.63 | 156 · 146 · 105 · 65 | cheap side line |
| 274 | Plasma v2 (vanilla) | 90 / 15 | 18 | 160 | 122 / 172 | 0.67 / 0.74 | 182 · 172 · 132 · 91 | cheap side line |
| 274 | Plasma MK3 | 94 / 15 | 23 | 176 | 143 / 201 | 0.79 / 0.87 | 213 · 202 · 156 · 111 | cheap side line |
| 274 | AntiMatter MK1 | 103 / 90 | 23 | 240 | 149 / 213 | 0.82 / 0.92 | 213 · 213 · 213 · 213 | built for armour 60+: 1.23 / 1.29 x |
| 274 | AntiMatter MK2 | 109 / 90 | 23 | 300 | 166 / 257 | 0.92 / 1.11 | 257 · 257 · 257 · 257 | built for armour 60+: 1.37 / 1.56 x |
| 274 | AntiMatter MK3 | 115 / 90 | 23 | 360 | 175 / 271 | 0.97 / 1.06 | 271 · 271 · 271 · 271 | built for armour 60+: 1.45 / 1.65 x |
| 290 | AntiMatter MK4 | 122 / 90 | - | 480 | 207 / 300 | 1.15 / 1.11 | 300 · 300 · 300 · 300 | built for armour 60+: 1.18 / 1.11 x |

### Shotgun, 8 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 28 / 0 | 8 | 0 | 70 / 110 |  | 121 · 37 · 0 · 0 |  |
| 7 | Division MK1 | 35 / 4 | 9 | 25 | 91 / 143 | 1.32 / 1.32 | 151 · 82 · 17 · 0 |  |
| 45 | Division MK2 | 37 / 7 | 9 | 38 | 97 / 157 | 1.08 / 1.11 | 164 · 106 · 31 · 0 |  |
| 45 | Laser (vanilla) | 35 / 0 | 7 | 40 | 87 / 137 | 0.90 / 0.87 | 151 · 65 · 10 · 0 | built for armour 0+: 1.00 / 1.00 x |
| 45 | Laser v2 (vanilla) | 40 / 0 | 7 | 40 | 101 / 158 | 1.04 / 1.01 | 172 · 86 · 22 · 0 | built for armour 0+: 1.14 / 1.14 x |
| 130 | Division MK3 | 39 / 10 | 9 | 50 | 99 / 160 | 1.10 / 1.10 | 173 · 129 · 46 · 4 |  |
| 130 | Laser MK3 | 41 / 0 | 7 | 60 | 106 / 164 | 1.07 / 1.02 | 199 · 102 · 28 · 0 | built for armour 0+: 1.17 / 1.15 x |
| 130 | Pulse MK1 | 37 / 5 | 6 | 100 | 125 / 191 | 1.18 / 1.16 | 219 · 130 · 34 · 0 | built for armour 0+: 1.31 / 1.27 x |
| 130 | Pulse MK2 | 38 / 5 | 7 | 125 | 139 / 200 | 1.11 / 1.05 | 229 · 139 · 39 · 0 | built for armour 0+: 1.44 / 1.33 x |
| 145 | MAG MK1 | 39 / 20 | 9 | 120 | 104 / 164 | 0.78 / 0.84 | 168 · 168 · 82 · 19 | built for armour 20+: 1.12 / 1.21 x |
| 145 | MAG MK2 | 42 / 22 | 11 | 150 | 124 / 178 | 0.93 / 0.92 | 181 · 181 · 103 · 32 | built for armour 20+: 1.32 / 1.30 x |
| 145 | MAG MK3 | 45 / 24 | 11 | 180 | 134 / 197 | 1.00 / 1.02 | 199 · 199 · 129 · 49 | built for armour 20+: 1.41 / 1.44 x |
| 145 | Pulse MK3 | 39 / 5 | 7 | 150 | 151 / 212 | 1.13 / 1.08 | 250 · 154 · 46 · 1 | built for armour 0+: 1.12 / 1.09 x |
| 194 | Gauss (vanilla) | 50 / 10 | 6 | 80 | 124 / 179 | 0.85 / 0.88 | 198 · 158 · 80 · 25 | cheap side line |
| 194 | Gauss v2 (vanilla) | 57 / 10 | 6 | 80 | 143 / 207 | 0.99 / 1.01 | 226 · 186 · 107 · 44 | cheap side line |
| 194 | Rail MK1 | 56 / 30 | 6 | 200 | 152 / 221 | 1.05 / 1.08 | 222 · 222 · 182 · 103 | built for armour 20+: 1.13 / 1.11 x |
| 194 | Rail MK2 | 60 / 32 | 7 | 250 | 164 / 258 | 1.08 / 1.17 | 258 · 258 · 224 · 138 | built for armour 20+: 1.22 / 1.30 x |
| 215 | Gauss MK3 | 60 / 10 | 6 | 120 | 164 / 234 | 1.00 / 0.91 | 260 · 217 · 130 · 58 | cheap side line |
| 215 | Sonic MK1 | 63 / 5 | 10 | 200 | 171 / 242 | 1.04 / 0.94 | 279 · 213 · 125 · 55 | built for armour 0+: 1.11 / 1.08 x |
| 215 | Sonic MK2 | 65 / 5 | 10 | 250 | 183 / 279 | 1.07 / 1.09 | 321 · 247 · 148 · 69 | built for armour 0+: 1.19 / 1.24 x |
| 215 | Sonic MK3 | 68 / 5 | 15 | 300 | 211 / 323 | 1.15 / 1.16 | 368 · 287 · 179 · 88 | built for armour 0+: 1.36 / 1.43 x |
| 257 | Rail MK3 | 61 / 35 | 7 | 300 | 190 / 300 | 0.92 / 0.94 | 301 · 301 · 276 · 178 | built for armour 20+: 1.02 / 1.05 x |
| 274 | Plasma (vanilla) | 63 / 15 | 6 | 160 | 158 / 228 | 0.77 / 0.73 | 249 · 230 · 150 · 77 | cheap side line |
| 274 | Plasma v2 (vanilla) | 72 / 15 | 6 | 160 | 182 / 264 | 0.89 / 0.84 | 285 · 265 · 186 · 109 | cheap side line |
| 274 | Plasma MK3 | 79 / 15 | 7 | 176 | 202 / 317 | 0.99 / 1.01 | 340 · 319 · 233 · 147 | cheap side line |
| 274 | AntiMatter MK1 | 78 / 90 | 4 | 240 | 185 / 272 | 0.90 / 0.87 | 272 · 272 · 272 · 272 | built for armour 60+: 1.64 / 1.53 x |
| 274 | AntiMatter MK2 | 81 / 90 | 4 | 300 | 213 / 307 | 1.04 / 0.98 | 307 · 307 · 307 · 307 | built for armour 60+: 1.89 / 1.73 x |
| 274 | AntiMatter MK3 | 84 / 90 | 4 | 360 | 233 / 339 | 1.10 / 1.08 | 339 · 339 · 339 · 339 | built for armour 60+: 2.07 / 1.91 x |
| 290 | AntiMatter MK4 | 86 / 90 | - | 480 | 255 / 380 | 1.09 / 1.12 | 380 · 380 · 380 · 380 | built for armour 60+: 1.09 / 1.12 x |

### Sniper Rifle, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 40 / 10 | 5 | 0 | 31 / 52 |  | 53 · 40 · 15 · 2 |  |
| 7 | Division MK1 | 49 / 14 | 7 | 32 | 39 / 64 | 1.25 / 1.25 | 65 · 57 · 30 · 10 |  |
| 45 | Division MK2 | 54 / 17 | 7 | 47 | 43 / 71 | 1.11 / 1.11 | 71 · 67 · 41 · 18 |  |
| 45 | Laser (vanilla) | 49 / 10 | 5 | 50 | 38 / 63 | 0.89 / 0.89 | 65 · 51 · 26 · 8 | built for armour 0+: 1.00 / 1.00 x |
| 45 | Laser v2 (vanilla) | 56 / 10 | 5 | 50 | 44 / 73 | 1.02 / 1.02 | 74 · 61 · 34 · 14 | built for armour 0+: 1.14 / 1.14 x |
| 130 | Division MK3 | 59 / 20 | 7 | 62 | 47 / 77 | 1.09 / 1.09 | 78 · 78 · 51 · 26 |  |
| 130 | Laser MK3 | 60 / 10 | 5 | 75 | 50 / 81 | 1.07 / 1.06 | 85 · 71 · 43 · 19 | built for armour 0+: 1.17 / 1.15 x |
| 130 | Pulse MK1 | 53 / 15 | 8 | 125 | 57 / 92 | 1.15 / 1.14 | 95 · 86 · 50 · 20 | built for armour 0+: 1.32 / 1.29 x |
| 130 | Pulse MK2 | 56 / 15 | 8 | 156 | 61 / 98 | 1.06 / 1.06 | 101 · 92 · 56 · 25 | built for armour 0+: 1.40 / 1.36 x |
| 145 | MAG MK1 | 67 / 30 | 15 | 150 | 57 / 104 | 0.94 / 1.07 | 104 · 104 · 88 · 57 | built for armour 20+: 1.00 / 1.13 x |
| 145 | MAG MK2 | 71 / 32 | 15 | 188 | 60 / 110 | 1.00 / 1.06 | 110 · 110 · 98 · 67 | built for armour 20+: 1.06 / 1.20 x |
| 145 | MAG MK3 | 75 / 34 | 15 | 225 | 64 / 116 | 1.06 / 1.06 | 116 · 116 · 107 · 76 | built for armour 20+: 1.12 / 1.27 x |
| 145 | Pulse MK3 | 59 / 15 | 8 | 188 | 64 / 102 | 1.00 / 0.88 | 106 · 97 · 61 · 29 | built for armour 0+: 1.05 / 1.05 x |
| 194 | Gauss (vanilla) | 70 / 20 | 4 | 100 | 44 / 83 | 0.69 / 0.72 | 85 · 85 · 61 · 37 | cheap side line |
| 194 | Gauss v2 (vanilla) | 80 / 20 | 4 | 100 | 50 / 96 | 0.79 / 0.82 | 97 · 97 · 73 · 49 | cheap side line |
| 194 | Rail MK1 | 80 / 40 | 12 | 250 | 74 / 128 | 1.17 / 1.10 | 128 · 128 · 128 · 96 | built for armour 20+: 1.17 / 1.10 x |
| 194 | Rail MK2 | 84 / 42 | 14 | 312 | 78 / 135 | 1.05 / 1.05 | 135 · 135 · 135 · 106 | built for armour 20+: 1.23 / 1.16 x |
| 215 | Gauss MK3 | 81 / 20 | 4 | 150 | 62 / 103 | 0.79 / 0.77 | 106 · 106 · 80 · 54 | cheap side line |
| 215 | Sonic MK1 | 80 / 15 | 5 | 250 | 75 / 130 | 0.96 / 0.96 | 137 · 128 · 94 · 60 | built for armour 0+: 1.01 / 1.01 x |
| 215 | Sonic MK2 | 83 / 15 | 5 | 312 | 78 / 142 | 1.00 / 1.06 | 149 · 140 · 104 · 69 | built for armour 0+: 1.05 / 1.11 x |
| 215 | Sonic MK3 | 87 / 15 | 8 | 375 | 88 / 150 | 1.13 / 1.05 | 157 · 148 · 112 · 76 | built for armour 0+: 1.18 / 1.16 x |
| 257 | Rail MK3 | 93 / 45 | 14 | 375 | 86 / 149 | 0.99 / 1.01 | 149 · 149 · 149 · 125 | built for armour 20+: 0.99 / 1.01 x |
| 274 | Plasma (vanilla) | 90 / 30 | 6 | 200 | 71 / 118 | 0.82 / 0.79 | 119 · 119 · 106 · 79 | cheap side line |
| 274 | Plasma v2 (vanilla) | 105 / 30 | 6 | 200 | 83 / 137 | 0.96 / 0.92 | 139 · 139 · 125 · 99 | cheap side line |
| 274 | Plasma MK3 | 118 / 30 | 9 | 220 | 94 / 166 | 1.08 / 1.11 | 167 · 167 · 153 · 125 | cheap side line |
| 274 | AntiMatter MK1 | 122 / 100 | 4 | 300 | 88 / 135 | 1.01 / 0.91 | 135 · 135 · 135 · 135 | built for armour 60+: 1.21 / 1.08 x |
| 274 | AntiMatter MK2 | 134 / 100 | 4 | 375 | 110 / 158 | 1.25 / 1.06 | 158 · 158 · 158 · 158 | built for armour 60+: 1.51 / 1.26 x |
| 274 | AntiMatter MK3 | 146 / 100 | 4 | 450 | 120 / 172 | 1.09 / 1.09 | 172 · 172 · 172 · 172 | built for armour 60+: 1.65 / 1.38 x |
| 290 | AntiMatter MK4 | 154 / 100 | - | 600 | 139 / 200 | 1.16 / 1.16 | 200 · 200 · 200 · 200 | built for armour 60+: 1.16 / 1.16 x |

### Machinegun, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 0 | Ballistic (vanilla) | 34 / 0 | 75 | 0 | 83 / 121 |  | 131 · 55 · 7 · 0 |  |
| 7 | Division MK1 | 44 / 4 | 75 | 32 | 111 / 162 | 1.35 / 1.35 | 170 · 108 · 40 · 5 |  |
| 45 | Division MK2 | 49 / 7 | 75 | 47 | 125 / 183 | 1.14 / 1.14 | 189 · 139 · 65 · 17 |  |
| 45 | Laser (vanilla) | 41 / 0 | 75 | 50 | 125 / 156 | 1.00 / 0.85 | 170 · 87 · 24 · 0 | built for armour 0+: 1.17 / 1.00 x |
| 45 | Laser v2 (vanilla) | 47 / 0 | 75 | 50 | 144 / 181 | 1.16 / 0.99 | 195 · 112 · 41 · 5 | built for armour 0+: 1.34 / 1.15 x |
| 130 | Division MK3 | 54 / 10 | 75 | 62 | 135 / 198 | 1.03 / 1.14 | 209 · 170 · 93 · 35 |  |
| 130 | Laser MK3 | 53 / 0 | 75 | 75 | 151 / 189 | 1.12 / 0.96 | 219 · 137 · 61 · 15 | built for armour 0+: 1.13 / 1.13 x |
| 130 | Pulse MK1 | 60 / 5 | 75 | 125 | 179 / 234 | 1.19 / 1.19 | 255 · 191 · 107 · 44 | built for armour 0+: 1.26 / 1.31 x |
| 130 | Pulse MK2 | 63 / 5 | 90 | 156 | 189 / 269 | 1.05 / 1.15 | 291 · 222 · 130 · 58 | built for armour 0+: 1.32 / 1.50 x |
| 145 | MAG MK1 | 48 / 20 | 110 | 150 | 152 / 232 | 0.82 / 0.88 | 237 · 237 · 138 · 53 | built for armour 20+: 1.00 / 1.07 x |
| 145 | MAG MK2 | 50 / 22 | 110 | 188 | 159 / 243 | 0.86 / 0.92 | 247 · 247 · 158 · 68 | built for armour 20+: 1.04 / 1.11 x |
| 145 | MAG MK3 | 53 / 24 | 110 | 225 | 170 / 259 | 0.91 / 0.98 | 262 · 262 · 183 · 88 | built for armour 20+: 1.10 / 1.18 x |
| 145 | Pulse MK3 | 67 / 5 | 90 | 188 | 198 / 283 | 1.07 / 1.07 | 310 · 240 · 148 · 72 | built for armour 0+: 1.06 / 1.06 x |
| 194 | Gauss (vanilla) | 60 / 10 | 60 | 100 | 123 / 213 | 0.63 / 0.77 | 232 · 193 · 116 · 52 | cheap side line |
| 194 | Gauss v2 (vanilla) | 69 / 10 | 60 | 100 | 143 / 248 | 0.74 / 0.90 | 266 · 228 · 151 · 80 | cheap side line |
| 194 | Rail MK1 | 92 / 30 | 57 | 250 | 197 / 293 | 1.01 / 1.06 | 294 · 294 · 262 · 198 | built for armour 20+: 1.15 / 1.12 x |
| 194 | Rail MK2 | 101 / 32 | 66 | 312 | 236 / 322 | 1.20 / 1.10 | 323 · 323 · 297 · 233 | built for armour 20+: 1.38 / 1.23 x |
| 215 | Gauss MK3 | 74 / 10 | 69 | 150 | 168 / 267 | 0.71 / 0.83 | 290 · 251 · 172 · 99 | cheap side line |
| 215 | Sonic MK1 | 72 / 5 | 44 | 250 | 217 / 319 | 0.92 / 0.99 | 361 · 286 · 186 · 98 | built for armour 0+: 1.04 / 1.12 x |
| 215 | Sonic MK2 | 75 / 5 | 44 | 312 | 260 / 347 | 1.10 / 1.08 | 391 · 313 · 208 · 115 | built for armour 0+: 1.24 / 1.21 x |
| 215 | Sonic MK3 | 81 / 5 | 51 | 375 | 295 / 406 | 1.13 / 1.17 | 453 · 369 · 257 · 153 | built for armour 0+: 1.39 / 1.40 x |
| 257 | Rail MK3 | 104 / 35 | 66 | 375 | 278 / 372 | 0.96 / 0.93 | 373 · 373 · 355 · 283 | built for armour 20+: 1.04 / 1.01 x |
| 274 | Plasma (vanilla) | 77 / 15 | 45 | 200 | 151 / 249 | 0.52 / 0.63 | 268 · 250 · 181 · 112 | cheap side line |
| 274 | Plasma v2 (vanilla) | 90 / 15 | 45 | 200 | 178 / 294 | 0.62 / 0.74 | 313 · 295 · 226 · 156 | cheap side line |
| 274 | Plasma MK3 | 98 / 15 | 52 | 220 | 195 / 358 | 0.68 / 0.90 | 378 · 359 · 282 · 205 | cheap side line |
| 274 | AntiMatter MK1 | 135 / 90 | 34 | 300 | 247 / 367 | 0.86 / 0.92 | 367 · 367 · 367 · 367 | built for armour 60+: 1.17 / 1.30 x |
| 274 | AntiMatter MK2 | 153 / 90 | 34 | 375 | 280 / 447 | 0.97 / 1.12 | 447 · 447 · 447 · 447 | built for armour 60+: 1.32 / 1.58 x |
| 274 | AntiMatter MK3 | 161 / 90 | 34 | 450 | 294 / 470 | 1.02 / 1.05 | 470 · 470 · 470 · 470 | built for armour 60+: 1.39 / 1.66 x |
| 290 | AntiMatter MK4 | 169 / 90 | - | 600 | 309 / 575 | 1.05 / 1.22 | 575 · 575 · 575 · 575 | built for armour 60+: 1.05 / 1.22 x |

### Minigun, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 7 | Division MK1 | 29 / 4 | 150 | 38 | 123 / 129 |  | 138 · 62 · 5 · 0 |  |
| 45 | Division MK2 | 30 / 7 | 150 | 56 | 129 / 135 | 1.06 / 1.06 | 142 · 81 · 12 · 0 |  |
| 130 | Division MK3 | 31 / 10 | 150 | 75 | 128 / 134 | 1.08 / 1.08 | 147 · 100 · 21 · 0 |  |
| 130 | Pulse MK1 | 28 / 5 | 180 | 150 | 124 / 157 | 0.97 / 1.17 | 188 · 88 · 6 · 0 | built for armour 0+: 1.09 / 1.32 x |
| 130 | Pulse MK2 | 30 / 5 | 180 | 188 | 134 / 170 | 1.05 / 1.08 | 202 · 101 · 11 · 0 | built for armour 0+: 1.17 / 1.42 x |
| 145 | MAG MK1 | 24 / 20 | 180 | 180 | 119 / 126 | 0.93 / 0.77 | 131 · 131 · 29 · 0 | built for armour 20+: 1.31 / 1.30 x |
| 145 | MAG MK2 | 25 / 22 | 220 | 225 | 135 / 141 | 1.05 / 0.86 | 145 · 145 · 44 · 0 | built for armour 20+: 1.47 / 1.44 x |
| 145 | MAG MK3 | 28 / 24 | 220 | 270 | 153 / 160 | 1.13 / 0.98 | 163 · 163 · 70 · 4 | built for armour 20+: 1.64 / 1.61 x |
| 145 | Pulse MK3 | 31 / 5 | 220 | 225 | 146 / 189 | 0.95 / 1.16 | 232 · 120 · 16 · 0 | built for armour 0+: 1.13 / 1.15 x |
| 194 | Rail MK1 | 39 / 30 | 158 | 300 | 173 / 183 | 1.14 / 1.02 | 184 · 184 · 137 · 49 | built for armour 20+: 1.11 / 1.13 x |
| 194 | Rail MK2 | 44 / 32 | 182 | 375 | 196 / 207 | 1.13 / 1.13 | 208 · 208 · 170 · 78 | built for armour 20+: 1.26 / 1.28 x |
| 215 | Sonic MK1 | 46 / 5 | 173 | 300 | 178 / 215 | 0.91 / 1.04 | 263 · 177 · 72 · 12 | built for armour 0+: 1.11 / 1.13 x |
| 215 | Sonic MK2 | 49 / 5 | 173 | 375 | 192 / 232 | 0.98 / 1.08 | 280 · 194 · 87 · 20 | built for armour 0+: 1.18 / 1.21 x |
| 215 | Sonic MK3 | 50 / 5 | 199 | 450 | 216 / 268 | 1.11 / 1.15 | 321 · 225 · 103 · 26 | built for armour 0+: 1.32 / 1.39 x |
| 257 | Rail MK3 | 50 / 35 | 182 | 450 | 222 / 235 | 1.05 / 0.90 | 236 · 236 · 213 · 118 | built for armour 20+: 1.14 / 1.05 x |
| 274 | AntiMatter MK1 | 54 / 90 | 90 | 360 | 179 / 198 | 0.81 / 0.77 | 198 · 198 · 198 · 198 | built for armour 60+: 1.61 / 1.68 x |
| 274 | AntiMatter MK2 | 62 / 90 | 90 | 450 | 206 / 227 | 0.93 / 0.88 | 227 · 227 · 227 · 227 | built for armour 60+: 1.84 / 1.93 x |
| 274 | AntiMatter MK3 | 71 / 90 | 90 | 540 | 236 / 260 | 1.06 / 1.01 | 260 · 260 · 260 · 260 | built for armour 60+: 2.11 / 2.21 x |
| 290 | AntiMatter MK4 | 75 / 90 | - | 720 | 271 / 299 | 1.15 / 1.15 | 299 · 299 · 299 · 299 | built for armour 60+: 1.15 / 1.15 x |

### Cannon, 15 tiles

| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |
|---|---|---|---|---|---|---|---|---|
| 7 | Division MK1 | 67 / 14 | 6 | 38 | 57 / 90 |  | 90 · 82 · 55 · 30 |  |
| 45 | Division MK2 | 72 / 17 | 6 | 56 | 65 / 98 | 1.15 / 1.10 | 98 · 94 · 67 · 40 |  |
| 130 | Division MK3 | 78 / 20 | 6 | 75 | 70 / 107 | 1.09 / 1.12 | 109 · 109 · 81 · 53 |  |
| 130 | Pulse MK1 | 88 / 15 | 3 | 150 | 83 / 117 | 1.18 / 1.09 | 120 · 113 · 86 · 59 | built for armour 0+: 1.29 / 1.22 x |
| 130 | Pulse MK2 | 90 / 15 | 3 | 188 | 88 / 136 | 1.06 / 1.16 | 139 · 131 · 100 · 69 | built for armour 0+: 1.37 / 1.41 x |
| 145 | MAG MK1 | 97 / 30 | 6 | 180 | 88 / 132 | 1.01 / 0.98 | 132 · 132 · 119 · 91 | built for armour 20+: 1.04 / 1.01 x |
| 145 | MAG MK2 | 102 / 32 | 7 | 225 | 98 / 151 | 1.12 / 1.11 | 151 · 151 · 139 · 109 | built for armour 20+: 1.16 / 1.15 x |
| 145 | MAG MK3 | 109 / 34 | 7 | 270 | 105 / 161 | 1.07 / 1.07 | 161 · 161 · 152 · 123 | built for armour 20+: 1.24 / 1.23 x |
| 145 | Pulse MK3 | 92 / 15 | 3 | 225 | 99 / 151 | 0.94 / 0.94 | 155 · 146 · 113 · 79 | built for armour 0+: 1.13 / 1.11 x |
| 194 | Rail MK1 | 168 / 40 | 6 | 300 | 120 / 176 | 1.14 / 1.10 | 176 · 176 · 176 · 155 | built for armour 20+: 1.14 / 1.10 x |
| 194 | Rail MK2 | 169 / 42 | 8 | 375 | 132 / 185 | 1.10 / 1.05 | 185 · 185 · 185 · 165 | built for armour 20+: 1.26 / 1.15 x |
| 215 | Sonic MK1 | 100 / 15 | 7 | 300 | 127 / 189 | 0.96 / 1.02 | 197 · 187 · 148 · 108 | built for armour 0+: 1.00 / 1.06 x |
| 215 | Sonic MK2 | 102 / 15 | 7 | 375 | 138 / 195 | 1.05 / 1.03 | 202 · 192 · 153 · 113 | built for armour 0+: 1.09 / 1.09 x |
| 215 | Sonic MK3 | 110 / 15 | 8 | 450 | 156 / 224 | 1.13 / 1.15 | 233 · 222 · 180 · 137 | built for armour 0+: 1.23 / 1.26 x |
| 257 | Rail MK3 | 197 / 45 | 8 | 450 | 154 / 228 | 0.99 / 1.03 | 228 · 228 · 228 · 211 | built for armour 20+: 1.00 / 1.03 x |
| 274 | AntiMatter MK1 | 189 / 100 | 4 | 360 | 154 / 224 | 1.00 / 0.98 | 224 · 224 · 224 · 224 | built for armour 60+: 1.08 / 1.06 x |
| 274 | AntiMatter MK2 | 215 / 100 | 4 | 450 | 183 / 265 | 1.19 / 1.16 | 265 · 265 · 265 · 265 | built for armour 60+: 1.29 / 1.25 x |
| 274 | AntiMatter MK3 | 230 / 100 | 4 | 540 | 196 / 283 | 1.07 / 1.07 | 283 · 283 · 283 · 283 | built for armour 60+: 1.38 / 1.34 x |
| 290 | AntiMatter MK4 | 232 / 100 | - | 720 | 237 / 344 | 1.21 / 1.21 | 344 · 344 · 344 · 344 | built for armour 60+: 1.21 / 1.21 x |

## Changed numbers, one by one

Against the state before this pass (slices 2 to 5 as built in `mods/_xo_next`; the frozen slices keep the old numbers). TU = Time Units per fire mode. Last column = per turn on the armour of the day, 60 TU soldier. Gauss MK3 and Plasma MK3 did not change.

| Gun | Damage | Penetration | Clip | TU per mode | Per turn |
|---|---|---|---|---|---|
| Division MK1 Pistol | 35 | 5 -> 4 | 18 | 10/16 | 89 -> 89 (x0.99) |
| Division MK1 SMG | 31 | 5 -> 4 | 30 | 12/25/26/31 | 58 -> 58 (x0.99) |
| Division MK1 Rifle | 42 -> 43 | 5 -> 4 | 40 -> 30 | 12/25/26/31 | 96 -> 98 (x1.02) |
| Division MK1 Shotgun | 35 | 5 -> 4 | 10 -> 9 | 16/22 | 144 -> 142 (x0.99) |
| Division MK1 Sniper Rifle | 49 | 15 -> 14 | 7 | 25/33 | 65 -> 64 (x1.00) |
| Division MK1 Machinegun | 42 -> 44 | 5 -> 4 | 75 | 27/39 | 156 -> 162 (x1.04) |
| Division MK1 Minigun | 25 -> 29 | 5 -> 4 | 150 | 31/44 | 111 -> 128 (x1.16) |
| Division MK1 Cannon | 67 | 15 -> 14 | 6 | 21/29 | 90 -> 90 (x1.00) |
| Division MK2 Pistol | 39 -> 36 | 7 | 18 | 10/16 -> 10/14 | 100 -> 96 (x0.96) |
| Division MK2 SMG | 35 -> 32 | 7 | 30 -> 40 | 12/25/26/31 | 67 -> 63 (x0.94) |
| Division MK2 Rifle | 47 -> 45 | 7 | 40 | 12/25/26/31 | 108 -> 103 (x0.96) |
| Division MK2 Shotgun | 39 -> 37 | 7 | 12 -> 9 | 16/22 -> 15/21 | 161 -> 157 (x0.97) |
| Division MK2 Sniper Rifle | 55 -> 54 | 17 | 7 | 25/33 -> 24/32 | 72 -> 71 (x0.98) |
| Division MK2 Machinegun | 47 -> 49 | 7 | 75 | 27/39 | 175 -> 183 (x1.04) |
| Division MK2 Minigun | 28 -> 30 | 7 | 150 | 31/44; shots 25/40 -> 20/40 | 125 -> 135 (x1.08) |
| Division MK2 Cannon | 75 -> 72 | 17 | 6 | 21/29/36 | 102 -> 98 (x0.96) |
| Laser (vanilla) Pistol | 33 -> 38 | 0 | 8 | 10/16 | 74 -> 87 (x1.17) |
| Laser (vanilla) Rifle | 40 -> 42 | 0 | 15 -> 30 | 12/25/26/31 | 82 -> 96 (x1.17) |
| Laser (vanilla) Shotgun | 33 -> 35 | 0 | 4 -> 7 | 16/22 | 110 -> 137 (x1.24) |
| Laser (vanilla) Sniper Rifle | 46 -> 49 | 10 | 5 | 25/33 | 59 -> 63 (x1.07) |
| Laser (vanilla) Machinegun | 40 -> 41 | 0 | 45 -> 75 | 27/39 | 137 -> 156 (x1.14) |
| Laser v2 (vanilla) Pistol | 38 -> 44 | 0 | 8 | 10/16 | 87 -> 102 (x1.17) |
| Laser v2 (vanilla) Rifle | 46 -> 48 | 0 | 15 -> 30 | 12/25/26/31 | 95 -> 110 (x1.16) |
| Laser v2 (vanilla) Shotgun | 38 -> 40 | 0 | 4 -> 7 | 16/22 | 129 -> 158 (x1.23) |
| Laser v2 (vanilla) Sniper Rifle | 54 -> 56 | 10 | 5 | 25/33 | 70 -> 73 (x1.04) |
| Laser v2 (vanilla) Machinegun | 46 -> 47 | 0 | 45 -> 75 | 27/39 | 159 -> 181 (x1.14) |
| Division MK3 Pistol | 43 -> 37 | 10 | 18 -> 20 | 8/12 -> 10/14 | 138 -> 101 (x0.73) |
| Division MK3 SMG | 38 -> 33 | 10 | 30 -> 40 | 12/25/26/31 | 70 -> 62 (x0.89) |
| Division MK3 Rifle | 52 -> 47 | 10 | 40 -> 50 | 12/25/26/31; shots 1/1/4/13 -> 1/1/3/10 | 148 -> 110 (x0.74) |
| Division MK3 Shotgun | 43 -> 39 | 10 | 14 -> 9 | 16/22 -> 15/21 | 183 -> 160 (x0.88) |
| Division MK3 Sniper Rifle | 60 -> 59 | 20 | 7 | 25/33 -> 23/31 | 78 -> 77 (x0.98) |
| Division MK3 Machinegun | 52 -> 54 | 10 | 75 | 27/39 | 203 -> 198 (x0.97) |
| Division MK3 Minigun | 31 | 10 | 150 | 31/44; shots 30/40 -> 20/40 | 148 -> 134 (x0.91) |
| Division MK3 Cannon | 80 -> 78 | 20 | 6 | 21/29/36 -> 20/28/35 | 108 -> 108 (x0.99) |
| Laser MK3 Pistol | 44 -> 48 | 0 | 8 | 10/16 | 98 -> 108 (x1.11) |
| Laser MK3 Rifle | 53 -> 49 | 0 | 15 -> 30 | 12/25/26/31 | 114 -> 115 (x1.00) |
| Laser MK3 Shotgun | 44 -> 41 | 0 | 4 -> 7 | 16/22 | 153 -> 164 (x1.07) |
| Laser MK3 Sniper Rifle | 62 -> 60 | 10 | 5 | 25/33 | 84 -> 81 (x0.97) |
| Laser MK3 Machinegun | 53 | 0 | 45 -> 75 | 27/39 | 170 -> 189 (x1.11) |
| Pulse MK1 Pistol | 34 -> 39 | 5 | 30 | 8/12 | 111 -> 130 (x1.17) |
| Pulse MK1 SMG | 34 -> 30 | 5 | 30 | 10/20/21/25 -> 9/19/20/24 | 71 -> 68 (x0.95) |
| Pulse MK1 Rifle | 39 -> 45 | 5 | 50 | 10/20/21/25 -> 10/21/22/26 | 122 -> 136 (x1.11) |
| Pulse MK1 Shotgun | 32 -> 37 | 5 | 6 | 12/18 | 161 -> 191 (x1.18) |
| Pulse MK1 Sniper Rifle | 46 -> 53 | 15 | 8 | 20/27 -> 21/28 | 80 -> 92 (x1.16) |
| Pulse MK1 Machinegun | 48 -> 60 | 5 | 75 | 21/31 -> 22/33 | 183 -> 234 (x1.28) |
| Pulse MK1 Minigun | 22 -> 28 | 5 | 180 | 25/35 -> 26/37 | 139 -> 157 (x1.13) |
| Pulse MK1 Cannon | 87 -> 88 | 15 | 3 | 17/23 -> 14/20 | 108 -> 118 (x1.08) |
| Pulse MK2 Pistol | 36 -> 40 | 5 | 45 -> 30 | 8/12 -> 8/11 | 118 -> 142 (x1.20) |
| Pulse MK2 SMG | 36 -> 31 | 5 | 30 -> 40 | 10/20/21/25 -> 9/19/20/24 | 76 -> 73 (x0.95) |
| Pulse MK2 Rifle | 42 -> 47 | 5 | 90 -> 80 | 10/20/21/25 -> 10/21/22/26 | 143 -> 146 (x1.02) |
| Pulse MK2 Shotgun | 35 -> 38 | 5 | 8 -> 7 | 12/18 | 184 -> 200 (x1.09) |
| Pulse MK2 Sniper Rifle | 51 -> 56 | 15 | 15 -> 8 | 20/27 | 98 -> 98 (x0.99) |
| Pulse MK2 Machinegun | 52 -> 63 | 5 | 75 -> 90 | 21/31 -> 22/33 | 200 -> 269 (x1.34) |
| Pulse MK2 Minigun | 24 -> 30 | 5 | 300 -> 180 | 25/35 -> 26/37 | 192 -> 170 (x0.89) |
| Pulse MK2 Cannon | 95 -> 90 | 15 | 4 -> 3 | 17/23 -> 12/17 | 130 -> 136 (x1.05) |
| MAG MK1 Pistol | 51 -> 40 | 20 | 18 | 10/16 | 131 -> 102 (x0.78) |
| MAG MK1 Rifle | 59 -> 49 | 20 | 50 | 12/25/26/31 | 144 -> 119 (x0.83) |
| MAG MK1 Shotgun | 45 -> 39 | 20 | 9 | 16/22 | 190 -> 164 (x0.86) |
| MAG MK1 Sniper Rifle | 68 -> 67 | 30 | 15 | 25/33 | 105 -> 104 (x0.99) |
| MAG MK1 Machinegun | 56 -> 48 | 20 | 63 -> 110 | 27/39 -> 29/42 | 244 -> 232 (x0.95) |
| MAG MK1 Minigun | 33 -> 24 | 20 | 180 | 31/44 -> 32/46 | 175 -> 126 (x0.72) |
| MAG MK1 Cannon | 89 -> 97 | 30 | 6 | 21/29/36 | 121 -> 132 (x1.09) |
| MAG MK2 Pistol | 56 -> 42 | 22 | 18 | 10/16 -> 10/14 | 144 -> 114 (x0.79) |
| MAG MK2 SMG | 35 -> 34 | 22 | 30 | 12/25/26/31 -> 12/24/25/30 | 68 -> 69 (x1.01) |
| MAG MK2 Rifle | 64 -> 52 | 22 | 50 -> 60 | 12/25/26/31 | 157 -> 136 (x0.87) |
| MAG MK2 Shotgun | 49 -> 42 | 22 | 9 -> 11 | 16/22 | 208 -> 178 (x0.86) |
| MAG MK2 Sniper Rifle | 75 -> 71 | 32 | 15 | 25/33 -> 24/32 | 116 -> 110 (x0.95) |
| MAG MK2 Machinegun | 61 -> 50 | 22 | 63 -> 110 | 27/39 -> 28/41 | 268 -> 243 (x0.91) |
| MAG MK2 Minigun | 34 -> 25 | 22 | 180 -> 220 | 31/44 -> 32/46 | 182 -> 141 (x0.78) |
| MAG MK2 Cannon | 97 -> 102 | 32 | 6 -> 7 | 21/29/36 | 132 -> 151 (x1.14) |
| MAG MK3 Pistol | 61 -> 44 | 24 | 18 | 10/16 -> 9/13 | 158 -> 127 (x0.80) |
| MAG MK3 SMG | 38 -> 35 | 24 | 30 | 12/25/26/31 -> 11/22/23/27 | 75 -> 76 (x1.01) |
| MAG MK3 Rifle | 70 -> 54 | 24 | 50 -> 60 | 12/25/26/31 -> 12/24/25/30 | 173 -> 168 (x0.98) |
| MAG MK3 Shotgun | 53 -> 45 | 24 | 9 -> 11 | 16/22 -> 15/21 | 226 -> 197 (x0.87) |
| MAG MK3 Sniper Rifle | 82 -> 75 | 34 | 15 | 25/33 -> 23/31 | 127 -> 116 (x0.91) |
| MAG MK3 Machinegun | 67 -> 53 | 24 | 78 -> 110 | 27/39 | 328 -> 259 (x0.79) |
| MAG MK3 Minigun | 36 -> 28 | 24 | 240 -> 220 | 31/44 | 206 -> 160 (x0.77) |
| MAG MK3 Cannon | 106 -> 109 | 34 | 6 -> 7 | 21/29/36 -> 20/28/35 | 145 -> 161 (x1.11) |
| Pulse MK3 Pistol | 39 -> 42 | 5 | 45 -> 30 | 8/12 -> 7/11 | 126 -> 145 (x1.16) |
| Pulse MK3 SMG | 39 -> 33 | 5 | 30 -> 40 | 10/20/21/25 -> 9/18/19/23 | 81 -> 75 (x0.93) |
| Pulse MK3 Rifle | 45 -> 48 | 5 | 90 -> 80 | 10/20/21/25 -> 9/18/19/23 | 150 -> 163 (x1.09) |
| Pulse MK3 Shotgun | 38 -> 39 | 5 | 10 -> 7 | 12/18 -> 11/16 | 209 -> 212 (x1.02) |
| Pulse MK3 Sniper Rifle | 55 -> 59 | 15 | 15 -> 8 | 20/27 -> 19/26 | 106 -> 102 (x0.97) |
| Pulse MK3 Machinegun | 57 -> 67 | 5 | 75 -> 90 | 21/31 -> 21/32 | 217 -> 283 (x1.30) |
| Pulse MK3 Minigun | 26 -> 31 | 5 | 450 -> 220 | 25/35 -> 26/37 | 201 -> 189 (x0.94) |
| Pulse MK3 Cannon | 103 -> 92 | 15 | 6 -> 3 | 17/23 -> 10/14 | 156 -> 151 (x0.97) |
| Rail MK1 Pistol | 68 -> 55 | 30 | 9 | 10/16 | 176 -> 142 (x0.81) |
| Rail MK1 SMG | 44 -> 46 | 30 | 15 -> 17 | 12/23/24/29 -> 12/24/25/30 | 83 -> 86 (x1.03) |
| Rail MK1 Rifle | 84 -> 75 | 30 | 25 -> 44 | 13/27/28/34 -> 13/26/27/32 | 192 -> 189 (x0.98) |
| Rail MK1 Shotgun | 64 -> 56 | 30 | 6 | 16/22 | 252 -> 221 (x0.87) |
| Rail MK1 Sniper Rifle | 100 -> 80 | 40 | 5 -> 12 | 25/33 -> 25/34 | 140 -> 128 (x0.91) |
| Rail MK1 Machinegun | 114 -> 92 | 30 | 44 -> 57 | 28/41 -> 27/40 | 363 -> 293 (x0.81) |
| Rail MK1 Minigun | 62 -> 39 | 30 | 90 -> 158 | 34/49 | 233 -> 183 (x0.78) |
| Rail MK1 Cannon | 149 -> 168 | 40 | 8 -> 6 | 23/32 -> 25/35 | 173 -> 176 (x1.02) |
| Rail MK2 Pistol | 75 -> 61 | 34 -> 32 | 11 -> 12 | 10/16 | 199 -> 164 (x0.82) |
| Rail MK2 SMG | 45 -> 51 | 34 -> 32 | 19 -> 20 | 12/23/24/29 -> 12/24/25/30 | 91 -> 95 (x1.04) |
| Rail MK2 Rifle | 94 -> 78 | 34 -> 32 | 38 -> 51 | 13/27/28/34 -> 13/26/27/32 | 218 -> 204 (x0.93) |
| Rail MK2 Shotgun | 68 -> 60 | 34 -> 32 | 7 | 16/22 | 293 -> 258 (x0.88) |
| Rail MK2 Sniper Rifle | 104 -> 84 | 44 -> 42 | 9 -> 14 | 25/33 -> 25/34 | 154 -> 135 (x0.87) |
| Rail MK2 Machinegun | 122 -> 101 | 34 -> 32 | 51 -> 66 | 28/41 -> 27/40 | 390 -> 322 (x0.83) |
| Rail MK2 Minigun | 67 -> 44 | 34 -> 32 | 122 -> 182 | 34/49 | 266 -> 207 (x0.78) |
| Rail MK2 Cannon | 158 -> 169 | 44 -> 42 | 9 -> 8 | 23/32 -> 25/35 | 190 -> 185 (x0.97) |
| Sonic MK1 Pistol | 67 -> 56 | 5 | 9 | 9/14 -> 7/11 | 163 -> 163 (x1.00) |
| Sonic MK1 SMG | 46 -> 43 | 5 | 30 -> 35 | 10/20/21/25 | 92 -> 87 (x0.95) |
| Sonic MK1 Rifle | 70 -> 72 | 5 | 35 -> 30 | 10/20/21/25 | 187 -> 183 (x0.98) |
| Sonic MK1 Shotgun | 60 -> 63 | 5 | 8 -> 10 | 14/20 -> 14/21 | 255 -> 242 (x0.95) |
| Sonic MK1 Sniper Rifle | 90 -> 80 | 15 | 4 -> 5 | 21/28 -> 21/29 | 138 -> 130 (x0.94) |
| Sonic MK1 Machinegun | 110 -> 72 | 5 | 48 -> 44 | 28/41 -> 18/27 | 353 -> 319 (x0.90) |
| Sonic MK1 Minigun | 52 -> 46 | 5 | 150 -> 173 | 30/42 -> 28/40 | 249 -> 215 (x0.86) |
| Sonic MK1 Cannon | 112 -> 100 | 15 | 6 -> 7 | 17/24/31 -> 14/20/25 | 170 -> 189 (x1.11) |
| Sonic MK2 Pistol | 68 -> 57 | 5 | 9 | 8/12 -> 6/10 | 190 -> 189 (x0.99) |
| Sonic MK2 SMG | 47 -> 45 | 5 | 30 -> 35 | 9/18/19/22 -> 9/18/19/23 | 105 -> 99 (x0.94) |
| Sonic MK2 Rifle | 76 -> 75 | 5 | 35 -> 30 | 9/18/19/23 -> 9/17/18/22 | 219 -> 210 (x0.96) |
| Sonic MK2 Shotgun | 61 -> 65 | 5 | 8 -> 10 | 12/18 -> 13/19 | 278 -> 279 (x1.01) |
| Sonic MK2 Sniper Rifle | 98 -> 83 | 15 | 4 -> 5 | 19/26 -> 20/27 | 151 -> 142 (x0.95) |
| Sonic MK2 Machinegun | 114 -> 75 | 5 | 48 -> 44 | 26/38 -> 16/23 | 367 -> 347 (x0.95) |
| Sonic MK2 Minigun | 56 -> 49 | 5 | 150 -> 173 | 28/40 -> 26/36 | 272 -> 232 (x0.85) |
| Sonic MK2 Cannon | 117 -> 102 | 15 | 6 -> 7 | 16/22/28 -> 13/18/23 | 190 -> 195 (x1.02) |
| Sonic MK3 Pistol | 74 -> 62 | 5 | 11 | 8/12 -> 6/10 | 213 -> 214 (x1.01) |
| Sonic MK3 SMG | 49 -> 47 | 5 | 38 -> 40 | 9/18/19/22 -> 9/18/19/23 | 118 -> 107 (x0.90) |
| Sonic MK3 Rifle | 83 -> 81 | 5 | 40 -> 35 | 9/18/19/23 -> 9/17/18/22 | 245 -> 235 (x0.96) |
| Sonic MK3 Shotgun | 66 -> 68 | 5 | 14 -> 15 | 12/18 -> 13/19 | 317 -> 323 (x1.02) |
| Sonic MK3 Sniper Rifle | 101 -> 87 | 15 | 8 | 19/26 -> 20/27 | 175 -> 150 (x0.86) |
| Sonic MK3 Machinegun | 118 -> 81 | 5 | 55 -> 51 | 26/38 -> 16/23 | 423 -> 406 (x0.96) |
| Sonic MK3 Minigun | 57 -> 50 | 5 | 188 -> 199 | 28/40 -> 26/36 | 312 -> 268 (x0.86) |
| Sonic MK3 Cannon | 127 -> 110 | 15 | 8 | 16/22/28 -> 13/18/23 | 227 -> 224 (x0.99) |
| Rail MK3 Pistol | 77 -> 63 | 38 -> 35 | 11 -> 12 | 9/14 | 232 -> 192 (x0.83) |
| Rail MK3 SMG | 47 -> 54 | 38 -> 35 | 19 -> 20 | 10/21/22/26 -> 11/22/23/28 | 102 -> 109 (x1.07) |
| Rail MK3 Rifle | 102 -> 86 | 38 -> 35 | 38 -> 51 | 13/25/27/32 -> 12/24/25/31 | 258 -> 232 (x0.90) |
| Rail MK3 Shotgun | 69 -> 61 | 38 -> 35 | 7 | 14/20 | 339 -> 300 (x0.88) |
| Rail MK3 Sniper Rifle | 118 -> 93 | 48 -> 45 | 9 -> 14 | 23/31 -> 24/32 | 175 -> 149 (x0.85) |
| Rail MK3 Machinegun | 126 -> 104 | 38 -> 35 | 51 -> 66 | 26/38 -> 22/32 | 402 -> 372 (x0.93) |
| Rail MK3 Minigun | 68 -> 50 | 38 -> 35 | 122 -> 182 | 26/36 -> 31/43 | 309 -> 235 (x0.76) |
| Rail MK3 Cannon | 161 -> 197 | 48 -> 45 | 9 -> 8 | 20/28 -> 24/33 | 227 -> 228 (x1.01) |
| AntiMatter MK1 Pistol | 82 -> 80 | 90 | 5 | 12/19 | 184 -> 180 (x0.98) |
| AntiMatter MK1 SMG | 47 -> 70 | 90 | 10 | 16/31/33/39 -> 17/35/36/44 | 61 -> 85 (x1.40) |
| AntiMatter MK1 Rifle | 112 -> 103 | 90 | 10 -> 23 | 14/29/30/36 -> 16/31/33/39 | 223 -> 213 (x0.95) |
| AntiMatter MK1 Shotgun | 73 -> 78 | 90 | 4 | 20/29 | 255 -> 272 (x1.07) |
| AntiMatter MK1 Sniper Rifle | 143 -> 122 | 100 | 4 | 27/37 -> 28/38 | 159 -> 135 (x0.85) |
| AntiMatter MK1 Machinegun | 88 -> 135 | 90 | 56 -> 34 | 29/43 -> 36/53 | 387 -> 367 (x0.95) |
| AntiMatter MK1 Minigun | 64 -> 54 | 90 | 90 | 36/50 | 235 -> 198 (x0.84) |
| AntiMatter MK1 Cannon | 186 -> 189 | 100 | 4 | 23/33 -> 24/34 | 220 -> 224 (x1.02) |
| AntiMatter MK2 Pistol | 89 -> 87 | 90 | 5 | 12/19 | 219 -> 214 (x0.98) |
| AntiMatter MK2 SMG | 50 -> 77 | 90 | 10 | 16/31/33/39 -> 17/35/36/44 | 72 -> 94 (x1.29) |
| AntiMatter MK2 Rifle | 113 -> 109 | 90 | 10 -> 23 | 14/29/30/36 -> 16/31/33/39 | 234 -> 257 (x1.10) |
| AntiMatter MK2 Shotgun | 76 -> 81 | 90 | 4 | 20/29 | 288 -> 307 (x1.07) |
| AntiMatter MK2 Sniper Rifle | 146 -> 134 | 100 | 4 | 27/37 -> 28/38 | 172 -> 158 (x0.92) |
| AntiMatter MK2 Machinegun | 98 -> 153 | 90 | 56 -> 34 | 29/43 -> 36/53 | 431 -> 447 (x1.04) |
| AntiMatter MK2 Minigun | 74 -> 62 | 90 | 90 | 36/50 | 271 -> 227 (x0.84) |
| AntiMatter MK2 Cannon | 206 -> 215 | 100 | 4 | 23/33 -> 24/34 | 254 -> 265 (x1.04) |
| AntiMatter MK3 Pistol | 97 -> 95 | 90 | 5 | 12/17 | 243 -> 238 (x0.98) |
| AntiMatter MK3 SMG | 51 -> 78 | 90 | 10 | 14/27/29/34 -> 16/31/33/39 | 82 -> 113 (x1.38) |
| AntiMatter MK3 Rifle | 120 -> 115 | 90 | 10 -> 23 | 13/26/27/32 -> 15/29/31/37 | 285 -> 271 (x0.95) |
| AntiMatter MK3 Shotgun | 79 -> 84 | 90 | 4 | 18/26 | 319 -> 339 (x1.06) |
| AntiMatter MK3 Sniper Rifle | 163 -> 146 | 100 | 4 | 26/35 | 192 -> 172 (x0.90) |
| AntiMatter MK3 Machinegun | 99 -> 161 | 90 | 56 -> 34 | 28/41 -> 34/51 | 435 -> 470 (x1.08) |
| AntiMatter MK3 Minigun | 85 -> 71 | 90 | 90 | 32/46 | 312 -> 260 (x0.84) |
| AntiMatter MK3 Cannon | 220 -> 230 | 100 | 4 | 22/31 | 271 -> 283 (x1.05) |
| AntiMatter MK4 Pistol | 99 -> 97 | 90 | sealed | 12/17 | 285 -> 279 (x0.98) |
| AntiMatter MK4 SMG | 55 -> 85 | 90 | sealed | 14/27/29/34 -> 16/31/33/39 | 88 -> 137 (x1.54) |
| AntiMatter MK4 Rifle | 121 -> 122 | 90 | sealed | 13/26/27/32 -> 15/29/31/37 | 358 -> 300 (x0.84) |
| AntiMatter MK4 Shotgun | 81 -> 86 | 90 | sealed | 18/26 | 358 -> 380 (x1.06) |
| AntiMatter MK4 Sniper Rifle | 172 -> 154 | 100 | sealed | 26/35 | 224 -> 200 (x0.90) |
| AntiMatter MK4 Machinegun | 104 -> 169 | 90 | sealed | 28/41 -> 34/51 | 457 -> 575 (x1.26) |
| AntiMatter MK4 Minigun | 90 -> 75 | 90 | sealed | 32/46 | 359 -> 299 (x0.83) |
| AntiMatter MK4 Cannon | 221 -> 232 | 100 | sealed | 22/31 | 327 -> 344 (x1.05) |

**Vehicles:** Rail Cannon 150 damage / 48 penetration -> 146 / 42, because it passed 1.5 x the new Rail Machinegun MK1 at 40 armour. On a MARS at 0 / 20 / 40 / 60: 277 / 277 / 277 / 252. The other vehicle guns and all droid guns keep their numbers.
**AntiMatter MK4:** the core weighs 0 and the gun carries its weight, so the total stays the same.

**Suppression** is now worked out for a soldier with 60 TU (before: 52), and no MK pins less than the one before it. Damage, bursts and prices did not change.
- Per bullet, before -> now: AntiMatter Machinegun MK1 and MK2 48 -> 16 (MK3 and MK4 stay 16); Sonic Machinegun MK1 25 -> 16, Cannon MK1 83 -> 71, Shotgun MK1 13 -> 9; Rail Machinegun 25 -> 24, Rail Rifle 13 -> 11; MAG Rifle 11 -> 9; Pulse Machinegun 20 -> 15, Pulse Shotgun 6 -> 4; Division Rifle 9 -> 8, Division SMG 5 -> 4; ballistic, laser, gauss and plasma rifles 8 / 19 / 16 / 21 -> 7 / 14 / 14 / 18.
- Up: Sonic Pistol 17 / 15 / 15 -> 18, Gauss MK3 Pistol 19 -> 24, Machinegun 26 -> 27, Plasma MK3 Pistol 24 -> 30, Pulse Pistol MK3 10 -> 11. Without that these MKs would pin less than the MK before.
