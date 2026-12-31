# Brief for Codex (gpt-6.3-astra): twin gun of the Gundrone, headless Blender

You are the 3D modeller. Build the **twin mass-driver gun that hangs under the chin of an alien combat drone** (Xenonauts 2, top-down tactical game), at vanilla quality. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.

## References (attached)
1. `gun/ref/placement_check.png`: the drone (`cyberdrone_heavy`), second row = approved size and placement with stand-in guns. The final drone is dark brown armour with deep red panels and a red glowing eye.
2. `gun/ref/alien_magnetic_lmg.png`: the alien magnetic weapon family it belongs to: smooth blue-grey shells, thin red glowing rail, small orange lamps.

## Look
- Two parallel, heavy, chunky barrels (magnetic accelerators: stacked coil shells, a glowing red slot between the rails, a fat muzzle block), joined by one **armoured yoke** that clamps to the drone's chin from below. It must look like factory-fitted armament, not two rifles glued on: no stocks, no grips, no triggers.
- Family colours: blue-grey gunmetal shells (sRGB about 95-125, not darker than 45 anywhere), dark brown yoke plates that match the drone, red glow in slots and around the muzzles, two small orange lamps.
- **Seen from above (camera 48 degrees down) at about 60 px per metre**: the two barrels must stand out in front of the hull as two clear, thick prongs with dark gaps between them. Exaggerate thickness, skip details under 1.5 cm. Interest on the *top* side of the barrels.

## Hard constraints
Blender axes: **muzzle = -Y, up = +Z, metres, origin (0,0,0) = the drone's gun bone (its eye)**. In this space:
- Barrel axes at X = +-0.13 to +-0.15, Z about -0.31; muzzle faces at Y = -0.36 to -0.42; barrels 0.09 to 0.12 m across; whole gun within |X| <= 0.24, Z from -0.46 to -0.20, Y from -0.42 to +0.16.
- Symmetric in X. The rear ends and the yoke sink into the hull (hidden contact is fine, visible gaps are not). Nothing may cover the eye (keep clear: |X| < 0.12, Z > -0.17, Y < 0).
- The drone body for fitting: `tmp/geo/drone_idle1.obj` and `tmp/shell/mesh/upper_heavy_mesh_u.obj` in **Unity body space** (Y up, Z front). Load them with `src/geo.py`; convert to gun space with Blender (X, Y, Z) = (-x, -(z - 0.485), y - 0.798). `src/shots.py` shows how the drone is assembled. `python art/xo_slice4_units/src/shots.py gundrone --out gun_vN` renders the whole drone with the newest `gun/models/twin_gun_v*.fbx`: use it to judge fit in every pose.
- One mesh object `twin_gun`, 2,500-4,000 tris, triangulated, no n-gons, bevels with weighted normals, no hidden faces, one material.

## Deliverables (inside `art/xo_slice4_units/gun/`)
- `src/twin_gun_v1.py`: deterministic Blender 5.3 script. Import helpers from `tools/art/blender/`, never edit them.
- `models/twin_gun_v1.fbx` and `.blend`; FBX settings as `export_fbx` in `tools/art/blender/_game.py` (-Z forward, Y up, FBX_SCALE_ALL, bake_space_transform), transforms applied.
- 1024x1024 PNG in `textures/`: `twin_gun_v1_basecolor`, `_emission` (black where nothing glows, saturated red, not clipped to white), `_metallic` (RGB metallic <= 0.2, alpha = smoothness <= 0.45), `_ao`. Non-overlapping UVs (mirrored halves may share), baked AO, edge wear, painted panel tone.
- `renders/twin_gun_v1_views.png`: front, side, top, three-quarter, plus on the drone from the battle camera.
- `models/twin_gun_v1.json`: tris, bounds, muzzle centre.

Look at your renders after every build, large and at 60 px per metre, and iterate at least 3 times. Blender: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python ...`. Set `TEMP` and `TMP` to `art/xo_slice4_units/gun/tmp`. Write only inside `art/xo_slice4_units/gun/` (shots.py also writes to `renders/` and `tmp/`). No Unity, nothing in `mods/`.

## Final message (max 150 words)
Tris, bounds, what each iteration fixed, honest gaps, paths.
