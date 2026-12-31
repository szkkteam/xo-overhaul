---
name: art-inspect
description: Playbook for learning the vanilla reference before making any art — find the asset paths, extract textures/meshes, dump prefab structure, record sizes. First step of every art task (icons, retextures, models).
---

# Inspect vanilla art

1. **Find** the counterpart (send a `scout`): `python tools/x2.py asset "<regex>"` — e.g. `ui/item/weapon/ballistic_rifle`, `prefab/groundcombat/item/weapon/human_ballistic_rifle`, `texture/groundcombat/item/weapon/ballistic_rifle/`. Also read the template's refs: `python tools/x2.py show <template> --brief` (Portrait, Silhouette, Prototype, sounds).
2. **Extract** (needs UnityPy): `python tools/art/unity_extract.py textures "<regex>"` → `art/_reference/extracted/…png`; `… mesh "<name>"` → OBJ; `… prefab "<prefab path>"` → hierarchy/components/materials/shaders.
   Missing UnityPy → stop and ask the user (`python -m pip install UnityPy`).
3. **Record** in the mod's `art/<mod>/spec.json`: reference paths, icon pixel sizes (`python tools/art/icon.py info <png>`), mesh bounds, prefab structure summary. First time for a new asset *kind* → also add the structure to `docs/art-pipeline.md` (Facts) so nobody has to rediscover it.
4. Extracted files stay in `art/_reference/extracted/` or your `--out` folder under `art/` (git-ignored; the tool refuses `reference/`). Older extracts are in `reference/assets/`. Use them as reference or as the base of a retexture — never ship them unchanged.
