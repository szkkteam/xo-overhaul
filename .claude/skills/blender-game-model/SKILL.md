---
name: blender-game-model
description: How an agent creates an efficient Xenonauts-2-style game model in headless Blender 5.3 (parametric spec, bmesh script, or cleanup of an AI/vanilla mesh) — budgets, axis/origin, modelling rules, UV/bake, Unity FBX export, render-and-look loop, Codex briefs. Use for every tier-D mesh (with art-model) and whenever a mesh must be cleaned, measured or rendered.
---

# Game model in Blender (headless)

Blender: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"` (5.3.1, not on PATH). Always `--background --factory-startup`, repo root as cwd. Verified 2026-12-21 unless marked [?].

## 0. Measure the vanilla peer first
`python tools/art/unity_extract.py prefab "<prefab path regex>"` (tris, size, sockets, maps, shader) and `… mesh "^<mesh name>$"` → OBJ in `art/_reference/extracted/mesh/` (older ones: `reference/assets/mesh/`) (duplicates get `__N`; pick the one whose size matches the prefab dump). Facts + budgets: `docs/art-pipeline.md` → "Measured vanilla".

## 1. Conventions (from vanilla)
- Author in **real metres**; the prefab's `model` child scales 0.66. Rifle ≈ 0.8–1.0 m long, pistol ≈ 0.2–0.25 m.
- Spec coords: **+X muzzle, +Z up, origin on the pistol grip** (vanilla: top of grip, ~29 % of the length from the butt). Scripts rotate to Blender −Y = Unity **+Z**. Sockets: `muzzle` (barrel tip), `left_handler` (foregrip).
- Budget: vanilla rifles 4.5–6.5k tris = ceiling. Procedural 0.3–2k is fine. Textures: 512² (simple) / 1024² (hero). One material.
- Style: `art/STYLE.txt` (family palettes). Vanilla file names for Unity-side files (`human_<name>…`).

## 2. Pick the method
| Need | Method |
|---|---|
| gun/prop from boxes, cylinders, wedges | **parametric spec** → `proc_weapon.py` (default: reproducible, cheap to iterate) |
| curved/organic or many repeated parts | bmesh Python script under `art/<mod>/blender/<name>.py` that ends with `_game.game_ready` + `smart_uv` + `export_fbx` |
| AI 3D output (Meshy/Tripo GLB) or a vanilla mesh as a base | `normalize.py` |

## 3. Commands
```
B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$B" --background --factory-startup --python tools/art/blender/proc_weapon.py -- \
  --spec art/<mod>/<name>.weapon.json --out art/<mod>/export/<name>.fbx --bake 512 --render art/<mod>/renders/<name>.png
"$B" --background --factory-startup --python tools/art/blender/normalize.py -- \
  --in art/<mod>/raw/<name>.glb --out art/<mod>/export/<name>.fbx --muzzle y- --length 0.9 --origin grip --grip 0.29 --max-tris 6000 --render art/<mod>/renders/<name>.png
```
v2 part types (`extrude` side-profile polygon, `lathe` revolve profile, `loft` curved/tapered sections, per-part `array`/`mirror`/`bevel_seg`, top-level `sharp_angle`) are documented in the proc_weapon docstring; worked example `art/_briefs/weapon.example.json`. Fixed-framing renders for side-by-side: env `X2_RENDER_CENTER="0,-0.205,0.06" X2_RENDER_ORTHO=1.1`; vanilla OBJ needs `--muzzle z- --length 0.99 --origin keep`.
Spec format: docstring of `tools/art/blender/proc_weapon.py`; worked example `art/_briefs/weapon.example.json`. `--muzzle` uses `x+ x- y+ y- z+ z-` (vanilla OBJ imports as `y-`; never `-y` — argparse eats it). `--origin keep` = reference render without changes.
Outputs: FBX (1 mesh, material `m_<name>`, empties `muzzle`/`left_handler`), `<name>_basecolor.png` + `<name>_ao.png` (with `--bake`), renders `<name>.png` (iso), `_side`, `_top`; red sphere = origin (render only).

