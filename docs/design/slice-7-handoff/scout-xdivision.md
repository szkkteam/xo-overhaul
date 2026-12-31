# X-Division's air war (scout, 2026-12-22)

Source: X-Division 0.99 beta only (`docs/xdivision/csv/`, `AM_*.xml` in `reference/xdivision/X-Division 0.99 Beta/`); release 1.00 not extracted. X1 numbers: use the ratios, not the values.

## 1. Human aircraft (HP / speed / slots; C cannon, N missile, H torpedo / build days / research days)
Armour is 0 for all; no fuel field ("Range" is nearest). Every one costs 25,000 to build plus alien materials.

| Line | Tier 1 | Tier 2 | Tier 3 | Near-duplicates left out |
|---|---|---|---|---|
| Dogfighter | F-17 Condor 200/1800/C1N1, from the start | Corsair 500/2800/C2, 15 d, 34 d | Contrail 1000/3800/C2, 25 d, 62 d | Asierus |
| Missile hunter | Foxtrot 400/2000/H1, 10 d, 20 d | Lancer 700/2500/H1, 15 d, 34 d | Merlin 1200/3200/H2, 25 d, 62 d | Fury |
| Multirole | Firebird 800/3300/C1N2, 10 d, 34 d | Marauder 750/3200/C1H1, 20 d, 48 d | Cyclone 1200/3800/C1N1H1, 20 d, 48 d | Drake, Nightowl |
| Alien-tech | Z-01 200/2400/C1N1, 10 d, 20 d | Z-03 Hunter 500/3500/C1N1, 20 d, 48 d | Z-05 800/4500/C1N1H1, 25 d, 62 d | Z-02, Z-04 |

## 2. Air weapons (damage / range / ammunition)
Autocannon 5/1000/100 · Sidewinder 90/2000/4, lock 2 · Avalanche torpedo 375/7000/4, slow · Alenium, Plasma, Fusion, Singularity missiles 135/210/375/525 · **Anti-missile** 7.5/2000/16, targets missiles; later 25 and 48 rounds · **Mini-mines** 135/11000/20 and stealth mines 180/11000/20, dropped, slow · **Piranha** 45/500/17, two targets per shot · **Focus** Lense, Blast, Short Circuit 350/500/650, range 300/300/200, 2 rounds. No afterburner or human shield found (three config files not opened). Alien counter weapons target missiles.

## 3. Enemy side
Fighters: Fighter, Heavy Fighter, Hunter, Interceptor, Heavy Interceptor, Heavy Hunter (beam plus counter weapon). `AM_AirSuperiority.xml`: fighter 0, heavy fighter 300, hunter 600, interceptor 900, heavy interceptor 1200, escort chance 80 %; escorts also in base attack and construction from 100 (**unit of these numbers unclear**: day or ticker). Bomber line (`AM_BombingRun`): corvette 150, cruiser 300, carrier 600, battleship 900, dreadnought 1150, mothership 1350. Special: carriers with mines and drones, Dreadnought 3000 damage, Infiltrator 480,000 HP. Not compared with the X2 UFO list.

## 4. AWACS
HP 400, speed 600, radar range 600 (fighters 100 to 350), radar chance 0.6, two autocannons, cannot evade, for sale from the start. No alien one.

## 5. Ideas that would feel new in X2
1. An anti-missile slot with limited rounds against incoming torpedoes. 2. A mine layer with 20 charges dropped on the route. 3. A two-target salvo against escorts. 4. A two-shot Focus burst, which could be the one strafing run over a ground mission. 5. An escort ladder per mission type that climbs with time.
