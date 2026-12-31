# Workflows

Claude picks the workflow from the request — the user never has to name one. Every workflow starts with a short plan (stated in chat, or `EnterPlanMode` for L-size work) before any file is written.

## Router

| Request looks like | Size | Workflow | Who does it |
|---|---|---|---|
| "How does X work / what are the stats of Y?" | — | **Ask** | 1–3 `scout` (haiku) in parallel → answer |
| "Make X cheaper / stronger / faster", numbers on existing things | S | **Tweak** | plan inline → `scout` finds targets → main or `mod-builder` writes `.patch` → deploy |
| New weapon/armour/item/research, new behaviour on existing content | M | **Content** | `scout`×N + `researcher` → plan (user OK) → `mod-builder` → `mod-reviewer` → deploy |
| Overhaul, mod pack, new faction, multi-system, code/Harmony | L | **Campaign** | `mod-director` (fable) plan → user OK → `mod-engineer` (opus) + `mod-builder`s in parallel per mod → `mod-reviewer` → deploy |
| "It doesn't work / crashes / no effect in game" | — | **Fix** | `debug-mod` skill → fix → deploy → `learn` skill |
| New look for an item/unit (icon, texture, model) | S–L | **Art** | `art-director` (fable) picks tier per item → `scout`s run `art-inspect` → `art-builder` (B/C/D) or `art-engineer` (first-of-a-kind) → `art-reviewer` → `art-bundle` + deploy |
| "Give me ideas" | — | **Ideas** | `researcher` + `scout` on vanilla → 5–8 pitched ideas with size tags → user picks |

When unsure between two sizes, take the larger one's planning step and the smaller one's build step.

## Pipeline steps (shared)

1. **Plan** — player-facing goal, mod name, technique, target files, size. Content/Campaign: show the plan and wait for the user's OK. Tweak: state it in one or two lines and go.
2. **Locate** — `scout` agents in parallel (one per question: ground-combat template, strategy template, research project, references). Only conclusions come back to the main context.
3. **Build** — inside `mods/<name>/` following the matching playbook skill (`patch-template`, `add-content`). The PostToolUse hook validates every edit.
4. **Review** — `mod-reviewer` for Content/Campaign, or when the change touches research, economy, or more than ~3 files.
5. **Ship** — `python tools/x2.py deploy <name>`; update `mods/<name>/README.md` and `docs/mod-catalog.md`. Tell the user: what changed in play, whether to enable it in Main Menu → Mods, and a 1–3 step in-game check.
6. **Learn** — on any failure or user correction: run the `learn` skill (the UserPromptSubmit hook reminds you).

## Model routing

| Model | Agent | Use for |
|---|---|---|
| haiku | `scout` | read-only: searching, reading, tracing references, asset index, logs — parallel swarms |
| haiku | `runner` | approved side-effecting mechanical jobs: installs, clones, extraction/export/build runs |
| sonnet | `mod-builder`, `art-builder`, `researcher` | bounded build/art tasks from a spec; research; checking |
| opus | `mod-engineer`, `art-engineer`, `mod-reviewer`, `art-reviewer` | hard multi-file/code/first-of-a-kind art work; reviews |
| fable | `mod-director`, `art-director` | planning big goals, coordinating multiple mods, choosing art tiers, design advice |

New content (Content/Campaign) gets art in the same pass: tier A (reuse vanilla prefab) + tier B (new icon) by default; C/D only when the art-director says it is worth it.

Main context hygiene: never paste vanilla files or log dumps into the main thread — send a scout and keep the conclusion.
