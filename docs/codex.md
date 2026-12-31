# Delegating art to Codex (`codex exec`)

Codex CLI 0.170.0 at `C:/Users/szkkt/AppData/Local/Programs/OpenAI/Codex/bin/codex.exe`; logged in via ChatGPT (`codex login status`).
`~/.codex/config.toml` already defaults to `model = "gpt-6.3-astra"` (effort high). **Verified**: `codex exec -m gpt-6.3-astra --sandbox read-only "reply with OK"` -> `OK` (~30 s, ~8.7k tokens).

## Verified flags (`codex exec`)
`-m MODEL`, `-C DIR` (working root), `-s read-only|workspace-write|danger-full-access`, `-i FILE...` (images in),
`-o FILE` (last message), `--json` (JSONL events), `--output-schema FILE`, `--skip-git-repo-check`, `--ephemeral`,
`-c key=value` (config override), `-p PROFILE`, `--add-dir DIR` (extra writable dir), `--color never`,
prompt from arg, or stdin when `-`/omitted. Resume: `codex exec resume --last` / `<id>`. `exec` runs approval=never (no prompts).
No `--timeout` flag: use shell `timeout` / the Bash tool timeout. Never use `--dangerously-bypass-approvals-and-sandbox`.

## Image generation
`codex features list` shows `image_generation` = stable, enabled; `view_image` = stable, enabled. So Codex can generate images itself and view images it made.
*Unverified*: where it saves them and the exact prompt wording - tell it explicitly "generate the image and save the PNG to art/<mod>/..."; check the file exists afterwards. Fallback: `python tools/art/icon.py gen` (needs OPENAI_API_KEY).

## Command templates
Git Bash:
```
python tools/art/codex_art.py art/<mod>/briefs/icons.md -i art/STYLE-ref.png --out art/<mod>/briefs/icons.result.md
# raw:
codex exec -m gpt-6.3-astra -C . --sandbox workspace-write --skip-git-repo-check --color never -o out.md - < brief.md
```
PowerShell: `Get-Content brief.md -Raw | codex exec -m gpt-6.3-astra -C . --sandbox workspace-write --skip-git-repo-check -o out.md -`

Parallel: run several wrappers as background jobs (Claude Code Bash `run_in_background`), each with its own brief and its own output folder (avoid two jobs writing the same file). Expect 30 s to many minutes per job; set Bash timeout up to 600000 ms or background it.

## Rules
- Codex reads `AGENTS.md` in the repo root automatically; briefs need only task specifics (mod, item list, sizes, paths, acceptance).
- workspace-write confines writes to the repo. Briefs must say: write only under `art/<mod>/` and `mods/<mod>/`; never touch the game install or `reference/`.
- Capture: `-o` last message file, plus review the produced images (`art/<mod>/renders/`) yourself or with art-reviewer; run `python tools/x2.py validate <mod>`.

## Brief templates
**(a) Icons**: "Mod <mod>. Generate N icons in the house style (art/STYLE.txt, see attached reference). Items: <list with ids>. Output PNGs to art/<mod>/icons/<id>.png at <WxH>, transparent background, then fit with `python tools/art/icon.py fit`. Finish with a contact sheet art/<mod>/renders/icons_sheet.png. Reply with a file list."

**(b) Parametric Blender weapon**: "Mod <mod>. Write a parametric Blender script art/<mod>/blender/<name>.py (params: length, barrel, stock, ... as a dict at top) per tools/art/blender conventions; spec: <dimensions, silhouette, refs>. Render 3 views to art/<mod>/renders/<name>_{front,side,iso}.png. Report tri count and any assumptions."

**(c) Critique**: "Review the images in art/<mod>/renders/ (attached) against art/STYLE.txt and the vanilla refs. Read-only: do not edit files. List per image: pass/fail, concrete fixes ranked by impact."  (run with `--sandbox read-only`)

## Shared instructions (verified 2026-12-21)
Codex reads the same instructions as Claude: every `CLAUDE.md` has an `AGENTS.md` hard link (Windows here has no symlink privilege), and `.codex/skills`, `.agents/skills` → `.claude/skills`, `.codex/agents` → `.claude/agents` are directory junctions. `python tools/sync_agents.py` (re)creates them — run automatically by the SessionStart hook and after any CLAUDE.md/AGENTS.md edit. Verified with `codex exec`: it saw AGENTS.md, all 12 repo skills and 11 agent briefs. A fresh clone needs one `python tools/sync_agents.py` (junctions are git-ignored).

## Run notes (verified 2026-12-21, Harridan creature model)
- `codex exec -o FILE` creates FILE **empty at start**. To wait for it, test for a non-empty file (`[ -s FILE ]`), not for its existence. Better: run `codex_art.py` with `run_in_background` and wait for the completion notification.
- Durations: a 6-module 17k-tri character (model + 2048² bake + 12 renders + turntable) took about 14 min; its review pass took about 9 min. Codex ran Blender 5.3 headless inside the workspace-write sandbox without help, and wrote scratch into the brief's `tmp/` (it cannot delete it afterwards).
- Fixed cameras: give Codex a render helper it must not edit (`art/xo_enemies/harridan/src/_char_render.py`). That is what makes the before/after sheets line up.
- **Weapon images can be refused** (`moderation_blocked`, 4 of 7 on 2026-12-21: pistol, shotgun, sniper, cannon). Do not reword and retry to get round it. Fall back to kitbashing the vanilla peer icon (`art/xo_weapons_division/src/kitbash_icons.py`) or render our own 3D model.
