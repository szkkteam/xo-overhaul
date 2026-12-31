# .claude/

| Path | Contents |
|---|---|
| `agents/` | mods: `scout` (haiku, search/read/logs) · `mod-builder` (sonnet, build from spec) · `researcher` (sonnet, web + vanilla research) · `mod-engineer` (opus, hard/code mods) · `mod-reviewer` (opus, review) · `mod-director` (fable, plans big goals) |
| | art: `art-builder` (sonnet, icons/retextures/models/bundles from spec) · `art-engineer` (opus, first-of-a-kind & broken art tech) · `art-reviewer` (opus, visual + technical gate) · `art-director` (fable, tier per item, style, plan) |
| `skills/` | playbooks: `patch-template`, `add-content`, `debug-mod`, `game-test` (run the real game unattended with `tools/harness/run.py`), `learn` (self-improvement loop; also `/learn`) · art: `art-inspect`, `art-icon`, `art-retexture`, `art-model`, `art-creature` (creature look → animated preview, Harridan-proven), `art-bundle`, `codex-delegate`, `blender-game-model` (headless Blender modelling/cleanup/export), `unity-cli` (Unity 2022.3.62f2 batchmode) |
| (agents) | `runner` (haiku) — approved side-effecting tool runs (installs, clones, exports) |
| `commands/` | `/mod <idea>`, `/deploy [name]`, `/fix <name> <symptom>`, `/ideas [theme]` |
| `hooks/hooks.py` | quality gates — guard (no edits to the game install/vanilla), validate-on-edit, session status, failure → learn reminder, stop gate (no INVALID/STALE mods). Details: `docs/tools.md` |
| `settings.json` | hook wiring, permissions (x2.py allowed; game + profile dirs readable) |

New skill: `skills/<kebab-name>/SKILL.md` with `name` + a `description` that says *when* to use it; add it to this table and to CLAUDE.md's playbook list. Created by the `learn` skill when a job type recurs without a playbook.
