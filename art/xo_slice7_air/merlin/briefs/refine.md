# Codex look-and-improve pass (gpt-6.3-astra): XF-28 MERLIN, clay model

You are the reviewer and fixer for a Xenonauts 2 mod. Read `AGENTS.md` and `art/xo_big_machines/PALETTE.txt` first. Paths are relative to the repo root.

**What it is:** our own aircraft XF-28 MERLIN: a heavy torpedo carrier: the Lancer's body between two wing pairs, 6 torpedoes hung across both, armoured flanks. It is a source for pictures only: the game shows it as a hangar picture from straight above (about 1000 x 690 pixels), a small base picture and an outline drawing. No rig, no game mesh. Paint comes after this pass.
**The shape is fixed.** Silhouette from above, proportions, loads and part names stay. Change a shape only where something is broken (floating, cut through, hole, wrong side) or unreadable from above. You may add small surface detail that reads from straight above at that size: panel breaks, hatches, vents, hinges, fairings, cockpit inside edges, cable runs, antennas, lights. Family look: the Mastiff carrier and the URSA walker (`art/xo_big_machines/apc/renders/mastiff_sheet.png`): faceted plates, bolted covers, big calm shapes first.
**Attached:** three-quarter view, from above, underside, rear.
**You may write only** `art/xo_slice7_air/merlin/src/build.py` and anything under `art/xo_slice7_air/merlin/tmp/`. Read `art/xo_slice7_air/common/kit.py` and `parts.py` for the tools, never change them. Other planes are worked on at the same time: leave their folders alone. The body comes from `art/xo_slice7_air/lancer/src/build.py`: read it, do not change it.
**Look:** `sh art/xo_slice7_air/common/bl.sh merlin q,top,qb,under 700` (Git Bash, about half a minute) -> `art/xo_slice7_air/merlin/tmp/clay/*.png`. Copy the present pictures to `art/xo_slice7_air/merlin/tmp/before/` first and compare. Stay below 45,000 triangles (printed as TRIS).

**Rules:** no real or film logos, names or insignia; no downloaded or generated pictures; the marking function stays as it is unless a marking is cut or covered. Never touch the game install, `reference/`, `mods/`, `unity/`, `tools/` or `docs/`. Never start Unity or the game. Never stop programs you did not start.

**Task**
1. Rank the weaknesses, broken parts first, then what looks plain or toy-like from above.
2. Improve the script (deterministic), render, compare with "before", fix regressions; at most four rounds. Drop a change that looks worse.
3. Final message, at most 100 words: critique, what you changed, what is left. Write no report files.

If Blender's temp files are blocked, set TEMP and TMP to `art/xo_slice7_air/merlin/tmp`.
