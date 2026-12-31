# Slice 11 B and C: combat log and mod options, facts and state (2026-12-24)

Built in `mods/_xo_next/src/CombatLog/` and `src/Options/`. Live results at the end. [V] = read in the decompiled game 7.29.0, [T] = offline test or `xo_hookcheck`, [?] = only the running game can tell.

## How it fits together
- `CombatLog/Book.cs`: the log without any game type: one action per attack, its line is written anew with every event. Fairness is decided here from `Who.Known`.
- `CombatLog/CombatLogModule.cs`: one EventSystem (21 reports, no patch) that turns the game's reports into calls of `Book`. `Panel.cs`: own canvas, order 25.
- `Options/OptionFile.cs` (read, merge, write), `Choices.cs` (what is chosen, when it counts), `OptionsModule.cs` (7 postfixes, the rows).
- `Overhaul.cs`: two factories, `CanSwitch`, `Choices.Begin` right after `SwitchedOff`, `Choices.World` before `Reconsider`.
- Tests: `python mods/_xo_next/src/CombatLog/Tests/run.py`, `.../Options/Tests/run.py`, each also with `fail`. Test files stand in `#if XO_TESTS`, so the csproj needs no entry for them.

## Combat reports of the game [V]
- One attack = one `BaseConflict` **object** through all its reports (sequence, bullets, impacts, numbers, shockwave). `BaseConflict.Equals` compares contents: group by reference.
- `ShotSequenceStart/FinishedReport` exist only for firearms. The finish also comes when the shooter dies, then before the last bullets land. A throw has only `ProjectileShotEvent` and impact or miss, a blow `MeleeStartedEvent` and impact or miss. Bullets = shots x pellets; `ProjectileShotEvent` comes once per pellet, only if the bullet has a model.
- `StatChangeReport`: health loss is negative, stun damage **positive**. Zero health with `ForceDisplay` = armour stopped it. Queued, so it comes after a synchronous `ShockwaveFinishReport`.
- Fire, gas and the like: a new `ThrowingConflict` per victim and tick, `AbilityKey` "NOT SET". Bleeding: a number without a conflict, then `BleedingWoundsDamageReport` with the same points.
- `SuppressedReport` comes half a second later without an attacker; the suppression `StatChangeReport` of the same shot names it.
- Panic, flight and rage have no report, only `ShowToastCommand` with a translated text, sent only if the player sees it.
- `ExplosionReport.Explosion` is always null.
- `SightingStateComponent.IsVisible()` = the game shows the model. In the player's own turn that includes aliens seen earlier in the turn; `Sighted` = an old picture. Numbers also need `SightSystem.IsAddressVisibleForAnyLocalPlayer` and `EntityMessageTickerSystem.ShowEnemyDamageTicker`.
- A subscriber with a higher `Priority` that sets `Consumed` ends the event for all others: that is how the wheel over the log does not zoom.

## Screen [V]
- Canvas unit = 1080 high, at least 1728 wide. **The shot info stands bottom right** (280 wide, from 20 up, grows with its rows), so the log is bottom left: button 8..34 high, 92 wide; window 460 x 320 from 262 up, above the pictures of known aliens (to about 254). The weapons begin at about 220 (16:9) or 124 (16:10).
- Key `L` is free in `XenonautsInputMappings` (cheat mode has Alt+L). `G` belongs to the squad move.
- No `Button` for own buttons in a mission: it stays selected and the space bar presses it again. `IPointerClickHandler` does not.

## Settings screen [V]
- One prefab for all three screens; the closed generic types have separate code, so `SetSettings` is patched three times.
- Apply sets the copy, asks "keep the changes?" if `Equals` says something changed, and only then `SettingsManager.Save` writes. Our values ride on the `GeneralSettings` object (`ConditionalWeakTable`) through `Clone`, `Equals`, `ToDefault`, `Save`. `general.json` never holds them.
- The game calls `ToDefault` itself when `general.json` is missing or broken: ours is not touched then, only by the button Defaults.
- Clones must be stripped of `Localize`, `TranslationScanKeyBehaviour` and the tooltip creator **before** they wake up: they are made under an inactive object.

## When a change counts (from the code)
| Row | When | Why |
|---|---|---|
| `combatlog` | at once | only the window is hidden, it goes on writing |
| `drawbacks` | at once | `MutationStore` asks at each injection |
| `tactics`, `fastturns`, `squadmove` | next screen that loads (mission, save, geoscape) | `FastTurnsSystem` stays in a running mission after `Stop` and would set the speed again; `TacticsSystem` joins only at a mission's start; hooks would go in the middle of a turn. `Overhaul.Reconsider` starts and stops modules at every new world anyway, so no restart is needed. Late patching: the smallest patched method that is not virtual has 43 bytes of IL, Mono inlines only below 20 |
| `choice` | next load of the geoscape | `SkillChoiceSystem` is registered only when the geoscape's world is made |

File: `<profile>/Settings/xo_overhaul.json`, only what differs from the mod's files. `"options": false` in `modules.json` hides the rows and ignores the file. `"combatlog": false` there switches the module off; the row can bring it back.

## Live, 2026-12-24 (window 1600x900, 1440x900)
- `s11_options_1` 105/0 (geoscape, mission, main menu: six rows, Discard, Apply kept and refused, the log goes and comes at once), `s11_options_2` after a restart 23/0, `s11_log_1` 87/0, `s11_log_2` 17/0, `s11_look` 27/0, `s11_log_3` 62/0 (first run failed because the soldier missed; the script now shoots up to four times).
- Counter-test: with our seven hooks taken out (`xo_optbare`) and `StartingSoldiers` null the game dies in the same place, `SetSettings_Patch0`. The first live crash was the test profile, not the mod.
- The tab is called **Gameplay** on the screen; `General` is its name in the code.
- **A real shot kills before its number is told** [A]: `SingleTargetDamage` queues the `StatChangeReport`, then takes the health, and `CombatantLifecycleEvent` can come before the queue is read. `DamageHistory` then still ends with the shot before. The log waits one frame before it asks who did it.
- "Unknown: hits Eero Järvinen, 15 damage" in `after_fight.png` is a second attack, not a split one: the script lets an unseen alien hit him (`cmd xo_hit ghost man front 15`). 900 health - 83 - 15 = the 802 in the picture.
- A `general.json` without `StartingSoldiers` kills the game's own settings screen (null, `Split`). Only a file written by hand or by `run.py` lacks it, the game writes the key itself. `run.py` writes it now.
- **`s11_options_3` 178/0 with the whole DLL** (three missions, a fresh profile): `tactics`, `fastturns`, `squadmove` switched off in the settings in the middle of a mission stay on in it; the next mission has none of the three systems, no hook of `tactics` and `squadmove`, no fast alien turn, and `G` does nothing; switched on again they are back in the mission after it. Without the module Shift + click on one of ours selects him, as any click does in the plain game. New checks: `xo_part? tactics|fastturns|squadmove on|off`, `xo_parthooks? MODULE op n`.

Scripts: `s11_log_1..3`, `s11_look` (`--size 1440x900`), `s11_options_1`, then in a second start of the same profile (`--keep-saves`) `s11_options_2`. All with `--dll tools/harness/next11/XoAutoTest.dll` (`mm.answer`). `run.py` leaves `Settings/xo_overhaul.json` of a profile alone, so choices of one run stay for the next one with the same `--profile`: use a fresh profile for other tests.

Still open: a killing shot at an alien that was **hit** some seconds before (in the live run both first shots missed; `s11_log_3` now makes that hit sure, not run since), the wheel and clicks by a real mouse, the log during the banner at the end of a mission.
