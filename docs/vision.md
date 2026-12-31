# End goal: a full overhaul (user vision, 2026-12-21)

Everything we build adds up to **one integrated X-Division-scale overhaul for Xenonauts 2: our mod**.

**Integration decision (user, 2026-12-21):** our mod *includes everything*. X-Division content and all of the user's chosen Workshop mods are absorbed into it and rebuilt to be mutually compatible:
- Weapons, Aliens & Tech Expansion
- Stronger Soldier
- Absolute Shots
- Impactful Medals (with the user's extension)
- ~~Better Loot~~ (dropped by the user)
- Combat Droids
- Aircraft Hardpoint
- Ballistics Overhaul

None of them runs alongside ours; their *ideas and content* are re-implemented inside it. The code-mod ideas (Impactful Medals, Ballistics Overhaul's ballistics) are re-implemented in our own DLL. The player gets one mod, `xo_overhaul`, that contains it all.

The game the user wants: **a really good game** with
- bigger squads;
- pin-down firefights and bullet swarms;
- deep tactical play;
- lots of customisation before a mission;
- varied enemies;
- lots of items.

Pillars (user's words → design intent):
1. **Lots of content** — X-Division-level numbers of weapons, enemies, items, vehicles (design source: `docs/xdivision-port.md`).
2. **Full rebalance** — one coherent balance pass across vanilla + all added content (no stacked half-balances from separate mods).
3. **Bigger squads, ≥ 2×** — more soldiers per mission (dropship capacity, deployment slots), with enemy counts scaled to match.
4. **Frightening, realistic gunfights** — "spray and pray": more bullets in the air, bursts/full-auto, suppression that matters, lethal and chaotic firefights (works with the Ballistics Overhaul code mod's OpenXcom-style ballistics if it runs on 7.29).
5. **Deeper inventory management at launch** — fully customisable load-bearing gear (pouches, chest rig, belt, backpack) where the player decides what goes where; **TU cost depends on item position** (chest/belt/pouches quick, backpack slow). Decision 2026-12-21: build it as a **code mod**.
6. **More armour** — more armour sets and tiers.
7. **More enemy types with unique mechanics** — not reskins: each new enemy brings a behaviour or ability the player must answer.
8. *(Replaced by the medal system in 2.4.0, 2026-12-30: ten medals, one ability to choose for each; `docs/design/medals.md`.)* **Soldiers earn skills on promotion** (added 2026-12-21) — a specialisation track picked at the first promotion, then a choice of skills at each rank; design in `docs/design/soldier-skills.md` (`xo_skills`, code mod).
9. **Alien mutations** (added 2026-12-21) — XCOM-style gene therapy: autopsies unlock genome lines, and surgery gives soldiers alien traits with drawbacks; design in `docs/design/soldier-mutations.md` (built, `src/Mutations`).
10. **All-out war, both ways** (added 2026-12-21; user: "make it feel like a tactical game, where hell could be let loose and we can bring firepower but they can also bring it") — X-Division's mechs, fighters and heavier battlefield mechanics come after slice 5: artillery, airstrikes, clouds, allied troops, alien bombardment. Every kind of firepower exists on both sides, and heavy fire is announced a turn ahead so it stays tactical. Slices 6–9 in `docs/slice-plan.md`.

How to use this file: every plan (`mod-director`, `art-director`) must say which pillars it serves; reject work that serves none. The order of work is in `docs/slice-plan.md`; size and technique per pillar in `docs/master-plan.md`.
