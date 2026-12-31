# Big machines: experimental modelling (APC and giant mech)

> **User decision 2026-12-22:** both looks are approved ("incredible good", the mech walk "amazing"). If a unit can stand on
> several tiles in the game, exactly these two versions (Mastiff, URSA) go into the mod. If not, **keep the models and
> animations**; they may be useful for something else. Never delete or replace the approved shapes and the approved walk.
> Approved state: `apc/renders/clay_sheet.png`, `mech/renders/ursa_clay_sheet.png`, `mech/renders/ursa_walk_clay.gif`.

Goal: show the user what we can build. He wants to see how both look beside soldiers on the tile grid, moving. Whether the
game can handle them is checked separately (`docs/design/slice-6-handoff/scout-big-machines.md`). Nothing here goes into
`mods/` yet.

The film APC (*Aliens*, 1986) and the MechWarrior games are **inspiration for shape language, not a blueprint**. Our own
design, our own names, Xenonaut markings (orange X roundel as on the slice 6 tanks). No names, logos or markings of the
film or the games, no downloaded models or pictures. References exist only as the words below.

## CORRECTION OF SCALE (2026-12-22, wins over everything below)
- In the game a soldier is **1.25 units** tall and a tile is 1 x 1 unit. So 1 unit = about 1.45 real metres.
- Model in real metres if you like, but export and all tile-grid pictures at **game scale = metres x 0.69**.
- **Both machines get a 3 x 3 tile footprint** (3 x 3 units). Only a square works in the rules (it does not swing onto other tiles when turning). Up to about 0.3 units of overhang in front and behind is fine.
- APC: 5.2 x 2.8 x 2.1 m = 3.6 x 1.95 x 1.45 units: true size fits, so the shrunken 2 x 3 comparison is dropped.
- Mech: 4.5 m = 3.1 units tall, stance at most 2.8 units wide, weapons included. Outdoor machine (a storey is 1.5 units).
- In the game the model hangs as a "puppet" below a hidden vanilla M.A.R.S. with its own Animator and clips. So: clean root at the ground centre of the 3 x 3 square, no scripts, clips as separate actions, hull / turret yaw / barrel pitch as separate bones, muzzle empties. One tile of walking = one unit; note the walk clip's stride in units.

## Shared rules
- Scale: see the correction above. Z up, front as in `blender-game-model`.
- One owner per folder: APC in `apc/`, mech in `mech/`. Shared read-only: `art/xo_slice6_units/src/`, `art/xo_slice5_units/src/`.
- Way of working: skills `blender-game-model`, `codex-delegate`, `art-creature`. Pass 1 (Codex `gpt-6.3-astra` or own
  script), look at your own renders, then the **mandatory** `gpt-6.3-astra` look-and-improve pass, look again, fix, repeat
  until it holds up beside the vanilla M.A.R.S. A Codex refusal is not reworded and retried.
- Built as separate rigid parts with proper pivots, on a simple armature of its own. No skinned rubber.
- Must read from the high battle camera first, close up second: big clear masses, value contrast between hull, dark
  mechanics and guns; panel lines and wear as detail, not noise.
- Budget: 15k to 25k triangles, one 2048 texture set. Unity-ready FBX at the end.
- Colour is judged in Unity (gamma). One Unity process at a time in `unity/X2ModKit`: if another agent has it open, wait and
  do Blender work meanwhile; never kill it.
- Stop only processes you started. Quote file variables, end greps with `</dev/null`.

## APC, working name "Mastiff"
From the film vehicle (published figures: about 9.2 x 3.4 x 2.2 m, wheels 1.6 m, 12 passengers): a long, very low slab-sided
wedge; the flat nose slopes down to the ground between the front wheels; narrow armoured windscreen slit; four huge wheels
half sunk into the hull sides under angular arches; sliding side door between the wheels; low flat turret on a roof rail at
the back; hardly any ground clearance; dull green-grey, worn edges, lamps low in the nose.
Ours:
- 6 soldiers plus driver, so smaller: about 5 m long, 2.8 m wide, 2.1 m high = **3 x 3 tiles** at game scale. Check that six soldiers
  (vanilla mesh, seated or crouched size) really fit inside and show it in one cutaway picture.
- **One turret, one mount**: main gun and machine gun share a single armoured barrel shroud: big bore below, a rotary or
  twin machine gun above it, so it reads as ONE weapon with two muzzles. Turret turns 360 degrees, the mount elevates.
- Rear ramp AND one side door that open; a simple interior (benches, floor, lights), because the player will see inside.
- Parts: hull, 4 wheels (spin, front pair steers), turret (yaw), mount (pitch), MG cluster (spin), ramp, side door; empties
  for both muzzles, 6 seats and the exit points.
- Motion (GIF): 1) drives, stops, turret swings, machine gun burst, main gun shot with recoil; 2) ramp drops and six soldiers walk out.

## Mech, working name "Colossus Walker" (find a better one; the Colossus is already an armour)
Shape language of the MechWarrior family: no human outline. A forward-leaning, egg- or wedge-shaped torso with the cockpit
glass as a nose; reverse-jointed bird legs with big splayed feet; square missile boxes standing on the shoulders like ears;
arms that ARE guns, without hands; hip joint under a turning torso; everything heavy, bolted, vented.
Ours:
- **4.5 m tall** (2.5 x a soldier), stance about 2.6 m wide = **3 x 3 tiles**; add a size comparison at 2x, 2.5x and 3x.
- A silhouette of our own: do not rebuild any known mech. Cold-war Xenonaut engineering plus recovered alien power
  (glowing reactor vents at the back). One asymmetric feature, for example a large cannon on one arm and a rotary gun on the other.
- Loadout: right arm heavy cannon, left arm rotary machine gun, two missile boxes that open, small chin gun.
- Parts and pivots: feet with toes, shins, thighs, hip, torso (yaw), cockpit, both arms (pitch), missile boxes (lids), muzzle empties.
- Own armature and own animation: idle (weight shift), walk cycle with weight (no foot sliding, torso counter-sway, dust
  moment), turn on the spot, torso twist and fire (cannon recoil, rotary spin, missile salvo), stomp, power-down/death.
- Motion (GIF): walk past a soldier; aim and fire everything; stomp; death.

## Deliverables (each owner)
1. `renders/<name>_sheet.png`: front, side, back, three-quarter, battle camera, beside a soldier and a M.A.R.S. on a drawn tile grid.
2. The GIFs named above (at most 900 px wide, under 8 MB each).
3. FBX, textures and a short `NOTES.md`: size, tiles, triangles, bones, pivots, clips, what a game prefab still needs.
