# Slice 9 build spec — "Total War": the finish (2026-12-22)

Same format as `docs/design/slice-8-spec.md`. This is the last slice. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code or our tools · **[S]** read by a scout (file named) · **[?]** not verified · **[GAME]** only a start of the game can prove it.
Nothing was run in game. I wrote this one file only.
Ground rules: **live tests are paused**; every package is proven offline as far as that goes, the rest is in section I · a finished, stable mod beats one more feature, so the cut line is strict and most of the slice plan's row 9 is left out on purpose · no shipped id renamed or deleted · every code part has a switch.

## Amendments (on top win)
1. **Nothing in the user's game changes before the user says so.** Steps 4, 5 and 7 of H (copy over `mods/xo_overhaul`, undeploy the test mods, deploy) wait for that word; everything before them is done on our side.
2. The planes are finished (shapes confirmed by the user, painted, frozen in `_xo_slice7`).
3. The id check becomes a tool of its own, `tools/xo_ids.py`, run at every freeze from now on.
4. User decision 1 (Ballistics Overhaul) and 2 (dev tools) are asked once, together with the final test, not before.
5. The user lifted the pause on 2026-12-22 23:10: the live tests of I run through the test harness agent, on frozen copies.
6. **Workshop originals:** none is installed (Steam's list for the game is empty), so the user's first step in H falls away. If one comes back: Stronger Soldier, Absolute Shots, Impactful Medals and Aircraft Hardpoint must stay off; Weapons-Aliens-Tech and Combat Droids bring a second set outside our balance; Ballistics Overhaul has no direct clash but replaces the hit calculation (our tables no longer hold, big machines are hit only in the middle).
7. **Dreadnought: left out** (scout 2: three more files, two unfinished vanilla weapons, fails the air gate, and the player could not tell it from a Battleship). Line 4 of the in-game check falls away; crews for it are not measured. If the endless stretch needs more bite, the balance pass changes the Battleship's wing in `balance/air_wings.csv`.
8. **Gates of E, read like this:** gate 2 counts on Normal; the hardest setting may be harder and is only shown. "Within 10 points" = crew divided by squad falls at most 10 % from phase to phase. Gate 6 is judged with a player who aims for the headline techs; open projects for the weak player at most 25. From Harvester and Battleship on the weak player needs **four planes** (a hunter line makes it worse).
9. **Money: guns and suits get cheaper from day 194 on, not before** (until day 130 both players have money left). Target in `tools/xo_money.py`: the weak player who skips steps keeps at least $1M at every checkpoint, the strong one is never under zero with the day's kit but cannot buy everything before day 300. Sale prices follow: nothing may ever sell for more than half of what it costs to build, material included. No extra monthly income unless prices alone fail.
10. **The way to the headline techs is shown** in the projects' texts and their order in the list, not by cutting points.
11. **The 15 MK steps without a handling gain get one** (list in `slice-9-handoff/balance.md`).
12. **Research table:** all changes are in `slice-9-handoff/tree_changes.csv` (step 8 with the slice 8 merge, steps 9 and 9t in slice 9). The row `xo_autopsy_harridan` goes too, because the Harridan is not in the mod; if she comes back, so does the row (text stays in `tree_changes.csv` and the frozen slices).
13. **CatchUp unlocks Xenopedia pages of an old save quietly** (WP 6): otherwise the first clock step opens a window with up to 130 pages.
14. **Money, decided** (changes 9 and 11): the price curve of `slice-9-handoff/prices.csv` ships (first cuts on day 145, late May; the late guns and suits from day 194; no item sells for more than half its build cost: today 198 of 232 do). No extra funding unless the **average** player falls under zero with the day's kit; the weak player is shown, not failed. Funding stays one number that can be raised after the user's playthrough. Only 8 MK steps lack a gain, 3 more only the name. **Checked:** the average player holds +2.4M at worst, so funding stays 0 (vanilla itself raises it on day 89; phase 3 on day 180 is the date to use if it is ever needed). The Singularity mech gun is a heavy cannon (1.17 x the Pulse cannon on day 300, $330,000); the price rule reads the new prices. **Order after the slice 8 freeze:** prices (`xo_prices.py apply`), handling gains, last tier, tree steps 9 and 9t, pages, new duel baseline; one owner at a time in `_xo_next`.

## Facts first
**Settled by lookups [V]:**
1. Vanilla has **no Dreadnought and no Mothership**: no alien aircraft profile, no mission definition, no map. Only two unused weapon items exist (`ufo_dreadnought_beam`, `ufo_dreadnought_cannon`) and an entry in `mission_spawn_categories.json`.
2. The only wave mission is `wave_defense^uoo_bridge`, on its own map.
3. Our mod has 3 Xenopedia pages; vanilla has 101. The tree has 136 projects of ours.
4. The live mod `mods/xo_overhaul` is still slice 1 (version 1.0.0, installed and enabled). Slices 2-6 are frozen copies; slice 7 is in `mods/_xo_next`, slice 8 in `mods/xo_striketest` with its own `modules.json`.
5. Whole tree today: 0 errors, 0 warnings; open projects 13 mean / 21 worst on day 250, 12 / 20 on day 300; all headline techs reached in 98-100 % of runs [V `xo_tree.py check`].
6. Long alien turns: fighting costs the time, not the head count; there is no single setting [S `slice-8-handoff/scouts.md` 10].

**Scout questions**
1. Xenopedia: the shape of an entry, how a project or item points to its page, and whether pages are fixed when a campaign starts (the slice 7 code scout says lists are).
2. May a new alien aircraft profile with `UFOType` Battleship carry the two Dreadnought weapons and vanilla's Battleship prefab, crash map and crew without any other file?
3. Which of our Harmony targets no longer match the decompiled game (`tools/xo_hookcheck.py` over the merged code)?
4. Which ids of every frozen slice are missing in the merged mod (must be none)?
5. Which Workshop originals are subscribed in `C:/Steam/steamapps/workshop/content/538030/`, and which files of ours do they also touch?

## A. The user's wishes, one by one
| Wish | Where it lives | Still open | Verdict |
|---|---|---|---|
| X-Division depth | 136 projects, 12 weapon branches, 13 suits | no reading pages | **build:** Xenopedia (D) |
| | | X-Division 1.00 numbers (backlog 3) | leave out: needs 5.7 GB the user would have to fetch; 0.99 carried the design |
| squads twice as big | 16 / 20 / 24 seats, crews x1.75 | Dragonfly loading picture one cell off (backlog 7) | leave out: cosmetic code no test can see offline |
| frightening gunfights, many bullets | flat TU, bursts, suppression, big magazines, the ladder | real bullet paths, first-person view and kill cameras of *Ballistics Overhaul* | leave out, and say so plainly: it is the one chosen Workshop mod that is **not** inside ours (user decision 1) |
| pouches and gear | inventory module, kit layouts, TU by position | Fox hood and mask (backlog 6) | leave out: extra mesh on a head bone, cosmetic |
| more armour | Jackal to Paragon, Devastator | — | done |
| unique enemies | 14 new, each seen live | Harridan (own body, on hold) | leave out; model and clips stay stored |
| | | Swarm Queen, Praetor Overmind | leave out: two more bodies and boss rules nobody can prove offline; rows change (G) |
| mechs | Spiritwolf, Timberwolf, URSA; Mastiff | URSA at full power | **build**, data (C) |
| fighters | six aircraft, wings of five | their pictures (slice 7 left them) | **build:** finish before anything else (J, WP 1) |
| | | singularity mounts | **build**, data (C) |
| tanks as an armada | no cap, three tanks, plates | — | done |
| firepower on both sides | strikes, beacons, clouds | Frontline mission, Dreadnought, Mothership | B |
| deep tech tree | done; list near 15 | — | done |
| soldier skills | tracks and passive skills | active skills as issued items (cut in slice 4) | leave out |
| medals | themed medals with abilities | — | done |
| DNA traits | serums v1, v2, Eternal | Andron augments (backlog 9) | leave out: no item and no code exists |
| Workshop mods merged | Weapons-Aliens-Tech, Stronger Soldier, Absolute Shots, Impactful Medals, Combat Droids, Hardpoints | Better Loot (dropped by the user), Ballistics Overhaul (above) | six of eight inside; none may run beside ours (E) |
| own 3D models | AntiMatter and Dark guns, MAG and Pulse, machines, planes | Division family models (backlog 8) | leave out of this slice: art, no risk to the mod, can follow any time |
| "alien strategy that answers your strength" (slice plan) | escort ladder, hunters, Lances are the fixed answer | an adaptive director | leave out: code on the campaign's heart with no offline proof |

## B. Frontline, Dreadnought, Mothership
- **Frontline as its own mission type: leave out.** A wave mission exists once, on its own map (fact 2); a second one needs a mission definition, spawner units and a map rule that only play can prove. **What is built instead, by data:** the last two terror tiers become the big battle. Their crews already hold Callers (shipped code that brings waves), officers with beacons, Goliaths and Walkers; the table agent sets them so that both tiers reach the top of their band, and `xo_liaison`'s locals stand there. No new file type.
- **Dreadnought: build as an air threat only**, if scout 2 says yes. A new profile (the slice 7 way: new profile, vanilla `UFOType`), Battleship body, the two unused weapons, more health and armour, a wing of five. It appears in the endless stretch in place of every third Battleship. Shot down, it is a Battleship crash site with a Battleship crew. If scout 2 says no: leave out.
- **Mothership: leave out.** Nothing exists to build on (fact 1).

## C. Last-tier content (data only)
| Row | Reward | Built from |
|---|---|---|
| `xo_singularity_weapons` | `xo_mech_gun_singularity` (one step above the Ion mech gun, at most x1.25, handling gain: no reload in the 5 turns of the measure) and `xo_air_singularity` (torpedo, one step above tier 4) | children of shipped items |
| `xo_mech_ursa_full` | `xo_ursa_plate_full` (one plate step) and the right to mount the singularity gun | `hulls.csv`, `hull_plates.csv` |
| `xo_andronx_command` | `damage:andron:0.15` and `damage:drone:0.15` (proven grant type); the "tool that turns a machine" is **not** built | tree row only |
| `xo_int_praetor_overmind` | renamed in its text to an interrogation of the Praetor we have; evidence `captured_xo_praetor` and `captured_eternal`; reward `op:300` | tree row only |
| `xo_autopsy_swarm_queen` | **row removed** (never shipped, nothing depends on it) | — |
- Alien answer to the two new guns: the endgame and Dreadnought crews are re-measured with them in the reference squad; better guns in the band, no heads.
- The command hierarchy of the slice plan is already in the game: Praetor aura (slice 4) and Andronx shutdown (slice 5).

## D. Xenopedia (backlog 10)
- **One page per research project of ours that grants something the player uses**, generated by `xo_tree.py gen` from `tech_tree.csv`: title = name, text = the row's description plus one generated line per reward ("Unlocks: …"), picture = the reward's existing icon. No new writing except where a description is under two sentences.
- Pages for new enemies reuse their study or autopsy row.
- If pages are fixed at campaign start (scout 1), CatchUp adds them like projects.
- **Offline gate:** every `xo_*` research file names a page that exists, every page names a picture that exists (validator), and a fixture project without a page makes the gate fail.

## E. Balance pass over the whole campaign
- **One command, `python tools/xo_balance.py`** (new, only calls what exists and one small money script), writes `docs/design/slice-9-handoff/balance.md`. It may take minutes as a whole; each part alone stays near one minute.
- **Two players:**
  | | Strong | Weak |
  |---|---|---|
  | Kit | the day's best gun and suit | one tier behind |
  | Squad | all seats, 4 machines from day 150 | all seats, 1 machine from day 194 |
  | Air | wings of five, a hunter line | three planes, vanilla lines |
  | Lab | `LAB_MODEL` as it is | 80 % of it |
  | Money | high column of `slice-6-handoff/scout-income.md` | low column |
- **Checkpoints:** days 30, 73, 130, 194, 241, 274, 300 and the endgame.
- **Gates (all must hold for both players unless said):**
  1. Guns: `xo_ladder.py table` prints no ERROR; every MK step at most x1.25 with a named handling gain.
  2. Crews: `xo_crews.py check` and `power`: each phase's median crew rise within 10 points under the strong squad's; against the weak squad no crew out-damages the squad per turn by more than x1.5.
  3. Machines: the duel table of `xo_hulls.py` unchanged.
  4. Strikes: `xo_strike.py` gates with its failing fixture.
  5. Air: `xo_airsim.py`: the weak player's three planes beat the escorted UFO of each checkpoint with at most one plane lost, up to the Cruiser; from the Harvester on they need a hunter line, and the table says so.
  6. Lab: with 80 % lab every headline tech is still reached in at least 90 % of runs by day 360; open projects stay at 13 mean / 21 worst or below.
  7. Money (`tools/xo_money.py`, the income model as a script): the weak player can pay kit for all seats, three aircraft and one machine at every checkpoint without going under zero; the strong player cannot buy everything on the list before day 300.
  8. A fixture per gate that must fail (a x1.4 gun step, a crew 30 points behind, a tech at 0 points).
- Changes are numbers in `balance/*.csv` only. Each change to a shipped number is listed in `balance.md`.

## F. Long alien turns
- **Build the small switch, default off:** code part `fastturns` raises the game speed during the alien phase and returns to normal when a hidden action ends, on a death and on reaction fire [S the three places are named in scouts 10].
- Off by default because a missed reset would leave the game fast, and only play shows it. Live test 10 decides whether it is turned on for the user.

## G. Research
- Rows after C: `xo_singularity_weapons` and `xo_mech_ursa_full` keep 6,000 points (first day 300); `xo_andronx_command` and `xo_int_praetor_overmind` are autocompletes; the Queen's row is gone. Day 300 has 12 mean / 20 worst today with all five rows counted, so the slice lowers the list.
- **Gate:** `xo_tree.py check` 0 errors, 0 warnings, no `planned:` reward anywhere in the tree.

## H. From staging to the one mod `xo_overhaul`
**Order (main session; each step has an offline check)**
1. Finish slice 7 (pictures), freeze `mods/_xo_slice7`. Merge slice 8 from `mods/xo_striketest` into `mods/_xo_next`, its four switches into the one `modules.json`; freeze `mods/_xo_slice8`. Build slice 9 on top.
2. **Id check (scout 4):** a script lists every template path and research id of each frozen slice and fails if one is missing in `_xo_next`.
3. **Hook check (scout 3)** and a clean build of the one DLL; `modules.json` lists every module; `NOTES.md` says what each switch does to a running campaign.
4. Keep the present live mod as `mods/_xo_slice1` (it was never frozen). Copy `_xo_next` over `mods/xo_overhaul`, version 2.0.0. `x2.py validate xo_overhaul`, `x2.py status`.
5. **Out of the game's Mods folder** (`x2.py undeploy`; the sources stay in `mods/`): `xo_airtest`, `xo_bigtest`, `xo_striketest`, `xo_harridan_test`, `xo_probe`, `xo_probe_art`, `xo_inventory` (its code is inside the overhaul; both at once would patch the same screens), `xo_autotest`. `xo_devtools` stays installed and **disabled**.
6. `scp_probe` in the Mods folder is not ours: untouched, the user unticks it.
7. Deploy `xo_overhaul`. README, `docs/mod-catalog.md`, and `docs/final-test-list.md` cut to one run in campaign order.
- **Existing saves:** the final test starts a **new campaign**. CatchUp is built to carry a running one, but that is on the [GAME] list (live test 9), not promised. Old saves are not deleted.
- **Workshop originals:** none may be active beside ours (scout 5 lists what is subscribed).
- **What the user does at the end:**
  1. Steam: unsubscribe or disable the Workshop mods named in the README.
  2. Main Menu → Mods: tick only **XO Overhaul**; untick everything else, including XO Dev Tools and scp_probe. Apply Changes, restart the game.
  3. New campaign, Normal.
  4. Play, with `docs/final-test-list.md` beside it. If one part misbehaves, its switch in `assembly/common/modules.json` turns it off (the README lists them); the frozen slices tell us which slice brought a fault.

## I. Tests
- **Offline:** `x2.py validate xo_overhaul` · `xo_tree.py check` · `xo_balance.py` with all fixtures · id check · hook check · Xenopedia gate · `x2.py status` shows only `xo_overhaul` deployed and in sync.
- **Live, when the user lifts the pause: ten, ordered by what breaks most if it is wrong** (scripts exist or are written now and checked with `--dry`):
  1. New campaign on the final mod: main menu, every module on, no exception, no failed patch; 200 days of strategy with every project finished by console.
  2. First mission: launch 16, one turn, save, load, win, results, back.
  3. Load the slice 1 campaign with the final mod (CatchUp): strategy opens, one project of each later slice can start.
  4. Machines in the shipped code: Mastiff and URSA drive, fight, carry riders, survive save and load.
  5. Strike chain: mark, save and load in each step, impact once on the shown tiles; an alien officer throws his beacon.
  6. Every gun prefab fired once, model in hand (the stopped `a5_guns` batch).
  7. Air: own planes on every screen, wings of five, one escorted Cruiser fought and auto-resolved.
  8. Late missions with 24 seats: terror 7, UOO bridge, endgame part 1 into part 2.
  9. Mind control, Praetor aura, Andronx shutdown on the final code.
  10. One saved fight at speed 1 and with `fastturns`.

## J. Work packages
**Hand-off board:** `docs/design/slice-9-handoff/` (`scouts.md`, `tables.md`, `tree.md`, `items.md`, `enemies.md`, `code.md`, `art.md`, `balance.md`, `release.md`).
| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 0 Scouts 1-5 | scout swarm; C# engineer for 3 | `scouts.md` | — | now |
| 1 Slice 7 pictures, slice 8 merge | art-builder; mod-engineer | plane pictures; `_xo_next` merge, `modules.json` | — | now |
| 2 Balance tool | mod-engineer | `tools/xo_balance.py`, `tools/xo_money.py`, fixtures | — | now (new files) |
| 3 Last-tier items | mod-builder | rows of C in `balance/*.csv`, generated items, builds | 1 | yes |
| 4 Dreadnought, terror tiers | mod-builder | one alien profile, producers, wing; crew rows of terror 6-7 | 1, scout 2 | yes |
| 5 Xenopedia | mod-builder | page generation in `tools/xo_tree.py`, `template/common/xenopedia_entries/xo_*` | 1, scout 1 | yes |
| 6 Code | mod-engineer | `fastturns`, CatchUp for pages, `NOTES.md` | 5 | — |
| 7 Balance pass | mod-engineer | `balance/*.csv` numbers, `balance.md` | 2, 3, 4 | — |
| 8 Research | mod-builder | rows of C and G, `xo_tree.py gen --slice 9` | 3, 5 | — |
| 9 Review | mod-reviewer | whole mod: ids, hooks, switches, texts | all | — |
| 10 Release | main | section H, README, catalog, final test list | 9 | — |

## K. Risks and cut line
- **The merged code has never run as one.** Slices 6 to 9 are proven in prototypes or on paper. Live tests 1 to 4 are worth more than any feature here.
- **The balance pass is arithmetic.** It can keep both players inside bands; it cannot tell whether a fight is fun.
- **CatchUp over eight slices** is the least proven promise, so the final test uses a new campaign.
- **Cut line, first to go:** (1) Dreadnought, (2) `fastturns`, (3) singularity air weapon, (4) Xenopedia pictures (text only). **Never cut:** slice 7 pictures and the slice 8 merge, the balance pass with its fixtures, the id and hook checks, Xenopedia text, the release steps.

## In-game check (lines for `docs/final-test-list.md`)
1. Only XO Overhaul is ticked; a new campaign starts with 16 soldiers.
2. A finished research of ours has a Xenopedia page.
3. The last terror sites (28 to 42 enemies on Normal) and the Battleships (42 to 44, the biggest fights together with the final mission) can be won by both a rich and a poor squad.
4. Late in the war a Dreadnought arrives with five escorts.
5. The URSA takes its last plate and the singularity gun.
6. Alien turns: how long do the longest feel?

## Decisions only the user can make
1. **Ballistics Overhaul.** It is not inside our mod. After the final test the user may try the original beside ours; we have not checked that it runs on 7.29 or with our code. My recommendation: not in the first playthrough.
2. **Dev tools during the user's test.** Off, as asked. With them on (F10 console) a late mission can be reached in minutes; their choice.
