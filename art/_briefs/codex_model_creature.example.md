# Brief template for Codex (gpt-6.3-astra): a humanoid creature look model on a vanilla X2 skeleton

Worked example: `art/xo_enemies/harridan/briefs/harridan_model.md` (Harridan on the Psyon rig, 2026-12-21). Copy that file and swap the creature; this page lists what every creature brief must contain and the prep Claude does **before** running Codex.

## Prep (Claude, before the brief)
1. **Pick the vanilla rig** closest in shape and size (alien humanoid: Psyon `actor/combatant/psyon/default/psyon_armour_light_red^default^default.prefab`; human soldier ≈1.25 u). Dump it: `python tools/art/unity_extract.py prefab "<path regex>" > art/<mod>/<name>/ref/<rig>_prefab_dump.txt`. Note: the SkinnedMeshRenderers (tris, bones, root, material, textures) and `Variants` child offsets.
2. **Meshes and textures**: `unity_extract.py mesh "^<Name>$"` (OBJ → `reference/assets/mesh/`), `unity_extract.py textures "<asset path regex>"` (the regex matches **asset paths**, not names; `x2.py asset <word>` lists them).
3. **Assemble, measure, render** the vanilla peer with the Harridan scripts as a base (copy into `art/<mod>/<name>/src/`): `psyon_reference.py` (OBJ placement = `Variants` pos + child pos, Unity (x,y,z) → Blender (−x,−z,y); `--json`, `--renders`, `--scale s`, `--joints`), `psyon_joints.py` (dump → joint positions in Blender axes), `_char_render.py` (fixed cameras: front/34front/side/back/34back/tactical + turntable; matte + textured), `make_sheets.py` (grid / compare / beforeafter sheets).
4. **Verify the bind pose**: overlay the joints on the mesh (`--joints`). The vanilla prefab's default pose matched the bind pose for the Psyon [V].
5. **Target joints** = vanilla joints × s, where s = creature height / vanilla height (uniform, so the vanilla animations still fit at prefab scale s). Write `ref/<name>_target_joints.json`. Re-render the vanilla peer ×s in the creature's framing as a fit ghost.
6. **Design sources**: X1 sprites (×3 nearest-neighbour sheet), autopsy/analysis art, wiki lore. Sample the sprite colours (Pillow `Counter` over opaque pixels) for the palette, and check which sprite file is which colourway (Harridan: `Hsol` = teal, `Hwar`/`HarridanWarrior` = blue/purple).

## Brief sections (keep all of them)
- **Attached images in order**, each with one line on what to take from it (in-game look, design detail, quality target sheet, vanilla texture atlas preview, fit ghost front + side).
- **Skeleton / bind pose (hard constraint)**: the target joint JSON plus key joint coordinates inline; build on the joints (±3 cm); get proportion changes from volumes, not joints; record a "proportion delta" in the JSON. Deformation topology: ≥3 loops at elbows/knees/hips/shoulders, 2 at wrists/ankles/neck; rigid armour within one bone segment; a `rigid_bind` map (sub-part → bone); finger count vs vanilla finger bones.
- **Design per module**, named the same way as the vanilla split (Body / Helmet / ChestShell / ArmsArmor / LegsArmor / BackArmor, or whatever the peer has), with sizes in metres and hex colours.
- **Deliverables**: `src/<name>_v1.py` (deterministic, do not edit `tools/` or the fixed render/sheet helpers), exact object and material names, one shared 2048² atlas with an Image Texture node on Base Color (Workbench TEXTURE needs it), AO map, `.blend`, `.fbx` (`_game.export_fbx`, origin at the floor between the feet, no armature yet), `.json` (tris per module, dims, joint-fit, rigid_bind, delta), renders via `_char_render` into `renders/v1/` + view and turntable sheets + a fit check with the vanilla ghost.
- **Budget**: total tris ≈ vanilla peer (Psyon 20k, so 15–20k), per-module guide, ≥24 segments on hero curves, no n-gons or interior faces, weighted normals.
- **Iterate ≥3× while looking at the renders**; name what to check at tactical zoom (the sprite's read).
- **Headless Blender command**, TEMP/TMP fallback, and write only under `art/<mod>/<name>/`.
- **Final message** ≤200 words.

## After v1
The review-pass rule: `art/_briefs/codex_review_pass.md` filled in. Inputs: v1 sheets + the vanilla sheet + the design refs. Output `src/<name>_v2.py` → final `<name>.blend/.fbx/.json`, `renders/v2/`. Then Claude builds `renders/<name>_review_before_after.png` and `renders/<name>_vs_reference.png` with `make_sheets.py`.

## Known limits (Harridan, 2026-12-21)
- A Codex modelling job of this size runs about 1 h or more. Run it in the background.
- Workbench renders do not show glossy materials or emission. Paint lens highlights into the colour map.