## 4. Modelling rules
Silhouette first (check `_side` and `_top` at thumbnail size); exaggerate barrel/mag/stock/scope 10–20 %; skip details < 2 cm; no booleans — overlap parts; bevel 1 segment on boxes (0.003–0.006 m); `game_ready` does merge-by-distance 0.0001 → smooth + sharp-by-angle 30° (`Mesh.set_sharp_from_angle`, auto-smooth is gone since 4.1) → Weighted Normal (keep sharp) → triangulate. Colours per part become colour attribute `Col` and are baked into one atlas (smart UV 66°, margin 0.02).

## 5. Optional normal bake [?] (not scripted yet)
High-poly copy (bevel 3 seg / subdiv) → Cycles CPU, 16–32 samples, bake NORMAL tangent, selected-to-active, cage extrusion ~0.02 m, margin 8 px, OpenGL Y+ → `<name>_normal.png`. Only for hero items; vanilla MARS has no normal maps at all.

## 6. Render-and-look loop
Read `renders/<name>_side.png` + iso. Compare with the vanilla render (`--origin keep` on the vanilla OBJ, e.g. `art/_reference/renders/vanilla_ballistic_rifle_views.png`) using `python tools/art/icon.py sheet out.png a.png b.png`. Check: muzzle left in side view, origin dot on the grip, length within ±10 % of the peer, reads at 128 px. Iterate the spec, not the FBX.

## 7. Delegating to Codex
Brief file `art/<mod>/briefs/<name>.md`: item, family (quote the STYLE.txt line), peer measurements (length, origin, sockets), spec path to write, the exact proc_weapon command above, "iterate until the side render reads as <X>; report tris/size; write only under art/<mod>/". Run `python tools/art/codex_art.py art/<mod>/briefs/<name>.md -i art/_reference/renders/vanilla_icons.png --out art/<mod>/briefs/<name>.result.md` (background for >2 min). Codex runs in a workspace-write sandbox: Blender must be callable from it [?] — if not, Codex writes the spec only and you run Blender.

## 8. Into Unity
FBX settings are fixed in `_game.export_fbx` (FBX_SCALE_ALL, −Z fwd/Y up, bake_space_transform, triangles, no leaf bones). Unity side: `unity-cli` + `art-model` step 4 (`X2PrefabFactory`, `-x2Tex <stem>` picks `_basecolor/_ao/_normal/_metallic`). Unity import orientation is verified [V] (2026-12-21, Division Rifle FBX): identity transforms, scale 1 = 1 m, muzzle at +Z, up at +Y, sockets come through as Transforms. No rotation fix is needed. Icon render from the FBX: `tools/art/blender/icon_render.py` (see `docs/art-pipeline.md` → "First bundle").

## 9. Animating on a vanilla skeleton (preview GIFs; verified 2026-12-21, Harridan on the Psyon officer rig)
Worked example and reusable code: `art/xo_enemies/harridan/rig/` (`harridan_rig.py`, `make_gifs.py`, `harridan.json` → `rig`). Facts: `docs/art-pipeline.md` → "Psyon animation clips".
1. **Dump the clips with Unity**, not UnityPy (UnityPy cannot decode the curves). Close the Editor GUI first. Command, `cwd` = repo root:
   `"$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2AnimDump.FromArgs -x2BundleDir "<x2.bundle_dir()>" -x2Bundles "generated_model_groundcombat_1;generated_prefab_groundcombat" -x2Rig <fbx asset path> -x2Clips "<fbx>;<fbx>" [-x2ClipRx …] -x2Prefab <prefab asset path> -x2Fps 30 -x2Out art/<mod>/<model>/rig/<rig>_anim.json -logFile unity/X2ModKit/Logs/anim_dump.log`
   - Asset paths are lowercase `assets/assets/xenonauts/…`.
   - Pick the fbx whose hierarchy matches the prefab Skeleton (compare `m_TOS` paths). The Psyon officer rig matches; the engineer rig doesn't.
   - The JSON holds the rest pose and per-frame local TRS of every transform (Unity space). Check `prefab_rest` == `rest`.
