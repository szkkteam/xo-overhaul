# X-Division 0.99 beta -> Xenonauts 2 planning summary

> Written once from the 0.99 beta; the scripts that made it are in git history (`a51a79f`: `tools/xdiv_extract.py`, `tools/xdiv_summary.py`).

Generated from `docs/xdivision/csv/` (0.99 beta + Charon patch folder). Source is X1 (AP-based, 4 resistances K/E/C/I); **X2 uses different stat scales, so treat damage/accuracy as relative ratios, not values to copy**.

**Scale of the mod:** 396 weapon rows (264 human-usable + 132 alien), 151 ammo/clip items, 13 armour sets, 15 vehicles/mechs, 26 human aircraft + 50 alien craft, 38 vehicle weapons, 164 aircraft weapons, 1000 research projects (~33k project-days), 3153 manufacture entries (incl. dummies), 1079 xenopedia pages, 1285 item rows, 108 UFO crew files.

## 1. Human weapons by tech line

Cell format `damage/accuracy%/AP[,burst bAPxShots] c<clip> r<range>`; accuracy and AP are the aimed single shot (AP = X1 time units, 100 = full turn ~). Class: smg/carbine/rifle/sniper/shotgun/heavy(LMG)/minigun/cannon. Every branch has MK1-MK3 (AntiMatter MK1-4). MK2/MK3 weapons need the MK-upgrade research and manufacture cost doubles/triples.

| Tech line | Unlocked by (X1 research chain) | Ammo / dmg type | Mfg MK1 -> MK3 | Already in X2 vanilla / the mod Weapons, Aliens & Tech Expansion |
|---|---|---|---|---|
| Ballistic | start kit (XCE base) - pistol, shotgun, rifle, sniper, MG | 9mm-style clips, kinetic | n/a (starting) | YES - ballistic_* (v1/v2); no overlap |
| Division | AlienBallisticTechnology -> DivisionTechnology -> AdvDivisionTechnology; MK3 needs SebillianDataHack1/3 (+chance) | Division clips MK1-3, kinetic | 5d $5k 1 alloy -> 15d $15k +2 ballistic core, 4 alloy, 1 alenium | NO analogue (X-Div original "ballistic upgrade" line). Candidate to fold into vanilla ballistic_v2 |
| Laser | AlienPhaserTechnology -> LaserWeaponry -> AdvancedLasers; MK3 via CaesanDataHack1/3 | Laser cell/battery, energy | 5d $5k 2 alloy -> 15d $15k +2 energy core | YES laser_* (pistol/rifle/sniper/shotgun/lmg) |
| MAG | AlienMatergyTechnology -> MAGTechnology -> AdvMAGTechnology; MK3 SebillianDataHack4/6 | MAG clip, kinetic | 10d $10k 2 alloy -> 30d $30k +4 ballistic core, 6 alloy, 1 alenium | Workshop: MAG family (rifle/sniper/shotgun/pistol/lmg/smg x3, parent gauss). Not vanilla |
| Plasma | AlienPlasmaTechnology -> PlasmaTechnology -> AdvPlasmaTechnology; MK3 CaesanDataHack4/6 | Plasma cell, energy | 10d $10k 2 alloy -> 30d $30k +4 energy core, 6 alloy, 1 alenium | YES plasma_* (v1/v2). Workshop adds plasma MK1-3 on laser parent (overlap) |
| Pulse | AlienWaveTechnology -> PulseTechnology -> AdvPulseTechnology; MK3 CaesanDataHack7/9 | Pulse cell/battery, energy | 20d $20k 4 alloy -> 60d $60k +6 energy core, 8 alloy, 2 alenium | NO analogue; fast-firing laser successor |
| Rail | AlienMassTechnology -> RailTechnology -> AdvRailTechnology; MK3 SebillianDataHack10/12 | Rail clip, kinetic | 40d $40k 8 alloy -> 120d (mfg price typo $8000/$12000 on MK2/3) +12 ballistic core | NO analogue (vanilla stops at gauss); top ballistic tier |
| Sonic | AlienIonTechnology -> SonicTechnology -> AdvSonicTechnology; MK3 CaesanDataHack10/12 | Sonic battery, energy | 40d $40k 12 alloy -> 120d +12 energy core | Workshop: Sonic family (6 classes x3, parent laser). Not vanilla |
| AntiMatter | AlienRebel + Terror interrogation -> AntiMatterTechnology -> Basic -> Adv -> AncientAntiMatterTechnology (MK1-4) | AM cell/battery, energy; ~100% accuracy | 20d $20k -> 160d $160k, "anti core" x4-12 | Workshop: Antimatter family (6 classes x3, ArmourPen 90). Not vanilla |
| Gauss | AlienVindicatorTechnology -> GAUSSTechnology -> AdvGAUSSTechnology; MK3 SebillianDataHack7/9 | Gauss clip, kinetic | 20d $20k 4 alloy -> 60d $60k +9 ballistic core | YES gauss_* (+v2). Workshop gauss MK3 (6) overlaps MK3 here |
| Shock/Electron | AlienLightningTechnology / AlienElectronics -> ShockTechnology (+Adv) -> ElectronTechnology (+Adv) | Shock cell/Electron battery; 5 dmg = stun/EMP focus | 15d $15k / 5d $500 (typo?), cores | YES electroshock_pistol/rifle, stun_gun |
| Flamers/Cutter | FlamethrowerTechnology via AlienFlamer/Scorcher; Cutter MK1-4 melee | tube ammo, incendiary | n/a | X2 has no flamer in vanilla list; knife_energy is closest to Cutter |

