# Codex (gpt-6.3-astra): the mandatory look-and-improve pass on the XW-7 URSA walker

Read `art/xo_big_machines/BRIEF.md` (shared rules; the mech section; the scale correction at the top, except that the mech is
3 x a soldier = 3.75 units). Attached: `renders/ursa_clay_sheet_before_review.png`, clay renders (colour only separates
materials, paint comes later). The user has approved silhouette, legs and stance. You are the critic and then the modeller.

You may edit ONLY `art/xo_big_machines/mech/src/model.py` (geometry, joints' part shapes). Do not change bone names, the joint
positions, EMPTIES names, or the other scripts. Write nothing outside `art/xo_big_machines/mech/`. No Unity.

Run (repo root, Blender 5.3 at `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe`, set TEMP and TMP to
art/xo_big_machines/mech/tmp):
  blender -b --factory-startup --python art/xo_big_machines/mech/src/mech.py             (clips, triangle count)
  blender -b --factory-startup --python art/xo_big_machines/mech/src/shots.py -- sheet
  python art/xo_big_machines/mech/src/gif.py sheet                                       (renders/ursa_clay_sheet.png)

Judge it hard, like a player who has seen the best MechWarrior machines, and improve what is weakest. The art lead's points,
already addressed once, check that they really hold: the nose must look like a face staring at you (narrow armoured panes,
heavy brow, side panes); heavy thighs with kneecap plate and visible hydraulics, weight in the feet; missile boxes with a
clear hazard edge closed, a tube pattern when open, brackets that look strong; the two arms different at a glance from the
battle camera (long single cannon with big muzzle brake; short fat rotary gun with drum and belt). Besides: large forms first,
then a second level of detail that survives the battle camera (plate breaks, hatches, grilles, bolts, handholds, ladder),
no noise, no floating or intersecting-looking parts. Total width with weapons at most 3 units. Budget: at most 24000 triangles
(now about 19000). Check the planted-toe drift stays 0 and that nothing clips badly in the walk.

Final message at most 120 words: what you changed and why, triangle count.
