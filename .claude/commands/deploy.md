---
description: Validate and install mods into the game's Mods folder, then show status
argument-hint: [mod name, or empty for all]
---

Mods requested: "$ARGUMENTS" (empty = all). Run `python tools/x2.py deploy <name>` for each named mod, or `python tools/x2.py deploy --all` if none were named; then `python tools/x2.py status`.
If a mod fails validation, fix it (see `docs/tools.md` for what each error means) and redeploy.
Report in ≤5 lines: what was deployed, anything not enabled in game (→ Main Menu → Mods → tick → Apply Changes, restart), anything still failing.