| Line | Weapon | Class | MK1 | MK2 | MK3 / MK4 |
|---|---|---|---|---|---|
| Ballistic | pistol | pistol | 25/30%/17 c10 r8 | - | - |
| Ballistic | shotgun | shotgun | 8/25%/18 c8 r3 | - | - |
| Ballistic | rifle | rifle | 25/35%/22/b45x3 c18 r11 | - | - |
| Ballistic | sniper | sniper | 60/30%/45 c6 r20 | - | - |
| Ballistic | machinegun | mg | 23/20%/b45x6 c48 r12 | - | - |
| Division | division.pistol | pistol | 35/30%/17 c12 r6 | 35/30%/17 c12 r8 | 40/30%/13 c12 r8 |
| Division | division.smg | smg | 20/20%/b40x6 c30 r6 | 20/20%/b40x6 c30 r6 | 22/20%/b40x6 c30 r8 |
| Division | division.rifle | rifle | 40/35%/22/b45x3 c24 r16 | 40/35%/22/b45x3 c24 r18 | 45/35%/22/b45x4 c24 r16 |
| Division | division.shotgun | shotgun | 11/25%/18 c10 r3 | 11/25%/18 c12 r3 | 11/25%/18 c14 r4 |
| Division | division.sniper | sniper | 80/30%/45 c8 r24 | 80/30%/45 c8 r24 | 90/30%/45 c8 r26 |
| Division | division.heavy | heavy | 35/20%/b45x6 c48 r14 | 35/20%/b45x6 c48 r14 | 40/30%/b45x6 c48 r14 |
| Division | division.minigun | minigun | 20/8%/b65x32 c200 r16 | 20/8%/b65x40 c200 r16 | 22/12%/b65x80 c200 r16 |
| Division | division.cannon | cannon | 60/40%/30 c10 r16 | 60/40%/30/b80x5 c10 r16 | 65/40%/30/b80x5 c10 r16 |
| Laser | laserpistol | pistol | 30/30%/17 c15 r10 | 30/35%/17 c30 r11 | 33/40%/17 c30 r12 |
| Laser | lasercarbine | carbine | 11/30%/b18x3 c6 r3 | 11/30%/b18x4 c8 r3 | 11/30%/b18x5 c10 r4 |
| Laser | laserrifle | rifle | 35/35%/22/b45x3 c15 r16 | 35/40%/22/b45x3 c30 r18 | 42/50%/22/b45x3 c30 r20 |
| Laser | laserprecision | sniper | 70/40%/45 c6 r24 | 75/50%/45 c12 r28 | 85/60%/45 c16 r32 |
| Laser | scatterlaser | shotgun | 105/30%/45 c3 r14 | 125/35%/45 c6 r14 | 80/45%/45/b45x3 c6 r14 |
| Laser | laserminigun | minigun | 15/10%/b65x40 c200 r16 | 15/10%/b65x60 c600 r16 | 15/12%/b65x80 c800 r18 |
| MAG | MAGpistol | pistol | 45/25%/17/b45x3 c12 r8 | 55/35%/17/b45x3 c12 r8 | 60/35%/17/b45x4 c12 r10 |
| MAG | MAGcarbine | carbine | 15/25%/18/b45x3 c9 r3 | 15/35%/18/b45x3 c9 r3 | 15/35%/18/b45x3 c9 r4 |
| MAG | MAGrifle | rifle | 50/35%/22/b45x3 c30 r16 | 60/45%/22/b45x3 c30 r16 | 65/45%/22/b45x4 c30 r18 |
| MAG | MAGprecision | sniper | 75/40%/45/b80x3 c18 r20 | 90/50%/45/b80x3 c18 r20 | 100/50%/45/b80x3 c18 r22 |
| MAG | MAGSTORM | minigun | 40/15%/b45x8 c40 r14 | 50/20%/b45x8 c40 r14 | 55/20%/b45x10 c50 r16 |
| MAG | MAGminigun | minigun | 15/6%/b65x60 c240 r16 | 20/8%/b65x60 c240 r16 | 21/8%/b65x80 c320 r18 |
| Plasma | plasmapistol | pistol | 65/20%/20 c8 r6 | 75/24%/17 c8 r6 | 95/24%/17 c12 r8 |
| Plasma | plasmarifle | rifle | 75/25%/26/b55x3 c12 r14 | 90/30%/22/b45x3 c12 r14 | 110/30%/22/b45x3 c18 r17 |
| Plasma | plasmaprecision | sniper | 150/30%/55 c4 r18 | 180/40%/45 c4 r18 | 220/40%/45 c6 r23 |
| Plasma | plasmacaster | cannon | 65/15%/b70x6 c24 r12 | 75/20%/b45x6 c24 r12 | 95/20%/b45x6 c30 r14 |
| Plasma | plasmacannon | cannon | 100/35%/55 c4 r14 | 120/45%/45 c4 r14 | 140/45%/45 c6 r17 |
| Pulse | pulsepistol | pistol | 40/35%/17 c20 r10 | 45/60%/13 c40 r12 | 52/60%/13 c60 r14 |
| Pulse | pulserifle | rifle | 45/40%/22/b45x3 c30 r16 | 50/50%/17/b35x4 c60 r18 | 60/60%/17/b30x4 c90 r20 |
| Pulse | pulsecarbine | carbine | 19/50%/b18x3 c6 r3 | 19/55%/b18x4 c8 r3 | 19/60%/b18x5 c10 r4 |
| Pulse | pulseprecision | sniper | 90/50%/45 c10 r24 | 100/60%/30 c20 r28 | 120/70%/28 c30 r32 |
| Pulse | pulseheavy | heavy | 60/35%/45 c3 r14 | 70/40%/35 c6 r16 | 80/45%/35 c10 r18 |
| Pulse | pulseminigun | minigun | 15/15%/b65x30 c240 r16 | 17/15%/b65x40 c400 r18 | 20/20%/b65x50 c600 r20 |
| Rail | railpistol | pistol | 90/35%/17 c6 r12 | 105/50%/17 c8 r14 | 120/60%/17 c10 r16 |
| Rail | railsmg | smg | 70/20%/b40x3 c12 r10 | 60/30%/b40x5 c20 r11 | 65/35%/b40x6 c30 r13 |
| Rail | railrifle | rifle | 100/40%/22/b45x3 c15 r20 | 120/60%/22/b45x3 c21 r24 | 130/70%/22/b45x3 c24 r28 |
| Rail | railcarbine | carbine | 26/25%/16 c6 r3 | 26/35%/16 c8 r3 | 26/35%/16 c10 r4 |
| Rail | railsniper | sniper | 200/55%/45 c4 r28 | 240/75%/45 c4 r36 | 260/100%/45 c4 r40 |
| Rail | railheavy | heavy | 90/20%/b45x5 c20 r16 | 110/25%/b45x6 c24 r20 | 120/35%/b45x6 c30 r24 |
| Rail | railminigun | minigun | 50/10%/b65x24 c120 r18 | 60/10%/b65x36 c240 r22 | 65/15%/b65x48 c360 r26 |
| Sonic | sonicpistol | pistol | 120/30%/33 c6 r6 | 150/30%/27 c6 r6 | 180/30%/27 c6 r10 |
| Sonic | sonicrifle | rifle | 140/35%/45/b65x3 c9 r12 | 170/35%/40/b55x3 c9 r12 | 200/35%/40/b55x3 c9 r16 |
| Sonic | sonicprecision | sniper | 280/35%/65 c2 r18 | 340/55%/55 c2 r18 | 400/55%/55 c2 r26 |
| Sonic | soniccannon | cannon | 200/35%/65 c1 r12 | 300/45%/55 c1 r14 | 360/45%/55 c1 r20 |
| Sonic | sonicheavy | heavy | 120/20%/b80x6 c12 r10 | 150/25%/b70x6 c12 r10 | 180/25%/b70x6 c12 r16 |
| AntiMatter | AntiMatterPistol | pistol | 28/60%/17 c6 r12 | 52/60%/17 c6 r14 | 70/60%/17 c6 r18 ; MK4 100/60%/17 c6 r20 |
| AntiMatter | AntiMatterRifle | rifle | 35/80%/22/b45x3 c12 r16 | 60/80%/22/b45x3 c12 r18 | 80/80%/22/b45x3 c12 r20 ; MK4 120/80%/22/b45x3 c12 r24 |
| AntiMatter | AntiMatterSniper | sniper | 80/100%/45 c2 r26 | 120/100%/45 c2 r30 | 160/100%/45 c2 r34 ; MK4 250/100%/45 c2 r40 |
| AntiMatter | AntiMatterMinigun | minigun | 25/25%/b60x10 c30 r14 | 40/25%/b60x10 c20 r16 | 60/25%/b60x10 c20 r18 ; MK4 80/25%/b60x10 c20 r20 |
| AntiMatter | AntiMatterCannon | cannon | 40/65%/30 c2 r20 | 70/65%/30 c2 r22 | 100/65%/30 c2 r24 ; MK4 150/65%/30 c2 r28 |
| Gauss | gauss.pistol | pistol | 65/30%/17 c10 r10 | 75/35%/17 c10 r12 | 80/40%/17 c10 r14 |
| Gauss | gauss.smg | smg | 35/10%/b40x6 c30 r8 | 43/12%/b40x6 c30 r10 | 45/12%/b40x6 c30 r12 |
| Gauss | gauss.rifle | rifle | 70/35%/22/b45x3 c24 r18 | 85/40%/22/b45x3 c24 r21 | 90/45%/22/b45x3 c24 r24 |
| Gauss | gauss.shotgun | shotgun | 19/25%/18 c10 r3 | 19/30%/18 c12 r3 | 19/40%/18 c14 r4 |
| Gauss | gauss.sniper | sniper | 150/40%/45 c6 r24 | 190/55%/45 c6 r28 | 180/65%/45 c8 r34 |
| Gauss | gauss.heavy | heavy | 60/10%/b45x6 c36 r16 | 75/12%/b45x6 c36 r18 | 80/22%/b45x6 c48 r20 |
| Gauss | gauss.minigun | minigun | 30/4%/b65x24 c120 r18 | 43/6%/b65x24 c120 r20 | 45/11%/b65x24 c240 r22 |
| Shock | shockpistol | pistol | 5/30%/17 c6 r8 | - | - |
| Shock | shockgun | shotgun | 5/100%/80 c2 r2 | - | - |
| Shock | shockrifle | rifle | 5/35%/22/b45x3 c18 r12 | - | - |
| Shock | shockcannon | cannon | 5/40%/45 c3 r10 | - | - |
| Electron | electronpistol | pistol | 5/30%/17 c4 r6 | - | - |
| Electron | electronsniper | sniper | 5/70%/65 c4 r18 | - | - |
| Electron | electronrifle | rifle | 5/35%/22/b45x3 c12 r12 | - | - |
| Electron | electroncannon | cannon | 5/40%/45 c2 r10 | - | - |
| Cutter | cutter | melee | 100/200%/90 c1 r1 | 250/200%/90 c1 r1 | 500/200%/90 c1 r1 ; MK4 900/200%/90 c1 r1 |
| Flamers | flamethrower | flamer | 20/50%/b45x10 c40 r4 | - | - |
| Flamers | aleniumthrower | flamer | 40/60%/b45x10 c40 r4 | - | - |
| Flamers | plasmathrower | flamer | 80/50%/b45x10 c40 r5 | - | - |

