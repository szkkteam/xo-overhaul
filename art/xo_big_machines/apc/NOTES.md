# XC-12 Mastiff, troop carrier

Our own design in the family of the mech URSA (`../PALETTE.txt`). Nothing is installed in a mod yet.

| | |
|---|---|
| Size | 3.8 long with ram and tow hooks, 2.1 wide; hull roof 1.07, turret 1.39, sight 1.53, aerials 1.95 (1 unit = 1 tile, soldier 1.25) |
| Footprint | 3 x 3 tiles, root on the ground in the middle; stands out 0.45 in front and 0.33 behind |
| Mesh | one skinned mesh, 20,105 triangles, one material, 15 bones, every vertex on exactly one bone (rigid) |
| Textures | 2048: `textures/mastiff_{basecolor,emissive,metallic,ao}.png` (metallic: RGB metallic, alpha smoothness) |
| Files | `export/mastiff.fbx` (mesh, bones, clips), `export/mastiff.json` (clips, pivots, points in Unity coordinates), `mastiff_rig.blend`, `apc.blend` |
| Approved shape | `approved_v1/` (write-protected copy, never change it) |

## Bones (Unity axes, X right, Y up, Z front, scale 1)
`root` > `hull` > `turret` (turn Y) > `mount` (elevate X, negative = up) > `gun` (recoil along Z) and `mg` (spin Z).
`hull` > `ramp`, `rear_hatch` (both turn X), `side_door` (slides back). `root` > `steer_FL/FR` (turn Y) > `wheel_FL/FR` (roll X); `root` > `wheel_RL/RR`.
Checked with `src/turn_check.py`: the turret turns all the way round with the gun level or raised (up to 12 degrees tested). Lowered by 2 degrees or more it touches roof parts towards the rear. **With the rear hatch open the gun must not point backwards** (it hits the hatch between 144 and 216 degrees).

Points: `muzzle_main` (on gun), `muzzle_mg` (on mount), `seat_1..6`, `seat_driver`, `exit_rear_1/2`, `exit_side`; Z = where the soldier looks. Seats are at the height and place for the seated pose in `src/unity/CheckApc.cs` (flag `sit`): the feet of the figure 0.207 below the ground, 0.37 from the middle.

## Clips (30 per second, in place)
| Clip | Seconds | |
|---|---|---|
| idle | 2.0 loop | engine shake |
| drive | 1.0 loop | one turn of the wheels = 2.533 units; playback speed = walking speed / 2.533 |
| drive_stop | 1.4 | starts at the speed of `drive`, rolls another 1.267 units |
| turn_left, turn_right | 1.0 loop | drive with the front wheels turned |
| turret_sweep | 4.0 | 70 degrees left, right, back |
| mg_burst | 1.8 | fires from 0.33 to 1.33 s |
| main_gun | 1.6 | shot at 0.13 s, barrel 0.16 back, hull rocks |
| ramp_open, ramp_close | 1.33 | hatch and ramp |
| door_open, door_close | 0.8 | side door |
| destroyed | 2.0 | stays on the last frame |

An open ramp or door is only in its own clip: idle and drive close it. The game needs a second Animator layer (mask `ramp`, `rear_hatch`, `side_door`), and one for `turret`, `mount`, `gun`, `mg`, if it shall drive or aim with the ramp open.

## What a game prefab still needs
- Prefab from the FBX in `unity/X2ModKit` (Standard shader, four maps, emission on), Animator with the clips above, hung as a puppet below a hidden vanilla M.A.R.S.; own thread that sends speed, turret angle and shots to it.
- Whether the game accepts a 3 x 3 unit is not tested. Soldiers cannot stand upright inside (hull 1.07): boarding must hide or seat them.
- Muzzle flash, smoke, tracers and the soldiers of the films are only film props. Wreck, selection ring, icon and sounds are not made.
- In the films soldiers are vanilla figures for scale; never ship them.

## Rebuild
`sh src/bl.sh atlas.py` (model, UVs, occlusion, 6 min) > `python src/paint.py` (2 min) > `sh src/bl.sh hole_check.py` (no stray faces in the cabin) > `sh src/bl.sh rig.py` (bones, clips, FBX) > `X2B=<game bundles> sh src/check.sh` (Unity) > `sh src/bl.sh final_shots.py`, `python src/final_sheet.py` > `sh src/bl.sh film.py fire|ramp`, `python src/film_gif.py fire|ramp`.
After `atlas.py` always run `paint.py` and `rig.py`: the UVs move.
