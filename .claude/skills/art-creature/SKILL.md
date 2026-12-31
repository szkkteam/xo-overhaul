---
name: art-creature
description: End-to-end playbook for a new enemy/creature look — reference gathering → Codex gpt-6.3-astra model on a vanilla X2 skeleton's proportions → mandatory Codex review pass → skin to the vanilla skeleton → vanilla animation clips → GIFs for the user. Use for any new alien, unit or creature body (Wave B enemies). Proven on the Harridan (2026-12-21, user: "AAA quality… masterpiece").
---

# New creature (look model → animated preview)

Worked example, all files kept: `art/xo_enemies/harridan/`. Each step links to the playbook that holds the detail; this file is the order and the decisions.

| Step | Who | Time (Harridan) | Output |
|---|---|---|---|
| 1 References | main thread + `general-purpose` (browser) | ~15 min | `art/_reference/<creature>/` |
| 2 Skeleton + quality ref | main thread (cheap greps) | ~5 min | chosen vanilla rig + extracted OBJs |
| 3–5 Model + review pass + sheets | `art-engineer` → Codex | ~35 min | `.blend/.fbx/.json`, renders, comparison sheet |
| 6 Rig + animate + GIFs | `art-engineer` | ~30 min | `rig/`, `*_rigged.blend`, `renders/anim/*.gif` |

## 1. References (base design)
- X1 aliens: the Xenonauts Fandom wiki page `xenonauts.fandom.com/wiki/<Name>` has battlefield sprites per rank (120×120), autopsy and analysis pictures (≈1000–1300 px). Our X-Division clones hold **data only, no sprites** (and 1.00 is incomplete). Also read the autopsy text: height, build, gear, lore.
- **Downloading needs the user's OK:** list file names, source host and sizes first (get sizes with in-page `fetch(url,{method:'HEAD'})`).
- `static.wikia.nocookie.net` returns a **Cloudflare challenge to curl**. Don't work around it. Small files (≤5 KB) can come through the in-page fetch → base64 → Write route. **Large files can't:** relaying more than ~30k chars of base64 through a model corrupts them. Instead trigger a blob download from the page; the **user answers the save dialog** (ask them to save to Downloads, or give them the links). Then copy the files in and check them with Pillow. "jpg/png" on Fandom are often WEBP, so use the real extension.
- Make PNG copies plus a ×3 nearest-neighbour sprite sheet, and send the user the sprites and autopsy picture before modelling (they may never have seen the alien).

## 2. Vanilla skeleton and quality reference
- Skeleton table: `docs/overhaul-mechanics.md` → "Skeletons / rigs" and "Leg layouts". Humanoid → **Psyon officer rig** (3ds Max Biped `Bip001`, modular armour: body, helmet, chest armour, back, arms, legs, thighs). There is **no four-legged skeleton**, so drop or redesign quadrupeds (user decision: robot hound dropped).
- Extract the quality reference: `tools/art/unity_extract.py prefab "actor/combatant/<family>/default/<variant>\^default\^default.prefab"` (tris per piece, bones, textures), then `... mesh "^(<piece names>)$"` → `reference/assets/mesh/*.obj`.
- Psyon budget: about 20k tris over 7 pieces, 2048² DXT1 colour maps.

## 3. Codex model (gpt-6.3-astra)
- Brief template: `art/_briefs/codex_model_creature.example.md`. It contains the prep, sections and known limits. Give Codex: the reference images and their reading, the lore facts, the vanilla OBJs plus a rendered X2 reference sheet, the joint positions (`src/psyon_joints.py` → `ref/psyon_joints.json`), the modular split matching the vanilla family, the tri budget, one 2048² colour + AO map, and the X2 paint style (painterly-realistic worn hard-surface).
- Build on the vanilla joints scaled to the creature's height (Harridan: Psyon ×1.30 = 1.70 m), so step 6 needs no new bones.

## 4. RULE: Codex review pass (user rule)
Feed v1 back once with `art/_briefs/codex_review_pass.md`, against the references and the vanilla sheet. Keep the v1 renders: the before/after sheet goes to the user.