**Throwables/explosives/rockets/shields (no per-tier table):** grenade line frag/incendiary/alenium/plasma/fusion/singular (+`upg` stronger variants), C4 + explosive.* charges, shock/EMP grenades, rocket.* ammo for launcher (chemical gas x4 tiers, stun gas x3 tiers, shock/EMP, alenium/plasma/fusion/singular), medipack/firstaid x4 tiers, melee knife/katana/axe (grenade.* slot), shock/power baton, shields combat/assault/enchanted/titan/forcefield (frontal forcefield = top tier).
Workshop overlap: rocket launcher + stun grenade (grenade_stun_advanced) are covered by that mod; X-Div stun gas rocket/grenade ladder is a superset.

## 2. Armour (13 sets) - X1 resist K/E/C/I %, move, AP/STR/REF boost

| Id | Name | K/E/C/I | Mods | Research / days |
|---|---|---|---|---|
| basic | Basic | 10/0/0/0 | AP0 STR0 REF30 mv350 | start |
| jackal | Jackal | 30/20/5/5 | AP-5 STR0 REF15 mv350 | AlienAlloys 15d |
| impjackal | Fox | 20/12/30/40 | AP5 STR0 REF25 mv350 | Jackal & AlienGrenade 30d |
| wolf | Wolf | 60/50/15/15 | AP-10 STR0 REF0 mv350 | AlienAlloyFabrication & CaesanengineerInterrogation & S 45d |
| wolf_3 | Direwolf | 65/80/25/25 | AP-15 STR0 REF0 mv300 | AlienAlloyFabrication & AlienElectronics & Androncomput 60d |
| wolf_4 | Alphawolf | 75/95/45/45 | AP-20 STR0 REF0 mv300 | Direwolf & CaesanheadengineerInterrogation & Sebillianh 80d |
| buzzard | Buzzard | 55/45/15/5 | AP15 STR0 REF40 mv350 jump | Wolf & HarridanAutopsy or Wolf & LightDroneWreckage or Wo 45d |
| predator | Predator | 90/70/45/55 | AP0 STR100 REF-100 mv250 heavy | AlienAlloyFabrication & AlienReactor & AndronSoldierDis 60d |
| predator_2 | Ripper | 105/90/65/75 | AP0 STR150 REF-60 mv300 heavy | Predator & AndronterminalDisassembly & AndronWarriorDis 80d |
| predator_3 | Devastator | 155/125/105/105 | AP0 STR200 REF-80 mv300 heavy | AlienAlloyHardening & AndroncontrollerDisassembly & And 140d |
| sentinel | Sentinel | 70/70/50/50 | AP20 STR0 REF50 mv350 jump | AlienAlloyHardening & Predator & AlienAntigravityGenera 105d |
| sentinel_2 | Warder | 80/80/60/60 | AP20 STR0 REF60 mv300 jump | AlienAlloyHardening & AlienAntigravityGenerator & Direc 120d |
| sentinel_3 | Guardian | 80/80/80/80 | AP30 STR0 REF80 mv300 jump | Warder & AlienAlloyHardening & AndroncontrollerDisassem 140d |
Lines: Jackal/Fox (light, early), Wolf -> Direwolf -> Alphawolf (balanced, psi defence 150-250), Buzzard (jetpack scout), Predator -> Ripper -> Devastator (heavy, +100..200 STR, -REF), Sentinel -> Warder -> Guardian (flying/jump, high REF, 80 flat all-round). Each tier also needs alien corpse/wreck items (see `strings`/manufactures). X2 vanilla has 11 xenonaut suits (tactical/combat/guardian/colossus/exosuit/warden/hazard/stealth) + Ares/Mars mechs; X-Div Wolf~guardian, Predator~colossus overlap conceptually.

