> **Taken out with code 1.22.0 (2026-12-29)** on the user's word ("overpowered"). Replaced by a choice of abilities on medals: `medals.md`.

# xo_skills — soldiers earn skills on promotion (design draft, 2026-12-21)

User ask: "soldiers shall obtain skills, when they are getting promoted different skills, use your imagination."
Pillars served: P4 firefights, P5 inventory, P3 bigger squads (roles matter when you field 16–24), P2 rebalance.
Technique: **code mod** (C# Harmony) + data for skill definitions, unless the promotion scout finds a data hook (status below). Skills must read in one line on the soldier screen.

## Shape
- **Specialisation at the first promotion** (Corporal): the player picks 1 of 6 tracks. Before that a soldier is a rookie with no skills.
- **Every later promotion:** pick **1 of 2** skills offered from the soldier's track (rank-gated tiers). From Lieutenant up, one of the two offers may be a **cross-training** skill from another track, so no two veterans end up identical.
- **Scars (optional, toggle):** a soldier who was critically wounded and survives gets a random quirk, either good or bad (e.g. *Shell-shocked* −10 bravery, *Grim* immune to panic from deaths). It adds stories without grinding.
- Skills are passive modifiers or once-per-mission actives. Nothing needs new animations.

## Tracks and skills (rank tier in brackets: C=Corporal, S=Sergeant, L=Lieutenant, Cp=Captain, M=Major/Colonel)

**1. Assault — close, fast, brutal**
- [C] *Breacher* — first move each turn costs 0 TU to open a door or vault a window.
- [S] *Run & Gun* — one snap shot after a full move at −25% TU (once per turn).
- [S] *Point Man* — +20% reaction fire chance within 6 tiles.
- [L] *Shotgun Hipfire* — shotguns and SMGs gain an extra burst mode.
- [Cp] *Close Quarters* — +15 accuracy at ≤5 tiles; aliens' reaction fire against them −25%.
- [M] *Shock Trooper* — killing an enemy refunds 20% TU.

**2. Gunner — the spray-and-pray backbone**
- [C] *Suppressive Fire* — +50% suppression dealt by bursts and full auto.
- [S] *Belt-Fed* — reloading an LMG costs half TU when the ammo sits on the chest rig or belt.
- [S] *Hunker* — kneeling gives +15 bravery against suppression.
- [L] *Walking Fire* — each extra bullet in a burst gets less spread instead of more (needs the firefight code).
- [Cp] *Beaten Zone* — suppression also hits a 1-tile radius around the target.
- [M] *Mad Minute* — once per mission, one turn of unlimited full auto (no extra TU per mode, ammo still consumed).

**3. Marksman — the long arm**
- [C] *Steady Aim* — aimed shots +10 accuracy if the soldier didn't move this turn.
- [S] *Spotter Link* — +10 accuracy against targets a squadmate has spotted this turn.
- [S] *Ghillie* — −2 tiles alien sight range on this soldier while prone or kneeling.
- [L] *Called Shot* — aimed shots ignore 25% of armour.
- [Cp] *Overwatch Discipline* — reaction shots use aimed-shot accuracy.
- [M] *One Shot* — once per mission, a guaranteed hit on a visible target.

**4. Grenadier / Demolitions — explosives and terrain**
- [C] *Long Arm* — +3 tiles throw range.
- [S] *Quick Pin* — grenades from a chest or belt pouch cost −20% TU to throw (30% until 2.0.0).
- [S] *Bandolier* — +2 grenade capacity in pouches (works with `xo_inventory`).
- [L] *Cook Off* — grenades explode on impact (no bounce).
- [Cp] *Demolitionist* — explosives deal +50% damage to terrain and cover.
- [M] *Danger Close* — friendly explosives don't damage or suppress this soldier's squad within 2 tiles.

**5. Medic — keeps the big squad alive**
- [C] *Field Dressing* — medkits heal +25%.
- [S] *Triage* — using a medkit on an adjacent soldier costs −40% TU.
- [S] *Calm Voice* — removes suppression from an adjacent ally (action, low TU).
- [L] *Combat Stims* — a healed soldier gains +15% TU next turn.
- [Cp] *Second Wind* — once per mission, revive a downed (bleeding-out) soldier at 30% HP.
- [M] *Angel* — squadmates within 4 tiles never panic.

**6. Recon — eyes and movement**
- [C] *Light Foot* — moving costs −10% TU.
- [S] *Keen Eyes* — +3 tiles sight range.
- [S] *Pathfinder* — first 4 tiles of movement each turn don't trigger reaction fire.
- [L] *Motion Tracker* — sees moving aliens within 8 tiles through walls (marker only).
- [Cp] *Tag* — mark an enemy: +10 accuracy for the whole squad against it this turn.
- [M] *Ghost* — invisible to aliens until it fires, the first turn of each mission.

**Cross-training (L+, any track)**
- *Quickdraw* — drawing a pistol or sidearm from the holster costs 0 TU.
- *Pack Mule* — backpack items cost −50% TU to retrieve (synergy with `xo_inventory`).
- *Iron Will* — +20 bravery.
- *Tough* — +10 HP.
- *Ammo Discipline* — +1 magazine found in a pouch after the first reload of each mission.

## Interplay with the other xo_ mods
- `xo_inventory` (position-based TU): *Belt-Fed*, *Quick Pin*, *Bandolier*, *Pack Mule* and *Quickdraw* make loadout choices personal.
- `xo_firefight`: *Suppressive Fire*, *Walking Fire*, *Beaten Zone* and *Mad Minute* are the spray-and-pray identity.
- Medals (`xo_medals`, Impactful Medals rebuilt) stay a separate reward layer: medals are for deeds, skills are for rank.
- Promotions: with 16–24 soldiers you get more promotions, so the skill power budget per rank stays modest. Most skills are 10–25% effects; the six **M** skills are the "wow" ones.

## Feasibility (scouted 2026-12-21; code hooks mapped in `docs/code-hooks.md` §3–4)
Data facts [V]: ranks enum `data/common/enums/ranks.json`; rank templates `template/strategy/actor/combatant/human/xenonauts/rank/{corporal…colonel}.json` with `Progress` (2000/3000/…: **starting progress points for recruits generated at that rank, not thresholds** [V code]; real promotion thresholds are code `XenonautsConstants.RATING_TO_RANK` in stat points gained: Cpl 6, Sgt 17, SgtMaj 32, Lt 50, Cpt 70, Maj 98, Col 128); corporal+ inherit `soldier_master_plus5stats.json` (+5 all stats) — the only rank bonus in data. Stat growth, XP gain, promotion trigger and medal bonuses are **code**. There is no trait/perk system. Vanilla **soldier roles** exist as loadout templates: `strategy/masters/actor/combatant/human/xenonauts/soldier_roles/soldier_{assault,heavy,infantry,rifleman,shield,sniper}.json`, so tracks can align with them (Assault↔assault, Gunner↔heavy, Marksman↔sniper, Grenadier↔infantry, Medic↔rifleman?, plus a shield role to consider). **Reusable effect = the `Modifiers` component** (Target/Type/DeltaValue/Precedence/UniqueKey; Additive, Replace, Multiplication; 58 item files, e.g. armour modules `module_accuracy_tier1.json` +4 Accuracy).

| Need | Data? | Code hook (to find in decompile) |
|---|---|---|
| detect promotion + store chosen skills | ? (scout) | rank-change method on soldier; save data |
| flat stat skills (HP, bravery, sight, accuracy) | maybe via modifier components (Impactful Medals used `get_Modifiers` postfix) | medal/modifier pipeline — reuse the same technique |
| TU discounts (move, throw, reload, medkit) | no | TU cost calculation per action |
| suppression / reaction / armour-ignore | partly (ability fields) | hit/suppression resolution (Ballistics Overhaul hooks `ProjectileConflict.ComputeChanceToHit`) |
| skill choice UI on promotion | no | promotion popup / soldier screen; fallback: auto-pick + show in tooltip |
| once-per-mission actives | maybe as `GCAbilityDefinitions` granted to the soldier | ability granting at mission start |

**MVP order:** (1) passive stat skills via the medal-modifier technique + an auto-assigned track by stats (no UI); (2) TU-discount skills, shared with `xo_inventory` hooks; (3) a choice UI; (4) actives.
