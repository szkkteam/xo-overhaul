# Art research notes (general practice) — checked against vanilla 2026-12-21

Source: researcher pass 2026-12-21 (general game-art practice). Measured vanilla numbers live in `docs/art-pipeline.md` ("Measured vanilla"); this file keeps the practice notes, each marked **[✔ confirmed]**, **[✘ contradicted → fact]** or **[?] unverified**.

## Budgets
- [✘] "hand-held weapon 400–1,200 tris, 256–512 px" → vanilla human rifles are **4.5k–6.5k tris**, ballistic 512² diffuse, laser/plasma **1024²** full PBR set. Vanilla is the ceiling; agent-made procedural guns at 0.3–2k tris are acceptable.
- [✘] "small robot 1.5–3k tris, 1024" → MARS ≈ **41.6k tris**, 4096² albedo + 2048² AO per part, no normal maps. Soldier ≈18k tris, 2048² D+N.
- [?] props, ground vehicles, aircraft — not measured yet (measure before the first such asset).
- [✔] 1 main material per object — plus the vanilla see-through-wall stencil material (`draw_increment_stencil`), which mod bundles cannot reference.
- [?] texel density figures — derive from the vanilla sizes above instead (rifle ≈1 m on 512–1024 px ≈ 500–1000 px/m incl. mirrored UVs).

## Scripted hard-surface modelling (Blender)
- [✔ practice, used in `proc_weapon.py`] silhouette first, exaggerate key parts, no booleans, bevel 1 segment + Weighted Normal (keep sharp, sharp-by-angle 30° — auto-smooth was removed in 4.1; `Mesh.set_sharp_from_angle` in 5.3), merge by distance 0.0001, triangulate before export.
- [✔] UV: smart project 66°, margin 0.02 (works headless in 5.3).
- [✔ Blender side] Cycles CPU bake headless works (`_game.bake_maps`: base colour from the colour attribute + AO, 512², ~3 s). Normal bake selected-to-active: [?] not yet scripted.
- [✔ Blender side / ? Unity side] FBX: `apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, axis_forward='-Z', axis_up='Y', use_mesh_modifiers=True, add_leaf_bones=False, use_triangles=True` — all accepted by Blender 5.3.1; Unity import orientation (expected muzzle +Z, rotation 0, scale 1) unverified until Unity is installed.
- [✘] "Held weapon: barrel along +X" → vanilla barrel is **Unity +Z** (Blender −Y), origin on the pistol grip, sockets `muzzle` (rot 180° Z) + `left_handler`; no `Grip_L`/`Eject`.
- [✘] Naming `wpn_/m_/t_<name>_albedo|_mso` → vanilla: `human_<name>.prefab`, `human_<family>_<name>.fbx`, `human_<name>_{basecolor,normal,metallic,ambientOcclusion,emissive}.png`. Vanilla naming wins for files that go into Unity; `wpn_*` is fine for source specs.

## Xenonauts 2 look
- [✔] grounded Cold-War military realism; readable silhouettes.
- [✘ partly] palette: ballistic is **dark gunmetal + black polymer** (not olive/khaki); laser **black with red bands, yellow/black hazard stripes, red glowing emitter**; plasma **off-white/light-grey panels over black, cyan glow**; alien **glossy red organic shell with cyan glow**. Armour icons: dark charcoal plates with thin coloured accent lines.
- [✔] materials: matte/satin, non-metallic in the PBR sense (metallic map R=0, smoothness ≤0.75), light scratches/edge wear in the albedo.
- [✘] icons "3/4 or side view, top-left light" → **pure side view, muzzle left**, flat top light, thin dark outline, faint dark halo; sizes on a 112 px cell grid. Spec: `art/STYLE.txt`.

Sources: https://store.steampowered.com/app/538030/ · https://en.wikipedia.org/wiki/Xenonauts_2 · https://www.gamespress.com/en-US/Xenonauts-2-1-0-release-date
