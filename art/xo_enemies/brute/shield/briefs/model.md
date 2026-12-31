# Brief for Codex (gpt-6.3-astra): the Brute's energy shield, headless Blender

You are the 3D modeller. Build a game-ready alien shield for the **Shield-bearer**, a huge lizard brute (Xenonauts 2, top-down tactical game), at vanilla quality. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first.

## References (attached)
1. `ref/old_poses.png`: the Brute in game with the *human* riot shield (front, front-left, game camera). His armour is dark navy-blue segmented plate with rounded, slightly spiked, organic edges. His pistol is lacquer red with glowing cyan cells. The human shield looks wrong on him, and his forearm pokes through it.
2. `ref/plane_poses.png`: the approved size and placement (plain slab) rendered with `src/pose_render.py`. Body colours there are placeholders.
3. `alien_plasma_rifle.png`: the alien weapon family (red shells, cyan cells).

## Look
- Heavy **dark blue-black metal frame**, thick and segmented like his armour: a few big, bold, chamfered plates, a spiked or horned silhouette in small doses, clearly alien. **Not a riot shield**: no rivets, no vision slot, no rectangle, no human screws or stencils.
- The field inside the frame is **glowing cyan energy**: large cells or hex segments between dark ribs, brighter towards the cell centres or edges, with depth (cells sit recessed). Opaque geometry with an emission texture, no transparency.
- Small lacquer-red accents (emitter nodes, clamps) that tie it to the plasma guns.
- **Seen mostly from above and often edge-on or from behind.** Give the top rim a glowing strip or emitters, and give the back a real design: ribs, power core, the energy visible through the back too.
- It must read at 60 px height: one clear silhouette, 4-9 big cells, strong value contrast. Skip details under 2 cm.

## Hard constraints (measured, do not trade away)
Blender axes: **front face (towards the enemy) = -Y, up = +Z, metres, origin = the vanilla shield origin (0,0,0)**. "Plate" coordinates in the tools are x = -Xb, y = Zb, z = -Yb.
- Everything of the plate must be **in front of the safe plane**: Yb <= -(0.155 - 0.175*(Zb + 0.05)). Only the grip assembly may be behind it. Above Zb = 0.35 the rim may curve back up to 5 cm behind that plane if the checker still says 0.
- Outline about 0.84 m wide and 1.12 m high: Zb from -0.62 to +0.50 (small horns up to +0.56), Xb within +-0.43; widest at Zb 0.05..0.32; tapering to about 0.5 m at the bottom, because the lower corners would go into the floor. Total plate thickness <= 0.09 m.
- Object `grip`: a vertical bar, 2.4-3 cm thick, through (Xb -0.110, Yb 0.030, Zb from -0.09 to 0.06), where his left hand closes, joined to the plate by brackets above and below the hand (Zb >= 0.075 and Zb <= -0.13), so nothing crosses his fingers. The brackets run forward to the plate. Keep them away from the forearm, which comes in from the side of larger Yb and from Xb < 0; check with the renders.
- **Check:** `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_enemies/brute/shield/src/check_fit.py -- <fbx> "^shield_undamaged"` must print 0 body verts for all `key` clips on both bodies ("TOTAL key poses (.., 0, 0, n)"), and "arm verts in grip" (n) as near 0 as possible. Run it again for "^shield_damaged". The vault, climb and jump clips cannot be 0.
- Budget: `shield_undamaged` + `grip` 2,000-3,500 tris; `shield_damaged` <= 3,500. Triangulated, no n-gons, no hidden faces, bevels with weighted normals.

## Two states (the game can switch them)
Three objects in one FBX: `shield_undamaged`, `shield_damaged`, `grip` (shared). The damaged one has the same outline, size and place: about half of the cells dead, dark and cracked, the others dimmer and flickering in tone, one or two frame plates split, bent or with a bite missing, scorch marks. The difference must read at 60 px.

## Deliverables (all inside `art/xo_enemies/brute/shield/`)
- `src/brute_shield_v1.py`: deterministic Blender 5.3 script that builds everything. Import helpers from `tools/art/blender/` if useful, never edit them. Do not edit `src/check_fit.py`, `src/fitlib.py`, `src/pose_render.py` or `src/unity/`.
- `models/brute_shield_v1.fbx` and `.blend`. FBX settings as in `tools/art/blender/_game.py` `export_fbx` (-Z forward, Y up, FBX_SCALE_ALL, bake_space_transform), object transforms applied.
- Textures 1024x1024 PNG in `textures/`: `brute_shield_v1_basecolor`, `_emission` (black where nothing glows), `_metallic` (RGB metallic 0-0.4, **alpha = smoothness**), `_ao`; and the same four for the damaged state as `brute_shield_v1_damaged_*`. `grip` uses the undamaged set. Non-overlapping UVs, baked AO, edge wear, painted panel tone. The metal's basecolor must not be darker than about sRGB 38, or it goes black in game.
- `renders/brute_shield_v1_views.png`: front, back, three-quarter, top; both states, with textures and emission.
- `renders/brute_shield_v1_poses.png` and `_poses_damaged.png` by `src/pose_render.py` with `--tex` (Brute in idle, aim, cover, run).
- `models/brute_shield_v1.json`: tris per object, bounds, checker totals, texture list.

**Look at your renders after every build**, at full size and shrunk to 60 px, and iterate at least 3 times. Stop when it looks like something the aliens of this game would really carry.

Set `TEMP` and `TMP` to `art/xo_enemies/brute/shield/tmp` for Blender. Write only inside `art/xo_enemies/brute/shield/`. No Unity.

## Final message (max 200 words)
Tris, bounds, checker totals per state, what each iteration fixed, honest gaps, paths.
