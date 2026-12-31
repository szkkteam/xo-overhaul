# docs/

| File | Read when |
|---|---|
| `../README.md` | the mod page for players, without spoilers; `../mods/_xo_next/README.md` is the full guide, `../mods/_xo_next/NOTES.md` says why it is built so |
| `modding-format.md` | before writing any mod file — manifest, templates, patches, research, localisation, logs (evidence-tagged) |
| `workflows.md` | choosing how to handle a request — router, pipeline steps, model routing |
| `tools.md` | x2.py commands, validator rules, hooks |
| `mod-catalog.md` | the mods in this repository and the releases of XO Overhaul — add a row per release |
| `lessons.md` | past failures and where the prevention now lives — `learn` skill appends |
| `art-pipeline.md` | any icon/texture/model/bundle work — facts, tiers A–E, layout, setup checklist |
| `art-research.md` | general modelling practice + style notes, each marked confirmed/contradicted against vanilla (numbers live in art-pipeline.md) |
| `codex.md` | delegating work to Codex CLI (`gpt-6.3-astra`): verified flags, templates, parallel runs |
| `vision.md` | the user's end goal (overhaul pillars) — every plan maps to it |
| `design/soldier-skills.md` | removed with 2.4.0 (medals took over), kept for the reasons: promotion skill tracks, feasibility table |
| `design/inventory.md`, `design/inventory-code.md` | one-screen vest/pouches/backpack: design, and why the code does what it does |
| `design/big-machines.md` | Mastiff and URSA on nine squares: why each part of `src/Machines` does what it does |
| `design/soldier-mutations.md` | alien gene therapy, body sites, drawbacks, feasibility |
| `design/tech-tree.md` | research tree design: X-Division's three-proof gates, trunks, projects per slice, CatchUp for old saves |
| `code-mods.md` | C# Harmony code mods: loading rules, entry interface, verified net48 build recipe, test loop |
| `code-hooks.md` | decompiled hook points (inventory, TU costs, rank/XP/medals, save data, abilities) |
| `backlog.md` | parked work and loose ends — check before planning the next step; add what the user parks |
| `slice-plan.md` | **the order of work**: one mod `xo_overhaul`, built in vertical slices 1–9, with status |
| `design/slice-1-spec.md` | reviewed build spec of slice 1: real mission order, crew rule, firefight owners, seats, quarters |
| `design/slice-2-spec.md` | build spec of slice 2 (Division MK2/3, cores, position TU, skill choice, Brute, Chieftain, swarm drone); amendments on top win |
| `design/chieftain-look.md` | Chieftain body: runtime IK repair of the vanilla red power-armour brute (fields, hook, proof) |
| `design/slice-3-spec.md` | build spec of slice 3 (MAG and Pulse, Stalker, Shield-bearer, Caller, Harridan route, tanks, mutations); amendments on top win |
| `design/slice-4-spec.md` | build spec of slice 4 (lab time rules, Rail and Sonic, droids, Praetor, Gundrone, hardpoints, medals); amendments on top win |
| `design/slice-5-spec.md` | build spec of slice 5 (AntiMatter, Dark guns, Psion Master, Andronx, Scuttlers, late armour, endgame crews); checked facts and hand-off in `design/slice-5-handoff/` |
| `design/slice-6-spec.md` | build spec of slice 6 (tanks, mechs, Lances, Goliath, Walker, `facing` damage) |
| `design/slice-7-spec.md` | build spec of slice 7 (Air War: three lines of fighters, AWACS, air weapons, escort ladder); facts in `design/slice-7-handoff/` |
| `design/slice-8-spec.md` | build spec of slice 8 (Hell Let Loose: strikes on both sides, clouds, local forces, rally); facts in `design/slice-8-handoff/` |
| `design/slice-9-spec.md` | build spec of slice 9 (the finish: wish check, Xenopedia, whole-campaign balance, release as the one mod `xo_overhaul`); facts in `design/slice-9-handoff/` |
| `design/slice-10-spec.md` | build spec of slice 10 (enemies that organise themselves in groups: AI only, no stats, nothing shown); facts in `design/slice-10-handoff/` |
| `design/slice-11-spec.md` | build spec of slice 11 (comfort: squad move, combat log, mod options in the game menu); facts in `design/slice-11-handoff/` |
| `live-tests.md` | batches we run in the game ourselves (rules, plan, results); how: skill `game-test` |
| `final-test-list.md` | one page for the user while he plays: only what a live test cannot judge, plus what is still open; short, plain words, no internal terms |
| `design/slice-4-handoff/` | ids and paths the slice 4 agents pass to each other, one file per owner |
| `design/medals.md`, `design/medals-2.md` | the medal system: stats and one ability to choose per medal; second round (2.5.0) |
| `master-plan.md` | the overhaul master plan: mod family, balance framework, phased roadmap |
| `overhaul-mechanics.md` | feasibility of squads/firefights/inventory/enemies: data vs code, tests |
| `xdivision/summary.md`, `xdivision/csv/` | X-Division data: design source. The CSVs are X-Division's own tables, so they are on this disk only, not in git (public repository); `xo_tree.py` works without them |
| `xdivision-port.md` | what we took from X-Division (Xenonauts 1 overhaul) and the carry-over rules |
| `sources.md` | official docs read / unread, and the authors we credit |

Design specs and hand-offs (`design/slice-*`) name things as they were then: the test mods `xo_bigtest`, `xo_airtest`, `xo_striketest` and `xo_inventory` now live in `mods/_xo_next/src`; `_xo_slice*` were test copies; review pictures (`renders/`, `xo_live/`) are only in git history (`a51a79f`).

Rule: docs describe things future sessions can't cheaply derive. Facts change → edit in place; don't append contradictions.
