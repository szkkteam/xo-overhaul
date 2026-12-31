---
name: art-retexture
description: Playbook for tier-C art — a visual variant of an existing vanilla model (new colours/markings/wear for a droid, armour tier, weapon variant) built as new textures + material + prefab variant in an AssetBundle. Cheapest way to make new things look new.
---

# Retexture a vanilla model (tier C)

Needs: UnityPy, Unity 2022.3.62f2 (see `docs/art-pipeline.md` setup checklist). First retexture ever → hand to `art-engineer`; it proves the bundle path and updates this playbook.

1. `art-inspect`: dump the vanilla prefab (`unity_extract.py prefab`), export its textures (diffuse/normal/spec/AO) and mesh.
2. **New textures:** recolour/overlay the diffuse with Pillow (hue shift, palette map, decals/markings); keep normal/AO; same resolution. Save to `unity/X2ModKit/Assets/Assets/<packRoot>/texture/<screen>/<same subpath>/<new_name>/…`.
3. **Mesh:** the mesh comes from the exported OBJ/FBX of the vanilla model (`unity_extract.py mesh`) imported into the Unity project under `model/<screen>/…/<new_name>.fbx` — check scale/axes against the vanilla prefab dump.
4. **Prefab + material:** build with `X2PrefabFactory` (batchmode), replicating the vanilla prefab's hierarchy, layer, components and shader as dumped in step 1 (extend the factory if needed — that is the art-engineer's job the first time).
5. **Bundle:** `art-bundle` playbook → `mods/<mod>/assetbundle/windows/<mod>_assets`.
6. **Wire:** the template's `Prototype` (or actor prefab reference) → `GC-::-<subpath>/<new_name>.prefab`; validate; deploy; render/screenshot review; user checks in game.

## Soldier body textures only (`_xo_next` looks.json, no Unity)
Worked example: Fox, `art/xo_armour_fox/`. Loose albedo PNGs replace `_MainTex` of `xenonaut_tactical` / `xenonaut_combat`; faces and fingers are other materials, so skin is safe.
- Vanilla maps: albedo 4096 (ship 2048), alpha all 255; `_N` is DXT5nm (x in A, y in G).
- Do not find regions by eye in the atlas: `src/posmap.py` bakes the 3D bind-pose point of every texel, so cuffs, seams and markings are painted by body position and cross UV seams cleanly; colour classes (blue cloth, black gear, orange pads) do the rest.
- Position map: use the mesh from `unity_extract.py mesh` (symmetric bind pose, flip x), not one baked from the prefab. Some prefabs (Andron, Psyon) stand twisted with a gun in their hands, and mirrored marks then land in the wrong place.
- Blender bind-pose review: OBJ meshes of body, head, fingers, helmet share one model space; `src/review.py`.

- Material per vanilla body: `xenonaut_tactical`, `xenonaut_combat`, `xenonaut_warden`, `xenonaut_guardian` (body and helmet share it); jetpack is its own material `jetpack`. Warden/Guardian helmet and jetpack meshes are centred on the origin: place them at the prefab transform (offsets in `src/review2.py`). Read them from the prefab, do not assume model space (Combat helmet also sits +0.04).
- **Final colour check in Unity** (gamma space like the game), not only in Blender (linear, looks too dark): see "Bodies checked for slice 4" in `docs/art-pipeline.md`. Enemy and droid bodies: worked example `art/xo_slice5_units/`: `src/shots.py <unit>` is a Blender sheet whose colours are close to the game (do not use the slice 4 `render.py`, its faces are inside out), `src/run.sh` + `looks.py` + `sheet.py` the Unity check, `src/corpses.py` repaints the vanilla fallen pictures.