## 3. Vehicles (15 incl. 3 mech lines) and vehicle weapons (38)

| Vehicle | HP | Front armour | AP | Speed | Heavy | Weapons slot (primary choices) |
|---|---|---|---|---|---|---|
| Hunter | 160 | 40 | 80 | 58 | No | MACHINEGUN,DIVISIONGUN,ROCKET,ALENIUMROCKET,PLASMA |
| Seeker | 200 | 45 | 90 | 45 | No | ROCKET,ALENIUMROCKET,PLASMAROCKET,FUSIONROCKET,SIN |
| Defender | 275 | 50 | 60 | 58 | Yes | MACHINEGUN,KINETICCANNON,ALENIUMCANNON,DIVISIONGUN |
| Saviour | 560 | 55 | 70 | 45 | Yes | MACHINEGUN,KINETICCANNON,ALENIUMCANNON,DIVISIONGUN |
| Scimitar | 400 | 70 | 60 | 41 | Yes | KINETICCANNON,ALENIUMCANNON,PLASMACANNON,FUSIONCAN |
| Saber | 630 | 75 | 75 | 35 | Yes | KINETICCANNON,ALENIUMCANNON,PLASMACANNON,FUSIONCAN |
| Siege | 500 | 100 | 50 | 30 | Yes | KINETICCANNON,ALENIUMCANNON,PLASMACANNON,FUSIONCAN |
| Devastator | 1050 | 120 | 55 | 30 | Yes | KINETICCANNON,ALENIUMCANNON,PLASMACANNON,FUSIONCAN |
| HYPERION | 450 | 70 | 70 | 72 | No | MACHINEGUN,DIVISIONGUN,PULSELASER,PLASMABOLT,GAUSS |
| Hyperionadv | 600 | 80 | 75 | 80 | No | MACHINEGUN,DIVISIONGUN,PULSELASER,PLASMABOLT,GAUSS |
| Ulttank | 1200 | 150 | 60 | 40 | Yes | KINETICCANNON,ALENIUMCANNON,PLASMACANNON,FUSIONCAN |
| Ulthover | 850 | 130 | 80 | 75 | Yes | MACHINEGUN,DIVISIONGUN,PULSELASER,PLASMABOLT,GAUSS |
| Spiritwolf | 400 | 80 | 80 | 30 | Yes | MECHMAC,MECHGAUSS,MECHRAIL,ADVMECHPULSE,ADVMECHGAU |
| Timberwolf | 550 | 110 | 95 | 30 | Yes | MECHMAC,MECHGAUSS,MECHRAIL,ADVMECHPULSE,ADVMECHGAU |
| ENFORCER | 900 | 140 | 90 | 30 | Yes | MECHMAC,MECHGAUSS,MECHRAIL,ADVMECHPULSE,ADVMECHGAU |

