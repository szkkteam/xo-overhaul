# Mod catalog

Live sync state: `python tools/x2.py status`.

| Folder | What it is | Status |
|---|---|---|
| **`mods/_xo_next`** | **XO Overhaul, the working copy.** Every change goes here. What it does in play: `README.md` in the root (short, no spoilers) and its own `README.md` (full guide, spoilers); why it is built so: its `NOTES.md` | code 1.24.0: the same as the released 2.6.2 |
| **`mods/xo_overhaul`** | the released version, written only by `tools/xo_release.py` | **2.6.3**, installed 2027-01-01, enabled. Not in git: `tools/xo_release.py` makes it from `mods/_xo_next` |
| `mods/xo_devtools` | F10 developer console (geoscape and battle): cash, research, items, aircraft, recruits, soldier stats, day skip, missions; reveal, heal, spawn | in the game's Mods folder, not enabled |
| `mods/xo_autotest` | runs the scripts of `tools/harness/run.py`; does nothing without the environment variable `XO_AUTOTEST` | tests only, never installed |
| `mods/_xo_undo` | the release before (2.5.0), git-ignored, for `tools/xo_release.py --undo` | |

## Releases of XO Overhaul

| Version | Date | New |
|---|---|---|
| 2.6.3 | 2027-01-01 | eleven tags for the Workshop page; same play as 2.6.0 |
| 2.6.2 | 2027-01-01 | Workshop text without formatting marks; same play as 2.6.0 |
| 2.6.1 | 2027-01-01 | ready for the Steam Workshop: cover, page text, credits; same play as 2.6.0 |
| 2.6.0 | 2027-01-01 | settings menu: squad size, number of enemies, parts of the alien teamwork, quiet first round, mutations, medal abilities |
| 2.5.1 | 2026-12-31 | the tooltip of an earned medal shows the chosen ability |
| 2.5.0 | 2026-12-31 | second medal round: 7 new abilities for 7 weak ones, caps, Gallantry at a quarter, one free new choice; Steady Hands removes all recoil of a burst |
| 2.4.0 | 2026-12-30 | medal system instead of soldier tracks and skills: ten medals and awards, points and one ability to choose, 24 abilities |
| 2.3.0 | 2026-12-29 | enemies in view at the start, 0 to 40 % more enemies, enemy plans without the old limits, later crews with flash and smoke, crash after a loaded rescue mission repaired |
| 2.2.0 | 2026-12-28 | new starting places (one round to prepare), enemies notice men without cover, faster planning |
| 2.1.1 | 2026-12-25 | button to choose a skill on the portrait; research texts say what a project really gives |
| 2.1.0 | 2026-12-25 | squad move, combat log, mod options, Field Manual |
| 2.0.0 | 2026-12-24 | the whole overhaul: slices 1 to 10 (`docs/slice-plan.md`) |
