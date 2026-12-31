---
name: art-model
description: Playbook for tier-D art — a new 3D prop or hand-held weapon made by agents (parametric Blender script, or text/image-to-3D API + Blender cleanup), turned into a game prefab and shipped in an AssetBundle. Use only when reuse (A) or retexture (C) won't do.
---

# New model (tier D)

Creatures/enemies with a skeleton → use `art-creature` (end-to-end, proven on the Harridan).

Needs: Blender, Unity 2022.3.62f2; optional `MESHY_API_KEY`/`TRIPO_API_KEY`. First held weapon ever → `art-engineer` proves grip/orientation and updates this playbook.

1. `art-inspect` the vanilla peer (weapon of the same `ItemAnimationSetID`): mesh bounds (length in m), origin/grip, prefab structure, texture sizes, tri count.
2. **Make the mesh** (choose one):
   Follow `blender-game-model` (exact Blender path, conventions, budgets, verified commands). In short:
   - **Parametric (default, free, reproducible):** `art/<mod>/<name>.weapon.json` (+X muzzle, +Z up, origin on the pistol grip, real metres, sockets `muzzle`/`left_handler`) → `proc_weapon.py --spec … --out art/<mod>/export/<name>.fbx --bake 512 --render art/<mod>/renders/<name>.png`
   - **Generated:** 3D API (prompt from the item + `art/STYLE.txt`, or image-to-3D from the icon) → GLB in `art/<mod>/raw/` → `normalize.py --in … --out … --muzzle <axis> --length <peer length> --origin grip --max-tris 6000 --render …`
3. **Look at the render** (Read the PNG); iterate the spec/prompt until it reads well at game zoom. Keep tri count ≤ the peer's (vanilla rifles 4.5–6.5k).
4. **Into Unity** (`unity-cli`): copy the FBX and PNGs to `unity/X2ModKit/Assets/Assets/xenonauts/model|texture/groundcombat/item/weapon/human/<family>/…`. Rename the texture to `human_xo_<item>_basecolor.png`; never edit `art/<mod>/` from the kit. `X2PrefabFactory.FromArgs` builds the vanilla weapon structure (`model` ×0.66, `muzzle`, `left_handler`, game-script stubs) at `prefab/groundcombat/item/weapon/human_xo_<item>.prefab`. Check the bounds and socket line in the log. First held weapon: the Division Rifle; orientation was right with no fix [G].
5. Icon from the model: `tools/art/blender/icon_render.py` + `icon.py finish` (560×224 + 96×24 mask). See `docs/art-pipeline.md` → "A weapon bundle step by step".
6. `art-bundle` → wire `Prototype: GC-::-item/weapon/human_xo_<item>.prefab`, keep the peer's `ItemAnimationSetID` → validate → `art-reviewer` → deploy → user checks how soldiers hold it (rotate/offset in the spec and rebuild if wrong; record the fix in this playbook).

## RULE: Codex review pass on every generated model (user rule, 2026-12-21)
Every model that is generated (by Claude or Codex) gets **one more pass by Codex `gpt-6.3-astra`** before it is shown as done. Codex gets the model's renders, the vanilla reference renders and the spec/script; it looks at them, critiques the model against vanilla, then improves it once and re-renders. Template brief: `art/_briefs/codex_review_pass.md`; run `python tools/art/codex_art.py <brief> -i <our renders> -i <vanilla renders>`. Show the user the before/after comparison.

## Proven model brief (user-approved result, 2026-12-21)
The Division Rifle MK-1 brief got an enthusiastic "looks great" from the user, so it is the template for every new weapon model: `art/_briefs/codex_model_weapon.example.md`. Copy it and swap the item. Its key parts:
- a **quality target** (vanilla renders, meshes and measured numbers attached as `-i` images);
- a **design base** (X-Division data or sprite, the tech-line story, stats that drive the shapes such as clip size and calibre);
- a visual brief that says "same family as vanilla, but distinct at icon size";
- hard budgets;
- "look at your renders and iterate at least 3×";
- writable dirs limited to `art/<mod>/`.

After the model is done, the review-pass rule applies.

## Creature / character look model (2026-12-21)
Humanoid enemies use `art/_briefs/codex_model_creature.example.md` (worked example: Harridan on the vanilla Psyon `Bip001` rig, `art/xo_enemies/harridan/`). Prep the rig dump, the joint targets (vanilla joints × height ratio) and the fixed-camera reference renders **before** Codex runs.

## Weapon families and grip check (2026-12-22)
For several guns or marks at once follow `docs/art-pipeline.md` → "Several guns at once": hand guides and hand box before modelling, `stage.py` + `FromJobs` for the prefabs, posed check on a soldier before the bundle. Judge glow and bright steel in the posed Unity render: Codex's Blender renders hide washed-out emission.

## Shields and other off-hand props (2026-12-22)
Worked example `art/xo_enemies/brute/shield/`: measure the holder's body in palm space over all clips first, give Codex the fit checker plus a safe plane, then `X2ShieldFactory` (vanilla shield structure, optional damaged look). Facts: `docs/art-pipeline.md` → "Shields and switchable damaged looks". Check the built bundle again, not only the FBX.