Chassis groups: Hunter/Seeker (fast scout, rocket), Defender/Saviour (light tank), Scimitar/Saber (support tank), Siege/Devastator (heavy), Hyperion (hover), unlocked-later ULT tank/hover, Spiritwolf/Timberwolf/ENFORCER (walkers = "mechs"). All gated by AlienAlloy*/Electronics/FusionReactor research (45-150d chain). Vehicle weapons: 5-step rocket/cannon/AP-cannon/artillery ladders (HE -> Alenium -> Plasma -> Fusion -> Singularity: 80->300 dmg cannon, 150->550 rocket) + MG/Division/Pulse/MAG/Gauss/Rail/Sonic guns. X2 vanilla vehicle_{smg,lmg,cannon,rocket}_{ballistic,gauss,laser,plasma, alenium/fusion/standard} already mirrors the rocket/cannon tier ladder; port by mapping, not adding.

## 4. Aircraft (26 human, 50 alien) and aircraft weapons (~164)

Human fighters: F-17(200 hp,1800 spd,1/1/0/0), AWACS(400 hp,600 spd,2/0/0/0), Asierus(300 hp,2200 spd,2/0/0/0), Foxtrot(400 hp,2000 spd,0/0/1/0), Fighter(200 hp,2400 spd,1/1/0/0), Firebird(800 hp,3300 spd,1/2/0/0), Sonda(450 hp,2700 spd,0/2/0/0), Corsair(500 hp,2800 spd,2/0/0/0), LANCER(700 hp,2500 spd,0/0/1/0), Heavy Fighter(350 hp,3000 spd,1/1/0/0), Lotus(1100 hp,2800 spd,0/2/1/0), Marauder(750 hp,3200 spd,1/0/1/0), Drake(850 hp,3000 spd,0/1/1/0), Fury(950 hp,2800 spd,0/0/2/0), Hunter(500 hp,3500 spd,1/1/0/0), Cyclone(1200 hp,3800 spd,1/1/1/0), Contrail(1000 hp,3800 spd,2/0/0/0), Nightowl(1100 hp,3600 spd,0/1/1/0), Merlin(1200 hp,3200 spd,0/0/2/0), Interceptor(650 hp,4000 spd,1/1/0/0), Heavy Interceptor(800 hp,4500 spd,1/1/1/0), Archelon(1500 hp,3000 spd,0/1/2/0), Saracen(1 hp,2500 spd,2/0/0/0), fortress(650 hp,1500 spd,2/1/1/0). Slots = cannon/missile/heavy/superheavy.
Transports: Chinook 8 soldiers, Shrike 10, Valkyrie 12 (each 1 vehicle). Only F-17, AWACS, Chinook buyable at start; rest are research unlocks (AlienAlloys/Electronics/FusionReactor/SingularityCore gates).
Weapon families: cannons (Autocannon, Mauser, Spear/Plasma Blaster, MAG Storm, GAUSS, Pulse, RAIL, Particle), missiles (Sidewinder, Alenium, Plasma, Fusion, Singularity, Piranha, Hyper, Warp + anti-missile line + mines), torpedoes (Avalanche, Alenium, Plasma, Fusion, Singularity, Gravity, Neutrino, Particle). X2 vanilla aircraft: only 3 airframes (angel/gemini/phantom) with tiered cannon/armour/engine modules; the ~26-airframe roster is mostly cosmetic variety - port the weapon/module tiers, skip most airframes. The Workshop mod "Aircraft hardpoint" is the better base for slot logic.

