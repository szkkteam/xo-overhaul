# reference/

`vanilla/` — the base game's `moddable_content.zip` extracted (13.2k files), version in `vanilla/.version`. **Read-only** (hook-enforced): copy into `mods/<name>/` instead of editing. Regenerate after a game update: `python tools/x2.py vanilla --force`.

| Folder | Holds |
|---|---|
| `template/groundcombat/` | battle-side templates: `item/{weapon,ammo,armour,…}`, `actor/`, `masters/` (Parent bases), `blueprints/` (9k map pieces) |
| `template/strategy/` | geoscape side: `item/` (store/meta twins of GC items), `projects/{research,engineering}`, `actor/`, `xenopedia_entries/`, `construction/` |
| `data/common/` | enums, taxonomies, constants, prerequisites, `localization/locales/*.csv` |
| `data/strategy/` | soldier_info, nationality_profile, mission_definitions, spawn tables, effects |
| `parameters/` | scenario/balance parameter sets (minified, large) |
| `text/` | plain lists (names etc.) |

`assets/` — only the vanilla pictures and models our art scripts read (tidied 2026-12-31; anything else: `tools/art/unity_extract.py`, into `art/_reference/extracted/`) · `decompiled/` — the game code (`docs/code-mods.md` says how to renew it) · `asset-index.tsv` — names of all bundled assets. All git-ignored.

Files are minified one-line JSON with a BOM — use `python tools/x2.py show <path> --brief` (or a `scout` agent), not raw reads.
