# Last review before the release (2026-12-23, 18:00, on _xo_slice10q)

13 read-only reviews. Status: open / given to <who> / done in <copy> / accepted (why).

| # | From | Severity | Finding | Status |
|---|---|---|---|---|
| 1 | shell | install | `scp_probe` and `xo_devtools` are ticked beside ours; a new campaign started with scp_probe on takes its content into the save | tell the user before the first new campaign |
| 2 | shell | small | a module that fails at start is only named in the log; its data stays active (matters after a game update): one message on the first geoscape screen | code: done in `_xo_next/src`, not built, not seen in game |
| 3 | shell | small | manifest version 1.10.x against 2.0.0 in README | done by xo_release.py at install |
| 4 | texts of people | fault | Mind Shield MK1 text promises to stop psionic attacks; it does not stop mind control | done in `_xo_next` (research, page, item and tooltip, workshop, README) |
| 5 | texts of people | small | gas-proof suits listed as if complete | done in `_xo_next` (research and page) |
| 6 | texts of people | small | src/Strikes/RallyModule.cs:132 "rallies 1 soldiers", "1 of them are back" | code: done in `_xo_next/src`, not built, not seen in game |
| 7 | save in mission | small | src/Strikes/RallyModule.cs:69: who panicked is only in memory; after a load the whistle gives morale but no Time Units. Repair: round note on the mission entity in `Broke`, read and clear in `Blow` | code: done in `_xo_next/src`, not built, not seen in game |
| 8 | save in mission | test | never seen live after a load: Caller, Andronx, mine, scale, whistle, mutations | script m9_midsave (script expert) |
| 9 | machines | fault | data raids (Cleaner Data Raid, UOO-1 Sabotage): items carried by riders of the Mastiff do not count in the extraction zone, raid lost | code: done in `_xo_next/src`, not built, not seen in game |
| 10 | tests | test | features never seen in the running game (mutations, droids and vehicles, air weapons, clouds, heavy strikes, base defence, abduction, campaign end, suits, honest campaign) | seven script writers, run after 23:45 |
| 11 | tests | small | README and test list say "Normal"; the game calls that difficulty "Soldier" | done in `_xo_next` (README line 245, test list line 3; no other place) |
| 12 | mutations | fault | Night Eyes and Compound Eyes do nothing in the dark (only VisionRange raised, not NightVisionRange) | code: done in `_xo_next/src`, not built, not seen in game |
| 13 | mutations | small | with the Surgery Suite an injection can push a soldier below 50 % into recovery | code: done in `_xo_next/src`, not built, not seen in game |
| 14 | mutations | small | regeneration does not heal riders of the Mastiff | code: done in `_xo_next/src`, not built, not seen in game |
| 15 | skills | small | choice window: machinegun reload at half cost only from vest or pouch | code: done in `_xo_next/src`, not built, not seen in game |
| 16 | texts of people | small | README 138: older campaigns are asked for skills at once, not at the next promotion | done in `_xo_next` (README line 138) |
| 17 | looks | fault | Wraith Field Officer loses his violet paint after the first wound (cloak puts the old material back) | code: done in `_xo_next/src`, not built, not seen in game |
| 18 | enemies | small | a Praetor's fall takes 40 morale from our own mind-controlled soldier | code: done in `_xo_next/src`, not built, not seen in game |
| 19 | looks | small | a gun destroyed on the ground makes all later guns of its type keep vanilla colours | code: done in `_xo_next/src`, not built, not seen in game |
| 20 | looks | small | Brute repair also touches vanilla bodies default^arid^male^2/3/4 | code: done in `_xo_next/src`, not built, not seen in game |
| 21 | enemies | small | Chieftain study: "wounded Sebillians get back up" is wrong | done in `_xo_next` (research and page; the sentence stood nowhere else) |
| 22 | pictures | small | five Xenopedia pages show the wrong thing: Swarm Drone, Chieftain, tanks Hunter, Scimitar, Siege | icons agent |
| 23 | inventory | fault | changing to a lighter suit can silently take the armour module off (item in vest column 5 is moved) | code: done in `_xo_next/src`; check in the suit script, not built, not seen in game |
| 24 | inventory | small | campaign begun without any XO inventory: old belt and empty backpack grid | done in `_xo_next` (README line 110) |
| 25 | strikes | fault | airstrike marker missing although the squadron patrols beside the site (reach 13 = distance where the game ends the flight) | code: done in `_xo_next/src` (reach 26), text: done in `_xo_next` (research, page, README line 88), check in the air script, not built, not seen in game |
| 26 | mines | small | smoke, fire or a strike over a proximity grenade disarms it for good | code: done in `_xo_next/src`, not built, not seen in game |
| 27 | campaign | none of ours | no dead end in the data; vanilla: the finale needs an Eternal taken alive | done (README, test list) |
| 28 | planes | fault | `xo_reactor_plasma` and `xo_reactor_hp4` show the text of armour plating | done in `_xo_next` (both have a true text of their own) |
| 29 | planes | fault | "Launch Aircraft" tooltip says squadrons of up to three, with us five | done in `_xo_next` (tooltip patched). Accepted: the message "Up to three aircraft can be formed into a squadron" stands only in vanilla's en-US.csv, which we do not patch |
| 30 | weapons | small | "Plasma" names left: Heavy Machinegun for vehicles, Droid Machinegun, Droid MK3 texts | done in `_xo_next` (Fusion everywhere, ids unchanged). Vanilla's own "Plasma Autorifle (Vehicle)" in the stores is Fusion now as well, as it already was in battle |
| 31 | armour | small | Field Webbing names only Colossus as unsuitable | done in `_xo_next` (Colossus, Ripper or Devastator) |
| 32 | planes | small | README: the Lancer has five torpedoes, not four | done in `_xo_next` (5, or 4 and Point Defence) |
| 33 | planes | small | Merlin "turns more slowly than anything else we fly", the AWACS is as slow | done in `_xo_next` ("than any other fighter of ours") |
| 34 | armour | small | gas-proof suits listed as if complete | same as row 5, done |
| 35 | machines | small | Field Workshop text says every wreck is rebuilt at half price; the four combat droids are not | done in `_xo_next` (README, project and page name tanks, mechs and Mastiff; droids at the full rebuild price; balance unchanged) |
| 36 | clouds | small | dense smoke "hides more"; smoke only lowers the chance to hit, sight stays | done in `_xo_next` (x0.6 / x0.2 / x0 through 1 / 2 / 3 tiles, as in clouds.csv and ProjectileConflict; also thermal and alien smoke, Scimitar, README) |
| 37 | clouds | small | no text says that a cloud also hits once when it lands | done in `_xo_next` (research, page and workshop texts of the grenades and HEVY rounds of chem, EMP and thermal clouds, README; not in the item texts and rocket turrets) |
| 38 | airstrike | small | README: "or there is no marker" beside the site is too strict | done in `_xo_next` (click the site itself; close beside it works too) |
| 39 | mutations | none (checked) | an open crash or terror site was said to block every serum and skill choice | no fault in the code: only a `GroundCombatMission` counts; it is made when the landed team starts and removed once the results are in the soldiers. Battle copies are made at its start, so an injection before boarding is kept. Only the comment was made clearer. `m10_1_inject`, section open_mission, expects the wrong thing: with only `mut.site` the serum must be OFFERED |

Not covered by any test (shell): shot-down dropship with more than 16 aboard, rescue with a full ship, selling or moving planes, second base.