## 5. Research graph and economy

Projects: Weaponary 367, ExtraterrestrialTech 341, Extraterrestrials 158, Vehicles 46, UFOs 46, Aircraft 26, Armour 12, BaseStructures 2, none 1, Equipment 1. Most common length 20d (220 projects, mostly interrogations). Longest: AlienSingularityCore 240d, FusionReactor 150d, AlloyHardening 120d, AlloyFabrication/Electronics 90d.

Main spine (indented = unlocks):
```
AlienInvasion(10d) -> HunterTank, LightTank
AlienInterrogation(20d; any captured Caesan/Sebillian rank) -> 22 role interrogations -> *DataHack / officer / leader / Praetor(120d)
Alienalloys item -> AlienAlloys(30d) -> Jackal armour, Fighter/Firebird/Mig31 airframes, first AV cannons
  -> AlienAlloyFabrication(90d, +Alenium 60d +technician interrogation)  [49 children]
       -> AlienAlloyHardening(120d) -> Sentinel/Warder/Guardian, Fusion missiles, heavy tanks/walkers
  -> AlienElectronics(90d) -> Direwolf, Predator, Walker line, ShockTechnology, Hunter/Interceptor jets
       -> AlienFusionReactor(150d) -> Hyperion, Valkyrie, Walkers, FusionExplosives
            -> AlienSingularityCore(240d) -> ULT mechs, singular missiles/torp, Archelon/Contrail
Captured alien weapon (e.g. AlienPhaserRifle, 391 roots are item/corpse-gated) -> X-Tech: AlienPhaser->LaserWeaponry,
  AlienBallistic->Division, AlienPlasma->Plasma, AlienMatergy->MAG, AlienVindicator->GAUSS, AlienWave->Pulse,
  AlienMass->Rail, AlienIon->Sonic, AlienDark->AntiMatter; each: tech(MK1) -> Adv tech(MK2) -> *DataHack/Ancient (MK3).
```
Mechanics to port: (a) weapon research is gated on **researching the alien equivalent**, (b) MK3 gate is probabilistic `Function.Chance(...)` on interrogation DataHack projects, (c) Dummy research "Researches.Dummy" (5d, requires dev item `Drages`) is used as a hidden prerequisite for 60 projects - X2 needs another trick, (d) manufacture categories encode phase: XPhase1..4 Ballistic/Energy, XAntimatter, AlienPhase1-4 (aliens use mirror categories for autopsy items).
Manufacture pattern: days = cost/1000, cost 5k MK1-laser/Division to 160k AM MK4; MK2 adds 2 cores + ~2x alloy, MK3 adds 1 alenium; cores: Ballistic Core (Division/MAG/Gauss/Rail), Energy Core (Laser/Plasma/Pulse/Sonic), Anti Core (AM), Chemical Core. 3153 manufacture rows, of which 2464 are `Dummy`/`Dummy2` shadow entries (unlock plumbing; 352 in category Developer9) - only ~690 are real craftable items.

