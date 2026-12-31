# Slice 9: research and Xenopedia (owner: tree agent)

**Step 8 is applied (2026-12-22):** eight rows in the table, 129 research files and the eight pages of slice 8 in `_xo_next`. **Steps 9 and 9t are applied (2026-12-23):** 133 projects, 16 vanilla patches for the way to the headline techs, 133 Xenopedia pages with 96 pictures of our own in `_xo_next`. Calculated and checked as files, not seen in game.
All changes to the table stand in `tree_changes.csv` beside this file (step, row, column, new value, reason). Texts are not repeated here.

## Order of work after the freeze
| When | Command | Then |
|---|---|---|
| done | `python tools/xo_tree.py apply docs/design/slice-9-handoff/tree_changes.csv --step 8 --write` | in `xo_tree.py`: `BUILD_SLICE = 8`, `"_xo_slice7": {}` in `FROZEN`; `gen _xo_next --slice 8` |
| done | the same with `--step 9,9t` | `BUILD_SLICE = 9`, `"_xo_slice8": {}`; `gen _xo_next --slice 9 --pages` (all pages; `--pages N` writes only those of slice N) |
Without `--write` it only says what would change. `check --with <file>::8` tests the table as if the step were done.

## Slice 8: what changes (section G, amendments 2, 5, 8, 26, 30, 32, 33)
| Row | Lab | Gate | Reward |
|---|---|---|---|
| `xo_fs_artillery` | 6,000 -> 3,000 | `alien_beacon` for `xo_spotter_beacon` | marker |
| `xo_fs_heavy_battery` | 3,000 | the same | marker, vehicle mortar |
| `xo_fs_airstrike` | 3,000 | | `code:airsupport` |
| `xo_smoke_ladder` | 0 | | three smoke items |
| `xo_chem_gas`, now called "Chemical Weapons" | 0 | | grenade, rocket turret |
| `xo_emp_cloud` | 0 | | HEVY round, rocket turret |
| `xo_liaison` | 3,000 | | `code:locals`, funding |
| `xo_rally_doctrine` | 0 | | whistle, training |
- **The artillery asked for `xo_spotter_beacon` as well**, not only the heavy battery.
- `check` 0 errors, 0 warnings. Open projects, 400 runs [?]: day 230 12.2 / 21, day 250 12.9 / 22, day 270 11.0 / 18 (mean / worst).

## Slice 9: what changes
- As section C and G say. `xo_autopsy_swarm_queen` goes. **`xo_autopsy_harridan` goes too (decided)**: section A leaves the Harridan out, and its row holds the last `planned:` reward. The whole old row is kept in `tree_changes.csv`, column `value`, so that it can come back with her. Nothing asks for either.
- All rewards exist. The texts of `xo_singularity_weapons` and `xo_mech_ursa_full` were compared with the built items (`items.md`). `check` 0 errors, 0 warnings.

## Texts that read badly as a page
| Rows | Fault |
|---|---|
| the eight of slice 8 | written before the items; wrong delays, no numbers, smoke "hides from machines", acid that "eats plate" |
| the four of slice 9 | promise a tool, a commander and a gun that are not built like that |
| `xo_hardpoint_airframes` | says nothing about the two torpedoes of the Angel H4 |
| `xo_alloy_hardening` | "hardened alloys"; the item is called Reinforced Alloys |
| `xo_genome_sebillian`, `xo_genome_wraith` | same last sentence as the Secton Genome |
| `xo_genome_psyon`, `xo_genome_mantid`, `xo_autopsy_praetor` | keep quiet about the drawbacks of the serums |
- None has fewer than two sentences (`check` refuses that). No text claims repairs for the Mastiff any more.
- Changes to shipped rows go through the `later` column (`9: ...`), so the frozen slices stay identical.

## The way to the headline techs (amendment 10)
- From slice 9 on `gen` puts the projects that lead to one of the six headline techs at the top of the research list (`SortOrder` 5; vanilla uses 20 to 150, low is on top) and adds a line to them (`way_lines` in `xo_tree.py`, goal names in `WAY_GOALS`):
  - "Leads to: ..." = at most three goals that nobody gets without this project, the nearest first; of two equally near ones the goal with fewer needed steps.
  - "One of several ways to: ..." = the project can be replaced, e.g. by another species' interrogation.
  - "Needed for most later research" = at least two thirds of our projects need it (four projects).
  - `check` refuses a line on more than three projects (except the last one), more than 90 letters, and a goal name that differs from the engineering project.
  - `_xo_slice9` and `_xo_slice9b` still have the first form, all headline techs behind a project (`LONG_WAY`, so that `verify` stays honest).
- 16 of vanilla's projects lie on the way too. They get patches with the same line; that puts their description into English for players of other languages. `cleaner_2` gets only its place in the list.
- An old save keeps the old text and order of projects it already has (CatchUp only corrects their time).

## Xenopedia pages (`tools/xo_pages.py`)
- `gen --slice N --pages` writes them into a mod, `pages <folder> --slice N` into a scratch folder. Without `--pages` nothing changes: output of slices 1 to 8 compared before and after, identical.
- **Drafts are not stored, one command makes them (20 s):** `python tools/xo_tree.py pages <folder> --slice 7`. With the prepared texts: `--slice 9 --with docs/design/slice-9-handoff/tree_changes.csv::8,9,9t` (writes all pages, then reports the items that are still missing).
- 121 pages for slices 1 to 7 pass the gate: 83 pictures made from our icons (12.6 MB together), 38 pages with a picture that is already there (vanilla's, or ours for `xo_air_antimissile`).
- **Gate:** every project has a page and every page a project, a picture of the right shape, a category, two sentences and a reward. `pages --selftest`: 10 broken pages and one good one, all judged rightly, the project without a page among them.
- The eight pages of slice 8 pass too and are in `_xo_next`. All 133 pages of slices 1 to 9 pass.
- **For art:** the planes show their own picture now. After a new or changed icon run `gen _xo_next --slice 9 --pages` again: it makes the page pictures from the icons. A picture `ui/research/<project id>.png` (750x876 or 1500x1750) always wins.
- **For code (WP 6):** `scouts.md` 1, "For the build", point 2.

## Final review, 2026-12-23
- **Vanilla texts our changes made false** are patched by `gen --slice 9 --pages` (table `VANILLA_TEXT` in `tools/xo_pages.py`): the three dropship pages and Operation Endgame (16 / 20 / 24 / 24 seats, any number of vehicles), and six tooltips: vehicle limit, Time Units (two), mind control (two), aircraft hardpoints. They are in English for players of other languages. If a game update changes a text, the generator stops and names it. Whether the game reads patched tooltips is not seen yet [?].
- Medal tooltips are written by our code already. Read, but not compared with numbers: what vanilla says about laser and Gauss armour effects.
- Pictures: `SAME_AS` (page shares another page's picture) and `ICON` (an icon of ours that is no reward) in `tools/xo_pages.py`.
