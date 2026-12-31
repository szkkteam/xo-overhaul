# Slice 11: Comfort (squad move, combat log, mod options)

Ordered by the user on 2026-12-24 after the release of 2.0.0: "Start 1, 2 and 3 ... Battle report = i would say open/closable combat log". Pillars 3 and 4 (bigger squads, readable firefights). Built in `mods/_xo_next` only; `mods/xo_overhaul` is the released version and stays untouched. Installing needs a new yes from the user.

**Rules for all three:** no stats, no balance, no new content, nothing written into a save. Three new modules in `modules.json`: `squadmove`, `combatlog`, `options`. If one fails, the game plays on as before (own try/catch in every hook and every queued task, log once, switch itself off). Texts in English, short, plain. Keys must be free in the vanilla key map. Never show what the player could not know.

## A. Squad move (`src/SquadMove/`)
1. **Choosing:** Shift + click on portraits in the soldier strip (or on the soldiers) adds or removes a soldier; one key takes everyone within 8 tiles of the selected soldier. Chosen soldiers are visibly marked. Esc or a normal click on one soldier ends it. Vanilla selection stays exactly as it is while nobody extra is chosen.
2. **Order:** click on a tile. Each soldier gets his own free tile near it: roughly the formation they stand in, but a tile with cover against known aliens first; never two on one tile, never in fire, gas or an announced strike zone. The tiles are marked before the order is given; the same confirm rule as a vanilla move.
3. **Cost:** exactly the vanilla price and path of each single move, through the vanilla move command. The vanilla TU reserve of each soldier counts. Who cannot reach his tile goes as far as he can on the way; who has no TU stays and is named in one short message.
4. **Going:** one after the other, front man first. **As soon as a new alien comes into view, somebody is shot at, hurt or panics, everybody stops** and the player has control; soldiers not yet moved keep their TU.
5. **Not included:** machines on several tiles, mind-controlled or panicking men, allied local forces. Different floors: only if the vanilla path finder gets there by itself; no jetpack flights.
6. Player turn only. Changing soldier, ending the turn, loading and mission end clear the choice.

## B. Combat log (`src/CombatLog/`)
1. A panel in the mission that opens and closes with one key and with a small button; closed it is only that button. It remembers open or closed for the session. It must not cover the soldier strip, the end turn button or the shot info, and must not take clicks beside it.
2. **One line per action, not per bullet:** "Kowalski, Division Rifle, burst at Secton Guard: 3 of 8 hit, 34 damage, suppressed". Also: killed, stunned, bleeding, panic, mind control, explosion with its victims, reaction fire marked as such, alien actions the player saw. Turn headers. Colours: ours, theirs, neutral. Scroll wheel; newest at the bottom.
3. **Fair:** an alien the player does not see is "Unknown", never his name, place or health; hits on something unseen are not reported. What the vanilla damage numbers do not show, the log does not show either.
4. Clicking a line moves the camera to the place, if the player may see it.
5. At most 400 lines are kept; nothing is saved. After loading a save the log starts empty and says so in one line.
6. At the end of the mission the log can still be opened as long as the vanilla end banner stands; no new screen.

## C. Mod options (`src/Options/`)
1. A section "XO Overhaul" at the end of the vanilla **General** settings tab (main menu, geoscape and mission), built by cloning the vanilla rows, so it looks native. Vanilla settings must still load, save and cancel as before.
2. Rows, each on/off: smarter aliens (`tactics`), faster alien turns (`fastturns`), squad move, combat log, choose skills yourself (`choice` in `skills.json`), mutation drawbacks (`drawbacks` in `mutations.json`). A switch that is marked "cannot be switched off" in `Overhaul.cs` is not offered.
3. Where it is safe, a change counts at once; otherwise the row says "after restart". Which is which is decided from the code, not guessed.
4. Stored in ONE own file outside the mod folder (a deploy replaces that folder), beside the vanilla settings of the running profile. Order: that file, then `modules.json` / `skills.json` / `mutations.json`, then the default. A broken or missing file means the defaults, never an error window.
5. Apply and cancel behave like the vanilla rows on that screen.

## Build and checks
- Two builders: one for A, one for B and C. Shared files (`Overhaul.cs`, `modules.json`, `HOOKS`/README/NOTES) get single-line edits, re-read before each edit. Offline tests beside the module as in `src/Tactics/Tests`, for what can be judged without the game: tile assignment, stop rule, line building, order of the option files.
- Then one independent C# review, a freeze as `_xo_slice11a`, and one live batch: a mission with 16 men (squad move with and without a new alien, count of TU against the vanilla price, log lines against the real damage, an unseen alien stays unknown), options changed and read back after a restart, `z1_release`, `smoke`. Pictures of all three are looked at by eye.
- Live runs only when no Xenonauts2.exe runs: the user is playing now.
