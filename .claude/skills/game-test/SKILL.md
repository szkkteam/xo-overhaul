---
name: game-test
description: Playbook for running the real Xenonauts 2 game unattended to test our mods - isolated profile, scripted campaign and missions, asserts, screenshots, reading the result. Use before calling a code or data change "working in game", to reproduce a bug, or to measure something in the running game.
---

# Test in the real game

Step, command and check tables: `docs/tools.md`, "Test harness". What we want to know next: `docs/live-tests.md`.

## Rules (user, 2026-12-22)
- **Live only for critical parts, or where the code cannot tell.** A run answers a question about the engine. Data, texts and our own arithmetic are checked with `x2.py validate` and by reading.
- **Batch.** Collect the questions of a round into scripts and run them in one start. Keep a batch under about 45 minutes; `run.py` warns.
- **Only the mods under test are active.** Name each with `--mod`; the runner adds only `xo_autotest`. Frozen copies work (`_xo_slice16a`), but never together with `xo_overhaul` (same UID).
- **Is there a file `tools/harness/PAUSED`? Then the user has stopped live tests:** start none, queue none, never delete the file yourself. `--dry` is allowed.
- **Only one game can run at a time**, and a neighbour project uses it too: one queue (`C:/workspace/xenonauts-scp/tools/harness/locks`). No jumping the queue. In that folder only our lock files, everything else there is read-only.
- **The user goes first.** If a game is open that we did not start, the runner waits. Never kill it, never test in the user's profile, never `x2.py deploy` just to test.
- Start it **in the background** (queue + run can take hours) and with **your own `--profile`**.

## Steps
1. `python tools/x2.py validate <mod>`; build the DLL and look at the exit code of the build itself, then `python tools/xo_hookcheck.py <mod>` (hooks and event systems against the game, seconds). `run.py` repeats it and does not queue a mod with a fault.
2. Write `tools/harness/scripts/<name>.txt`: first line = the question. Set the case up with `cmd`, then assert the **effect**, not that a command ran. `# needs: strategy` saves the campaign start when that is not the test. Put `must` before each step that everything after it needs (`must cmd spawn ...`, `must mission ...`): it stops the script at the cause. Not before one of several independent cases, or its failure hides the others.
3. `python tools/harness/run.py --mod <mod> --profile <you> --script "<name>*.txt" --dry`: shows packs, command and queue without a game, and refuses names that no DLL of the run has.
4. The same without `--dry`, in the background.
5. Read in this order: the table → the first failure (later ones are often its echo) → the `STATE` line below it → "problems reported by the game or a mod" → `fail_<line>.png` → `tools/harness/player_xo_<you>.log`.
6. **Look at the screenshots** in `tools/harness/shots/xo_<you>/`. Asserts can pass while the player sees nothing.
7. Record it: `docs/live-tests.md` results, tag **[A]** in the doc the fact belongs to, a surprise in `docs/lessons.md`. Only the user's own play gives [G].

Missing a check? A mod adds its own in five lines (`docs/tools.md`, "Own commands and checks"); something every mod can use goes into `mods/xo_autotest/src/Builtins.cs`.

## Traps
| Symptom | Likely cause |
|---|---|
| turn never comes back, `ui=PlayerOverwatch` | a reaction-fire prompt nobody answers; the runner sets `AutoResolveOverwatch` in `general.json` |
| `days`: the clock stands still | an unanswered popup (`dialog=`, `ui=` in the STATE line), or `logic=GameOver` |
| 3D view black, menus fine | a value missing in `display.json` loads as 0; `Gamma` 0 is black |
| the game dies when the settings open, `SetSettings` in the stack | text missing in the `general.json` that `run.py` writes: `StartingSoldiers` loads as null and the game splits it. Written since 2026-12-24; a new text field there needs the same |
| fatal *Call Load before Get* | a template used at mission start that nothing told the game to load: `GetRequiredAssets` |
| everything passes, picture black or always the same | read the `almost EMPTY` / `IDENTICAL` warnings and look at the picture |
| exit 2 `STALL` on a loading step | the start hung without an exception: run again with fewer modules |
| `mission` starts with another crew each time | the definition picks one at random: `cmd crewpick <regex>` before it |
| *needs a ground mission* in the middle of a script | the script killed the last enemy and the mission was won: `cmd nowin on` right after `mission` |
| a geoscape step says another window is open | **the geoscape clock runs during a script** and events open windows by themselves (UFO detected, interception, arrivals): `cmd clock stop` at the start, `wait strategy 30` after a step that causes such an event |
| a check fails that would hold a second later | `until <seconds> <check>` instead of a guessed `wait` |
| a new `cmd` throws inside game code | the game method needs its screen open (`ConstructBuildingElement.TargetBuilding`): read everything it calls, also the prerequisites, before the first run |
| a picture shows the ring of an enemy but no body | nobody of ours looks at him, the game hides the model: `cmd face <soldier> <enemy>` before `focus` |
| a batch takes too long | mission start, campaign start and load cost 40-90 s each, asserts nothing: put questions about one mission into one script, no `win` at the end of a script (the next one loads the shared start), save and load once |
| the user's game opens in a small window after a stopped run | display settings not restored: `python tools/harness/run.py --restore` with no game open (normally a helper does it, `tools/harness/guard.log`) |
| works alone, fails in a batch | static state left by the script before: clear it in an `@reset` entry |
| `transition is already underway` at the end of a log | the mission counted as over while it was still loading |
| one odd exception, then many | fix the first, ignore the rest of that run |
- **New or changed harness commands go live in `p_probe.txt` first:** put each of them there once, and start the batch with `--gate --script p_probe.txt`. A broken command then costs two minutes and not the slot (three batches were lost without this on 2026-12-23).