## 5. Sheets for the user
`renders/<c>_vs_reference.png` (sprites ×3, autopsy and analysis on the left; final 3/4 front, back and matte renders on the right, all labelled) and `renders/<c>_review_before_after.png`. Look at them yourself first, and give the user an honest verdict (what works, what doesn't).

## 6. Animate on the vanilla skeleton
Detail: `blender-game-model` §9 (Unity `X2AnimDump` batchmode dump, since UnityPy can't decode the clips → Blender armature from the Unity rest pose → heat weights for the suit, rigid for armour → chained vanilla clips → Eevee → `make_gifs.py`). Reusable code: `art/xo_enemies/harridan/rig/`.
- Clip set: idle, run, fire (startshoot/aim/shoot×3), crouch-fire, hit, death, grenade, plus an idle turntable. Use 640 px, 20 fps, under 8 MB each, plus one contact sheet. A vanilla weapon prop is for the preview only.
- Known artifacts to check and report: soles dip a few cm (vanilla does too); a back-fall death sinks back-mounted gear into the floor (pick or author a forward death); the donor's stance (Psyon hunched) hides an upright design; jet/fly clips sit on a different Psyon rig.
- The Psyon officer clips are **Humanoid**, so a taller custom skeleton could still use them (Unity retargeting) if the proportions must change.

## 7. Into the game — TEST route (built 2026-12-21, Harridan; [V] static, in-game check pending)
**User decision (2026-12-21):** the runtime mesh swap onto a vanilla combatant is **for tests only**. The shipping route is open (backlog #5): data-only appearance parts if the game supports them, otherwise a full bundled prefab.

Worked example: `art/xo_enemies/harridan/ingame/` (NOTES + the C# of the old test mod). Steps, all scripted:
1. **Skinned FBX** from the rigged blend (armature in REST, deform bones only, no anim, prop meshes excluded): `blender --background <rigged.blend> --python art/xo_enemies/harridan/rig/export_skin_fbx.py -- <out.fbx>`. Copy it and the colour/AO PNGs into the kit under `Assets/Assets/xenonauts/{model,texture}/groundcombat/actor/combatant/<family>/xo_<name>…`.
2. **Skin prefab** with `X2SkinFactory` (`unity-cli`; args in the script header). It loads the vanilla prefab from the game bundles, copies its `Skeleton` (names + default TRS, which is the bind pose: checked to 2e-6), and rebinds every FBX mesh **by bone name** with bindpose = `bone.worldToLocal` (mesh in prefab-root space). So Blender bone orientations don't matter. `-x2Scale 1.30` divides the geometry, because the actor root is scaled at runtime. Gate: `missing` bones = 0, L/R mismatches none. Bones in the FBX with no weight (for example `dummy_rifle`) are ignored.
3. **Bundle** (`X2BundleBuilder -x2Include "<skin>.prefab$"`), then the **static check** `X2SkinCheck`. It loads the mod bundle next to the game bundles, rebinds onto a live vanilla instance by name, samples vanilla clips, and skins explicitly. A rigid part must stay constant in its bone space in every clip. Don't use `BakeMesh` under a scaled parent: it gave false drift.
4. **Code** (`HarridanSkin.cs`): postfix `PrototypeGameObjectSystem.ProduceGameObjectAndHandlePooling` → next frame, if the entity is ours, run `Instantiate(skin, actorRoot)` and remap the bones by name to the live `Skeleton`. Set `forceRenderingOff` on the vanilla SMRs: `VisibilityBehaviour.Show/Hide` only toggles `enabled`, so disabling them doesn't stick. Add ours to the protected `activeRenderers` so fog of war hides them. A LateUpdate component holds root scale ×1.30 (the game's `Transformation` resets scale to 1) and counter-scales `WeaponDataBehaviour` children of the palms.
5. **Actor + spawn** (`HarridanCommands.cs`): a GC template `actor/combatant/<family>/default/<rank>/<name>.json` with Parent = vanilla default. `CombatantTemplateKey` = species/group/rank/**strategy Name**, so naming the produced strategy combatant `<name>` selects it (falls back to `default`). Then re-run `ReinforcementsSystem.SpawnCombatant` with your own `SpawnRegionAllotment` (options = free tiles next to the soldier, region = nearest alien spawn region for AI). Passive = postfix `GCAISystem.GetUnits` (filter) + `OverwatchSystem.SelectOverwatchReaction` (None). Walk on demand = `MoveToActParameters(freeMove: true)`.
Still [?] until the user checks in game: rendering, the bundle path resolve, scale holding during moves, the weapon size, fog-of-war hiding, and the death pose. Upgrade these to [G] here and in `docs/art-pipeline.md`.
