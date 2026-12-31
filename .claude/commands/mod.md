---
description: Turn a gameplay idea into an installed mod (plans, builds, reviews, deploys)
argument-hint: <what you want to change in the game>
---

The user wants this in their Xenonauts 2 game: $ARGUMENTS

1. Classify with the router in `docs/workflows.md` (Tweak / Content / Campaign) and say which in one line.
2. Plan: player-facing effect, mod name(s), technique, target files, size. Launch `scout` agents in parallel for every lookup the plan needs; keep only their conclusions. For Content/Campaign show the plan and wait for the user's OK; for a Tweak state it and continue. Campaign → get the plan from the `mod-director` agent first.
3. Build with the matching playbook skill (`patch-template` or `add-content`; work in `mods/_xo_next`) — delegate to `mod-builder` (sonnet) for bounded pieces, `mod-engineer` (opus) for hard ones.
4. Content/Campaign: run `mod-reviewer` and fix "fix first" findings.
5. `python tools/x2.py deploy <name>`; update the README and `docs/mod-catalog.md`.
6. Finish with: what changes in play, the enable step if needed, and 1–3 things to check in game.
