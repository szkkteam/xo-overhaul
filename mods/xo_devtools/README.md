# XO Dev Tools

**Status:** built, untested in game · **Game version:** 7.29.0 · **Mod version:** 1.0.0 · **Kind:** code mod (C# + Harmony, no data)

## What it does (player-facing)

Press **F10** in the geoscape or in a ground-combat mission to open a developer console. It has quick buttons plus a
command line (Enter runs a command, Up/Down scroll through history, `help` lists everything). Use it to test late-game
content (dropship tier 2/3, 16–24-soldier squads, late research and items, promotions) without playing for hours.

**Caution:** this is for testing only. The game doesn't flag the save, but the console breaks balance. `research all` also
completes story and endgame research, which can start the endgame chain. Use a throwaway save. Disable the mod for real campaigns.

### Commands

| Layer | Command | Effect |
|---|---|---|
| any | `help`, `clear` | command list / clear output |
| any | `vanilla on\|off` | switches on the game's own hidden cheat mode (`-cheatmode -showDebugUI`). In GC, **H** opens the vanilla cheat panel, and letter keys over the cursor become cheats (M heal, K kill, U max HP, Ctrl+T max TU, Ctrl+F win…). Turn it off for normal play. |
| strategy | `cash [100000]` | add funds |
| strategy | `research <name>` / `avail` / `all` / `list [filter]` | complete one research / all currently available / everything (repeats while new research unlocks) |
| strategy | `finish` | finish all running research and engineering tasks and every building under construction |
| strategy | `item <name> [qty]` / `item list [filter]` | put items into the selected base's stores (any item in the campaign requisition, including mod items) |
| strategy | `aircraft <name>` / `aircraft list` | build an aircraft instantly into an empty hangar, e.g. `aircraft dropship_tier2` |
| strategy | `recruit [8]` | hire N soldiers for free (ignores living space) |
| strategy | `soldiers` | list soldiers with rank and stats |
| strategy | `stats [90] [name\|all]` | set Accuracy/TU/Reflexes/Bravery/HP/Strength/Psi |
| strategy | `promote [name\|all]` | +1 rank, fires the promotion event (for xo_skills) |
| strategy | `day [1]` / `day stop` | fast-forward N days at top speed, then restore your speed |
| strategy | `mission <name> [force]` / `mission list [filter]` | start a strategy mission now, e.g. `mission abduction^tier2` |
| GC | `reveal`, `tu`, `heal`, `god on\|off`, `win` | reveal the map / refill TU / heal + clear stun and bleeding / Xenonauts take no HP or stun damage (resets each mission) / complete the objectives and end the turn |
| GC | `kill [visible\|all]` | kill the visible aliens (default) or all aliens |
| GC | `spawn <producer>` / `spawn list [filter]` | spawn an alien crew (a template producer, e.g. `ufos/crew_scout^psyon`) in the alien spawn zone nearest the selected soldier |

Every command and its result is logged as `[xo_devtools] …` (WARN). Read them with `python tools/x2.py log`.

**Not feasible / not included:** spawning at the exact cursor tile (the game only spawns into map spawn regions; we
use the region nearest the selected soldier). Blocking clicks on game uGUI buttons under the console window (IMGUI
can't block uGUI, so keep the window over empty map). Unlocking research while skipping prerequisites in bulk (`research all`
follows the real unlock chain; `research <name>` on a locked project forces it).

## Files

| File | Kind | Change |
|---|---|---|
| `assembly/common/XoDevTools.dll` (+ `.pdb`) | code | console MonoBehaviour, commands, 3 Harmony patches (input focus, god-mode HP/stun) |
| `src/*.cs`, `src/XoDevTools.csproj` | source (not deployed) | build: see `docs/code-mods.md` |
| `NOTES.md` | notes (not deployed) | vanilla dev features found, the API used by each command, risks |

## How to test in game

1. Load a campaign save. Press **F10**: the window opens and shows "Context: Strategy". Click **+100k cash** and check that the funds go up.
2. Type `aircraft dropship_tier2` (with a free hangar) or `recruit 16`, then `soldiers`.
3. In a mission, press F10 → **Reveal map**, **God ON**, **Kill visible**. Afterwards run `python tools/x2.py log` and look for the `[xo_devtools]` lines.

## Changelog

- 1.0.0 — initial: F10 IMGUI console, strategy and GC commands, vanilla cheat-mode toggle.
