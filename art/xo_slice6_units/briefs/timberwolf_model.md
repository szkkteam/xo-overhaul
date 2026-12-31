# Codex (gpt-6.3-astra): bolt-on armour that turns a slim alien robot into our main battle mech (Timberwolf)

You are the 3D modeller. Read `AGENTS.md`. Write only inside `art/xo_slice6_units/`. Never touch mods/, reference/ or the game.

## Problem
Our player mech "Timberwolf" is the vanilla Andron body (attached: `painted_body.png`) with woodland paint. It reads as a slim
robot, not as a war machine. We bolt **rigid parts of our own** onto it: each part follows exactly one bone, no skinning, the
body stays, so every vanilla animation keeps working. Xenonauts 1 "X-Division" had heavy walkers (no pictures exist, only data):
think of a military mech-suit, MechWarrior / XCOM MEC, chunky and readable from a camera 45 degrees above at about 130 px height.

## Parts to make (all required)
- broad shoulder armour on both sides (labels containing `shoulder`), clearly wider than the body, flat enough on top and outside
  to carry a round unit emblem of about 0.11 m;
- a chest plate (label containing `chest`), with a flat front area for the number "TW-02" (about 0.15 x 0.045 m);
- thigh plates and shin plates, left and right;
- a back reactor with two or three exhausts that rise behind the shoulders and are visible from the front, with `glow` in the nozzles.
You may add small things (collar, knee cap, forearm guard, hip plate, a sensor) if the budget and the fit allow.

The silhouette must change at game distance: wider shoulders, deeper torso, heavier legs. Keep the head, hands and gun free.

## Interface (do not change these files)
- `armour/ref/rig.json`: the bones (name, parent, head position in armour space). `armour/ref/body.obj`: the body in bind pose,
  one group per dominant bone. ARMOUR SPACE = Blender coordinates, metres: X = the unit's right, Y = front, Z = up.
  The body is 1.40 tall here (the game shows it at 1.3 times).
- Your script: `armour/timberwolf.py` (Blender 5.3, bmesh, deterministic). Every object is one part named `<bone>__<label>`
  (double underscore), e.g. `L_upper_arm_ROLL_EX__shoulder`. Give every part non-overlapping UVs in ONE shared atlas for the
  whole set (0..1, a few px margin at 1024). Material names choose the paint: `armour` (camouflage), `trim` (dark steel),
  `stripe` (yellow-black hazard, use sparingly), `glow` (cyan light). Export with `armour/export.py` (see its docstring) to
  `armour/timberwolf.obj`. Triangles for the whole set: at most 6000. Closed, manifold parts, no hidden interior faces,
  bevelled edges (1 segment), no thin single-sided sheets.
- Which bone: armour on the thick part of a limb belongs to the `_ROLL_EX` bone that carries its vertices (`L_upper_arm_ROLL_EX`,
  `L_upper_leg_ROLL_EX`, `L_lower_leg_ROLL_EX`), torso parts to `upperChest_EX`/`chest_EX`/`spine_EX`/`hips_EX`. A shoulder pad
  can also go on `L_clavicle_EX` (moves less than the arm); test both.

## Run and check (this is the core of the job)
1. `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python art/xo_slice6_units/armour/timberwolf.py`
2. `python art/xo_slice6_units/src/rigfit.py timberwolf` - poses body, gun (aiming the big cannon) and your parts with the real
   bone matrices of the game clips and prints, per clip and part, how many points of the arms, hands, head, legs or gun sit inside
   a part and how deep (cm, body at size 1). Also the lowest armour point (death pose: parts must not sink far into the floor).
3. `python art/xo_slice6_units/src/rigfit.py timberwolf --preview` then
   `blender -b --factory-startup --python art/xo_slice6_units/armour/preview.py -- art/xo_slice6_units/renders/tw_clay.png bind idle aim walk1 death`
4. `python art/xo_slice6_units/src/paint_armour.py timberwolf` paints the set in the body's scheme (you do not need to edit it;
   you may, if a mark lands badly: emblem on `shoulder` parts, number on the `chest` part).
Look at the clay render after every build (`body_views.png` attached shows the bare body in the same views). The aim clip is the
hard one: the right elbow comes up high in front of the chest and the cannon sits at chest height; shape the chest plate and the
shoulders around that. Iterate at least 3 times. Target: no cut deeper than 3 cm for arms, hands and gun in idle, aim, shoot and
walk; where that costs too much of the mech's mass, keep the mass and say where it cuts.
If Blender temp files are blocked, set TEMP and TMP to `art/xo_slice6_units/tmp`. Do not run Unity.

## Final message (at most 150 words)
Parts and their bones, triangle count, the remaining cuts from rigfit, files written.
