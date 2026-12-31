# XW-7 URSA, giant walker

Our own design. Art only: nothing is in `mods/`.

## Size
- 3 x a soldier: 3.75 units (1 unit = 1 tile). Footprint 3 x 3; width with weapons 2.85, cannon tip 0.3 ahead of the square.
- Triangles: about 21.6k. 28 bones, one mesh per bone in the FBX (27 renderers), one material, one 2048 texture set.

## Files
- `export/ursa.fbx` (armature, meshes, muzzle empties, 6 takes `ursa|<clip>`), `export/ursa.blend` (with UVs and actions).
- `textures/ursa_basecolor.png`, `_emissive`, `_metallic` (R metal, A smoothness), `_ao`. Palette: `../PALETTE.txt`.
- `renders/ursa_unity.png` (the FBX in Unity Standard, beside the vanilla soldier and M.A.R.S.; judge colour here).
- `renders/ursa_sheet.png`, `renders/ursa_{walk,fire,stomp,death,turn}.gif` (Blender Eevee; flashes, smoke, dust and
  projectiles in the GIFs are preview only, not part of the model).
- `approved_v1/`: the state the user approved (never overwrite).

## Bones
root > hips (hull) > torso (turret yaw) > arm_R > barrel (recoil); arm_L > rotary (spin); chin_gun; box_R/L > lid_R/L;
mast; whip. Legs: hips > thigh > shin > tarsus > foot > toe, plus ram (on thigh) and rod (on shin), the hydraulic behind
the knee. Barrel pitch = arm_R / arm_L.
Empties: muzzle_cannon (barrel), muzzle_rotary (rotary), muzzle_chin (chin_gun), muzzle_missile_R/L (box_R/L).

## Clips (20 fps, all in place, no root motion)
| clip | s | use |
|---|---|---|
| idle | 4.0 | loop |
| walk | 1.6 | loop; **2 units per cycle, one step = one tile, 1.25 units/s** |
| turn_left | 3.2 | stepping for a 90 degree left turn; the game turns the root (yaw eases 0 to 90 over the clip). No right turn yet |
| fire_all | 5.4 | cannon at 1.1 s and 3.9 s, rotary 1.6-3.5 s, missiles 2.3-3.2 s; torso turns 24 degrees right |
| stomp | 3.0 | right foot, impact at 1.55 s |
| death | 4.0 | ends collapsed, hold the last frame |

## What a game prefab still needs
- Puppet under a hidden vanilla M.A.R.S.: own Animator with a controller for these clips, root at the ground centre.
- Material: Standard, metallic-smoothness map, emission; turn emission off on death (the GIF flickers it, the clip cannot).
- Muzzle flashes, projectiles, smoke, dust and sounds from the game; no colliders are in the model.
- Separate fire clips per weapon if the game fires them one at a time (`anim.py` makes that a few lines).
- Torso yaw / arm pitch toward targets by code (bones `torso`, `arm_R`, `arm_L`); leave them out of the clip then.
- A look at it in the game: walk speed against the M.A.R.S. step, fog of war and outline on the added renderers.

## Rebuild
    blender -b --factory-startup --python src/mech.py        # model.py (shapes), anim.py (clips)
    blender -b export/ursa.blend --python src/prep.py        # UV atlas, ambient occlusion
    python src/paint.py                                      # textures
    blender -b export/ursa.blend --python src/export.py      # FBX
    blender -b export/ursa.blend --python src/render.py -- sheet|walk|fire|stomp|death|turn
    python src/gifs.py sheet walk fire stomp death turn
    X2B=<game bundles> sh src/unity.sh                       # Unity import and colour check