## 6. Alien races and roster (names)

Races (aiprops): Caesan, Sebillian, Andron (+Andronx shielded "server/controller/terminal/hub" hierarchy), Harridan, Wraith, Praetor/praetorian, Reaper (+roboreaper/roborex/robodog robo-lines), Scuttler, Light/Medium/Heavy drones (Goliath variants), Xenomorph swarm (Facehugger, Drone, Warrior, Praetorian, Queen, Empress, Rogue, Stalker, Ravager, Acidling, Assassin; "X*" Marble/Red/Crimson recolours), Human/MindCtrled.
Caesan/Sebillian ranks (~100 role ids each): NonCombatant, Guard, Soldier(Assault/Support/Guardian), Warrior, Elite, Officer, Leader, Chieftain, Psion(Assault/Master/Psycho), Terror variants, UFO operators (LightScout..Dread, Bomber1-4, Assault1-4, Terror1-4, Carrier, Landing, bases), specialists (medic, engineer, headengineer, navigator, technician, weaponofficer/sergeant/commander, tacticalcommander, professor, doctor, pilot, cruisecommander, fleetcommander). ~150 `Alien*` weapons in ~25 families: Phaser, Lightning, Ballistic, Flamer, Plasma, Matergy, Neutron, Toxin, Wave, Vindicator, Scorcher, Blood, Photon, Ion, Mass, Incinerator, Hybrid, Thunder, Particle, Dark, Smart, Ancient + grenades/shields.
UFO classes (alien craft): lightscout, scout, armouredscout, mediumscout, heavyscout, corvette(+bomber/missile/torpedo/strike), fighter/heavyfighter/interceptor/heavyinterceptor/hunter, cruiser family, destroyer/escort, carrier(+bomber/battle), battleship/dreadnought, mothership, shuttles/landers, cargo/supply, terror carriers, infiltrator; each crewed per race (andron/caesan/sebillian) via `ufocontents/` tables (108 files). Mission types AM_*: AirSuperiority, BaseAttack, BombingRun, Construction, GroundAttack, Research, Scout, SupplyRun, Terror.

