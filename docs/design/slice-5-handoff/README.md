# Slice 5 hand-off board

Agents cannot message each other. Each owner writes only his own file here, as soon as an id or path is final; read the others' files before you start a step and again before you report.

**Spec:** `docs/design/slice-5-spec.md`. The 21 amendments on top win over the text below them. Checked facts: `scout-a.md`, `scout-b.md`, `scout-c.md`, `items.md` ("Final transporter").

**Started 2026-12-22.** Slice 4 is frozen as `mods/_xo_slice4/`. Work happens in `mods/_xo_next/` only. Never touch `mods/_xo_slice2`, `_xo_slice3`, `_xo_slice4`, `mods/xo_overhaul`.

| Owner | Board file | Owns in the mod |
|---|---|---|
| weapons | `weapons.md` | `balance/weapons.csv`, `ammo.csv`, `branches.csv`, `classes.csv`, `tools/xo_gen.py`, `tools/xo_power.py`, all gun, clip and vehicle gun templates |
| enemies | `enemies.md` | `balance/enemies.csv`, `tools/xo_crews.py`, new alien actors, their armour, loadouts, corpses, crew files under `data/` |
| armour | `armour.md` | `balance/armour.csv`, the four suits, mind shield MK2, their projects |
| items | `items.md` | droids MK3-4 with their guns, aircraft builds, both teleporters, Eternal serum, `xo_strip_dark` and core |
| tree | `tree.md` | `balance/tech_tree.csv`, `tools/xo_tree.py`, research projects, Xenopedia |
| C# | `code.md` | `src/`, `assembly/` (all json there) |
| art | `art-units.md`, `art-armour.md`, `art-icons.md`, `art-guns.md` | `texture/`, `assetbundle/` |

**Rules**
1. An id from the spec is final the moment you use it. Names of others you need but cannot find on the board: take the spec's id and write it down as "expected".
2. Pictures are ready: names in `art-icons.md`. Use them at once, even before they are installed.
3. Every number that concerns firepower comes from `tools/xo_power.py`.
4. A shot's `DamageType` comes from the clip. Each new gun needs its own clip.
5. Texts say what the item really does with its final numbers.
6. `python tools/x2.py validate _xo_next`: 0 errors, and no more than the 4 known warnings when everybody is done. While others are still building, errors about their files are not yours: name them, do not fix them.
7. Run nothing in the background; split slow commands. No deploy. Quote file variables and end searches with `</dev/null`: a grep without a file hangs forever and your report is lost.
