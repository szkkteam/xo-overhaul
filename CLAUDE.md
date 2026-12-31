# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

> Mirrored as `AGENTS.md` for Codex (hard link, kept in sync by `tools/sync_agents.py`; every folder's CLAUDE.md has one). Same rules for every agent; Claude additionally has hooks that enforce them. Codex sees the same playbooks via `.codex/skills` / `.agents/skills` and agent briefs via `.codex/agents` (junctions to `.claude/`).

## What this is

The workspace of **XO Overhaul**, one big local mod for Xenonauts 2 (game 7.29, Steam, Windows). Roles: the user plays and picks ideas; Claude designs, builds and installs the mods. Work in `mods/_xo_next`; `mods/xo_overhaul` is the installed release and is written only by `tools/xo_release.py`, **on the user's word**. Optimise for playable versions shipped fast — not tooling for its own sake, and no extensive offline testing (the game is the test; static validation is the gate).

## Map

| Path | What | Nav |
|---|---|---|
| `README.md` | the mod page for players: short, with numbers, **no spoilers** (no names, abilities or dates of enemies, no late items). The full guide with everything is `mods/_xo_next/README.md` | — |
| `mods/<name>/` | our mods (source of truth), each with `manifest.json` + mirrored `template/…` + `README.md` | `mods/CLAUDE.md` |
| `reference/vanilla/` | extracted base-game data — read-only ground truth (git-ignored, regenerate with `x2.py vanilla --force`) | `reference/CLAUDE.md` |
| `tools/x2.py` | helper CLI: status, new, validate, deploy, find/show vanilla, asset index, logs | `tools/CLAUDE.md` |
| `tools/art/` | art scripts: icon.py (Pillow), unity_extract.py (UnityPy), blender/*.py (headless Blender) | `tools/CLAUDE.md` |
| `art/<mod>/` | art sources (specs, prompts, raw, renders) — shipped art goes into `mods/<mod>/` | `art/CLAUDE.md` |
| `unity/X2ModKit/` | Unity 2022.3.62f2 project that builds mod AssetBundles in batchmode | `unity/CLAUDE.md` |
| `docs/` | format cheat sheet, art pipeline, workflows, tools, design specs, lessons, catalog | `docs/CLAUDE.md` |
| `.claude/` | agents, playbook skills, slash commands, hooks | `.claude/README.md` |
| `AGENTS.md` (every folder) | hard link to the folder's CLAUDE.md for Codex; `.codex/skills`, `.agents/skills`, `.codex/agents` are junctions to `.claude/` — `python tools/sync_agents.py` | — |

External: game install `C:/Steam/steamapps/common/Xenonauts2` (never edit — hook-enforced); live profile `C:/Users/szkkt/Documents/My Games/Xenonauts 2` (`Mods/`, `Settings/contentpacks.json`, `Logs/`). `python tools/x2.py paths` prints everything resolved.

## Commands

```
python tools/x2.py status                      # every mod: valid? deployed in sync? enabled?
python tools/x2.py new <name> --title T --desc D
python tools/x2.py validate <name>             # the "test" — also runs automatically after every edit
python tools/x2.py deploy <name>|--all         # copy into the game's Mods folder
python tools/x2.py find <regex> [--in template/strategy] [--files]
python tools/x2.py show <relpath|name> --brief # readable view of a minified template
python tools/x2.py log                         # errors / [Mod] / [JsonPatch] from the last game session
```
Slash commands: `/mod <idea>`, `/deploy [name]`, `/fix <name> <symptom>`, `/ideas [theme]`, `/learn`.

## How a mod works (details: `docs/modding-format.md`)

- A mod is `<profile>/Mods/<name>/manifest.json` plus files at the **same relative paths** as the base pack (`template/groundcombat/item/weapon/ballistic_rifle.json`, …). Enabled in game via Main Menu → Mods → Apply Changes.
- Templates are JSON (`asset.Parent`, `asset.Name`, `asset._components[]` typed by `$t`; references use file paths, not Names). Children replace parent components of the same `$t`.
- Change existing content with **`.patch` files** (JSON Patch + `<Type>` selectors) or a same-path override whose Parent is `$next-:-<GC|ST>-::-<path>`. Never ship a plain whole-file copy of a vanilla template.
- Items are pairs: ground-combat template (stats) + strategy template (store/meta), linked by name. Research projects unlock items through `Prerequisites` (`AggregateItemsPq`, `Variant: Unlocks`).
- Display text: `LocalizableGUID` → `data/common/localization/locales/*.csv`; new content uses plain `Name`/`Description` instead.
- Art: template refs like `GC-::-ui/item/weapon/x.png` map to `texture/groundcombat/ui/item/weapon/x.png`. New icons ship as loose PNGs; new prefabs/models/materials need an AssetBundle built with Unity 2022.3.62f2 (`docs/art-pipeline.md`, tiers A–E — default to reusing a vanilla prefab + a new icon).
- The release build logs only errors; patch mistakes are silent unless the log level is raised (`x2.py logging warn`, user OK first).

## How to work here

- **Plan before acting; pick the workflow yourself** from the router in `docs/workflows.md` (Ask / Tweak / Content / Campaign / Fix / Ideas). Content and Campaign plans get the user's OK before building.
- **Model routing for subagents:** `scout` (haiku) for search/reading/logs/tool output, sent in parallel swarms · `mod-builder`, `art-builder`, `researcher` (sonnet) for bounded build, art and research tasks · `mod-engineer`, `art-engineer`, `mod-reviewer`, `art-reviewer` (opus) for hard work and review · `mod-director`, `art-director` (fable) to plan and coordinate big goals.
- **Keep the main context clean:** never read whole vanilla templates or logs in the main thread; delegate to a scout and keep the conclusion.
- **Playbooks** (`.claude/skills/`): `patch-template`, `add-content`, `debug-mod`, `learn`; art: `art-inspect`, `art-icon`, `art-retexture`, `art-model`, `art-creature` (new enemy body: references → Codex model → review → animated GIFs on a vanilla skeleton), `art-bundle`, `blender-game-model`, `unity-cli`; `codex-delegate` (offload art batches/image generation to Codex `gpt-6.3-astra` via `tools/art/codex_art.py`, see `docs/codex.md`). Follow the matching one; when it is wrong or missing a step, fix it.
- **Where things stand:** releases in `docs/mod-catalog.md`, parked work in `docs/backlog.md`, vision in `docs/vision.md`. Numbers come from `balance/*.csv` through the `tools/xo_*.py` generators; never edit generated files by hand.
- **Release path:** change `_xo_next` → build (`cd mods/_xo_next/src && dotnet build -c Release`) → offline checks (`tools/xo_freeze.py` runs all twelve on a frozen copy) → `tools/xo_release.py` with the user's OK (`docs/tools.md`).
- **Finishing a mod** = validated + deployed + README (guide, and the numbers in the root `README.md` if they changed) + `docs/mod-catalog.md` row + a 1–3 step in-game check for the user. The Stop hook refuses to end a turn with an INVALID or STALE mod.
- **Failures feed back:** after any failed attempt or user correction, run the `learn` skill — fix the validator, format doc or playbook that let it through, and log it in `docs/lessons.md`.
- Facts in `docs/modding-format.md` carry evidence tags ([V] vanilla, [D] docs, [G] confirmed in game, [?] hypothesis). Upgrade them as the user confirms things in game.
- After a game update (`status` shows a version mismatch): `python tools/x2.py vanilla --force`, then re-validate all mods — `test` ops in patches catch changed base values.

## What is in git

The mod (`mods/_xo_next`, with its DLL and bundles), our own sources (code, scripts, models, painted textures, `balance/`) and docs. **Not:** game data, builds, copies (`mods/xo_overhaul` is made by the release tool) and pictures a script draws again. A new art folder with finished pictures gets a line in `.gitignore`; never `git add -f`. The ignored files still lie on this disk, and the tools use them.

## Rules for every agent (Claude, Codex, subagents)

1. Never write to the game install or `reference/` — read-only ground truth (hook-enforced for Claude).
2. Work only in `mods/<mod>/`, `art/<mod>/`, `unity/X2ModKit/`, `tools/`, `docs/`, `.claude/`.
3. After editing a mod: `python tools/x2.py validate <mod>` — 0 errors, no unresolved asset refs — then `python tools/x2.py deploy <mod>`.
4. Bundles only with Unity **2022.3.62f2**.
5. Edit `CLAUDE.md`, never its `AGENTS.md` twin directly (they are one file; if a save breaks the link, `python tools/sync_agents.py` restores it, newer content wins).
6. Failure or new fact → update the playbook/doc that should have said it, and log it in `docs/lessons.md`.