2. **Build the armature from the Unity rest pose** and scale only the translations.
   - Convert with Unity (x,y,z) → Blender (−x,−z,y), i.e. `M_b = C·M_u·C⁻¹`.
   - Edit bones point head → main child joint, because heat weights need real segments.
   - Absorb the edit-bone frame into a constant offset `O = Rest_b⁻¹·Edit`. Per frame set `matrix_basis = Edit⁻¹·Edit_parent·P_parent⁻¹·P` with `P = World_b(frame)·O`. Then deformation = Pose·Rest⁻¹ exactly as in Unity, with no depsgraph updates per bone.
3. **Weights.**
   - Soft suit: `parent_set(ARMATURE_AUTO)` with only trunk/limb bones deforming (no fingers or toes), then `vertex_group_limit_total(4)` + normalize. Unity uses 4 influences and linear blend skinning; don't preview with dual quaternions.
   - Hard armour: rigid, one bone per piece. Keep a piece→bone map while modelling (`rigid_bind`) and per-piece vertex groups.
   - Fingers: inverse-distance along the finger chain.
   - Boots: Foot, with the toe box ramped onto the toe that stays flat on the floor.
4. **Sequences:** chain vanilla clips with a 0.1 s crossfade (startshoot → aim hold → shoot ×3 → endshoot, etc.). Runs are in place, because there is no root motion.
5. **Render with Eevee** (`BLENDER_EEVEE` in 5.3, about 0.6 s per 640 px frame headless).
   - World: bright ambient, plus a dark backdrop via Light Path "Is Camera Ray".
   - Lights: key sun 2.1 W with a 14° angle for a soft shadow, rim 1.1, fill 0.45. Floor albedo 0.11. Standard view transform.
   - Camera: ortho 2.6 for a 2 m character, view `(.72,−.72,.30)`.
6. **Check with numbers, then eyes.** `-- analyze` gives per-mesh min Z (floor penetration), suit edge stretch percentiles and foot drift. Look at close-ups via `--frames/--ortho/--cz/--dir`, then at a strip of frames read back from each GIF.
7. **GIFs** (`make_gifs.py`): use 20 fps, because GIF delays are centiseconds and 24 fps is inexact. Use one shared palette per GIF and keep each under 8 MB (it auto-downscales). Also make one contact sheet.
   - Pillow merges identical hold frames into longer delays, so frame counts drop. That is expected.
8. **Props:** a vanilla weapon on `dummy_rifle`/`RightPalm` makes aim clips readable. Export it with UnityPy (OBJ x is negated) and keep it preview-only; never ship it.

## 10. Own machine with moving parts (vehicle, walker; verified in Unity 2026-12-22, Mastiff)
Copy `art/xo_big_machines/apc/src/`: `kit.py` (exact booleans, bevels), `build_*.py` (one object per moving part, pivot = object origin), `atlas.py` (buried faces, UVs, occlusion), `paint.py` (paint by 3D position), `rig.py` (bones, clips, FBX), `turn_check.py`, `film.py` (GIFs with the real clips), `unity/MastiffCheck.cs`. Facts and traps: `docs/art-pipeline.md`, "Own vehicle on its own rig". Clay sheet first, paint only after the shape is approved; then freeze the approved version in `approved_v1/` and compare each change with it.

## RULE: Codex review pass on every generated model (user rule, 2026-12-21)
Every model that is generated (by Claude or Codex) gets **one more pass by Codex `gpt-6.3-astra`** before it is shown as done. Codex gets the model's renders, the vanilla reference renders and the spec/script; it looks at them, critiques the model against vanilla, then improves it once and re-renders. Template brief: `art/_briefs/codex_review_pass.md`; run `python tools/art/codex_art.py <brief> -i <our renders> -i <vanilla renders>`. Show the user the before/after comparison.