## 7. Port notes and gaps

- **Best fits for X2 (no vanilla analogue, self-contained):** Division, Pulse, Rail lines; Cutter/flamers; tiered stun-gas ladder; armour lines Wolf/Predator/Sentinel; vehicle weapon ladders.
- **Already covered by the mod Weapons, Aliens & Tech Expansion:** MAG, Sonic, Plasma MK, Antimatter, Gauss MK3, rocket launcher, stun grenade -> rebuild as one patch mod and reuse its template names instead of re-creating.
- **Skip / defer:** 26-airframe human roster, Andronx/Xenomorph/Robo alien races (need new actors+art), ~320 interrogation role projects (collapse to per-race), psionics (Charon folder: psionicpowers_gc, config), AI behaviour (aiprops 96 races).
- **Data oddities:** weapons.xml `type` has typos (`balistic`); 62 gauss rows tagged balistic; mfg cost typos on Rail/Sonic MK2/MK3 ($8000/$12000 vs expected $80000/$120000) and Electron $500; `Researches.Dummy`/`Dummy2` shadow rows; armours for X-Div reuse names from XCE (weapon.pistol etc. are `replace`/`update` merges, i.e. changed vanilla X1 stats); `AlienArmouredScoutDatacore` items double as research IDs; strings.xml has a stray `</Row>` (extractor repairs it).
- **Charon folder:** only aircraftweapons (164 rows), manufactures (50), buildings, config/gameconfig deltas - small balance patch, not new content.
