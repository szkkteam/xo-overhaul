# tools/

`art/` — art scripts (icon.py, unity_extract.py, blender/*.py); table in `docs/tools.md`. Blender scripts run as `blender --background --factory-startup --python tools/art/blender/<x>.py -- <args>`.

`x2.py` — the core tool; stdlib Python, run from the repo root as `python tools/x2.py <cmd>`. Command reference and what the validator checks: `docs/tools.md`.

When a mistake could have been caught statically, add the check to `validate_mod()` here (the `learn` skill decides). Keep it stdlib-only and fast — it runs after every edit via the PostToolUse hook.
Path resolution: `game_dir()` (env `X2_GAME`), `profile_dir()` (env `X2_PROFILE`, else read from Player.log, else Documents).

`sync_agents.py` — keeps AGENTS.md (Codex) = CLAUDE.md and the .codex/.agents junctions; see `docs/tools.md`.
