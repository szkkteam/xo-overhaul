# Brief for Codex (gpt-6.3-astra): model the Division Rifle MK-1 in headless Blender

You are the 3D modeller. Build a game-ready model of the **Division Rifle MK-1** (Xenonauts 1 X-Division mod) at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and the skill `.agents/skills/blender-game-model/SKILL.md` first, and follow them.

## The two references
1. **Quality target: the Xenonauts 2 vanilla ballistic rifle.** The attached images are `art/_reference/renders/vanilla_ballistic_rifle_views.png` (views), `rifle_zoom.png` (detail), `vanilla_weapon_textures.png` (its texture) and `vanilla_icons.png` (inventory icons). The mesh is at `reference/assets/mesh/ballistic_rifle_obj.obj` (+ `ballistic_rifle_mag_obj.obj`), and the laser and plasma rifles are at `reference/assets/mesh/human_laser_rifle.obj` and `human_plasma_rifle.obj`. Measured facts:
   - The ballistic rifle is about 4,501 tris plus 200 for the magazine and 0.99 m long.
   - The barrel points along Unity +Z (Blender export handles axes per the skill). The origin is on the pistol grip, about 29% of the length from the butt.
   - It uses one 512² diffuse texture. Laser and plasma rifles are 5.6k/6.5k tris with 1024² maps.
   - Match this level of detail, the proportions and the chunky, readable shapes. These are what make it look like X2.
2. **The base design: X-Division's Division Rifle.** The original X1 art is a 2D sprite that is not available yet (the full mod archive is incomplete), so design from the data:
   - The Division line is X-Division's "ballistic upgrade" tech. Alien ballistic research leads to Division Technology, so these are human ballistic weapons rebuilt with **alien alloy** components.
   - The rifle: 40 damage, 3-round burst, a 24-round clip (heavier calibre than the vanilla rifle's 20), and a long effective range.
   - Mk-1 uses 1 alien alloy per unit. MK-2 and MK-3 add a ballistic core and alenium. Design the MK-1 so MK-2/3 can be variants later (swap or add parts).
   - Visual brief: clearly a *human* military rifle in the X2 ballistic family, so it reads at a glance next to the vanilla rifle. Make it heavier and more advanced: a thicker barrel shroud or heat sink made of alien-alloy plates, a larger box magazine (24 rounds of a bigger calibre), a reinforced receiver, an integrated optic, and a muzzle device. It should show a hint of alien tech without becoming a laser or plasma gun: alloy panels with a subtle different material tone, and no glowing parts on MK-1. Keep the silhouette distinct from the vanilla rifle at icon size.

## Deliverables (all inside `art/xo_weapons_division/`)
- `src/division_rifle_mk1.py`, a Blender 5.3 Python script (bmesh/modifiers, deterministic) that builds the model from scratch. You may *import* helpers from `tools/art/blender/` (for example `_game.py`, `_render.py`), but **do not edit anything under `tools/`**, because another agent is changing `proc_weapon.py` right now. If you need a helper, put it in `art/xo_weapons_division/src/`.
- `models/division_rifle_mk1.fbx` (Unity-ready per the skill: single mesh plus a separate magazine object as vanilla has, single material, triangulated, weighted normals, origin on the grip, metres) and `models/division_rifle_mk1.blend`.
- `textures/division_rifle_mk1_d.png`, a 512² diffuse with baked AO plus painted base colours and wear per STYLE.txt, on clean, non-overlapping UVs.
- `renders/division_rifle_mk1_views.png` (side, top, three-quarter) and `renders/compare_vanilla_vs_division.png`, with the vanilla ballistic rifle and yours at the same scale and camera.
- `models/division_rifle_mk1.json` with tri count, dimensions, object names, the muzzle and left-hand point positions, and the texture list.

## Budget and rules
- 3,000–5,000 tris for the rifle and ≤300 for the magazine. No n-gons, no interior or hidden faces, merged vertices. Cylinders ≥16 segments (≥20 for the optic). Bevel 1–2 segments on hard edges, with harden normals and weighted normals, so the surfaces read smooth, not faceted.
- **Look at your renders after every build** and compare them with the vanilla views. Iterate at least 3 times, fixing whatever looks rough, boxy, out of proportion or not like X2. Stop when it would sit naturally next to the vanilla rifle.

## How to run Blender (headless)
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python art/xo_weapons_division/src/division_rifle_mk1.py -- <args>`
If the sandbox blocks Blender's temp files, set `TEMP` and `TMP` to `art/xo_weapons_division/tmp` (create it) for the call. Write only inside `art/xo_weapons_division/`.

## Final message (≤200 words)
Tri counts, dimensions, the iterations you made and what each fixed, honest remaining gaps against vanilla, and the paths of every file you wrote.
