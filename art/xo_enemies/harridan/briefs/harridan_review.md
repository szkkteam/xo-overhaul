# Codex review pass: Harridan v1 → v2 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`, and the original brief `art/xo_enemies/harridan/briefs/harridan_model.md` (all its constraints still apply: joints, module and material names, budget 15–20k tris, one 2048² atlas, fixed cameras, write scope).

Model under review: **Harridan v1** (X1 alien, look model for the X2 Psyon rig)
- Script: `art/xo_enemies/harridan/src/harridan_v1.py` → `harridan_v1.{blend,fbx,json}`, `textures/harridan_v1_{color,ao}.png`
- Current renders (attached, in order): 1 `renders/harridan_v1_views.png`, 2 `renders/harridan_v1_turntable.png`, 3 `renders/v1/harridan_fit_front.png`
- Vanilla quality reference (attached): 4 `ref/psyon_x2_reference_sheet.png`, 5 `ref/psyon_textures_2048_preview.png`; meshes in `reference/assets/mesh/Py*on*.obj` (read-only)
- Design references (attached): 6 `art/_reference/harridan/Analysis_harridan.png`, 7 `art/_reference/harridan/_sprites_x3.png`, 8 `art/_reference/harridan/Harridanautopsy.png`

## Art director notes on v1 (add your own; rank all by impact)
- The silhouette and design read are right: egg helmet, 4-lens diamond, rebreather, white shell, V rods, blue suit, white boots. Keep them.
- **Toy / mannequin body.** In the matte views the limbs are separate tube segments with hard breaks and gaps at the elbows and knees, like an action figure. The pelvis and buttocks are a featureless blob. Vanilla X2 (the Psyon) has continuous, anatomical forms: thin alien thighs and calves with a knee bulge, tendons at the wrists, a narrow ribcage taper. Make the jumpsuit one continuous, organic skin over a slender alien body, with soft cloth folds at the joints and seam panels, not rings.
- **Texture is clean CG.** The whites read as flat light grey, and there is little wear. X2 (see the Psyon atlas) is painted: stronger baked AO in creases, bright edge highlights on armour edges, darker panel lines, scratches and chips, grime gradients toward the feet, and cloth texture and seams on the suit. Push the whites brighter (#eceef0) with cool-grey occlusion so they read **white** like the sprites, not grey.
- **Boots** read as sneakers (flat thick soles, rounded toe). Make slender armoured boots with a tapered, slightly pointed toe, a thin sole, a white shin plate and a dark top band (autopsy and sprites).
- **Chest shell** is a plain bucket and the pauldrons are oversized and robot-like. Follow the analysis picture: a sculpted chest with a sternum ridge, a lower edge that curves over the abdomen, pauldrons as smooth eggs that hug the shoulder, with a cyan seam line down the centre and over the pauldrons, and a dark collar ring under the helmet.
- **Lens cluster** is small for the sprite read. Make the lenses about 20–25 % bigger and slightly more proud of the surface, keep the brass rims, and add a painted specular highlight on each.
- **Rods**: thicken the base slightly (taper about 4.5 → 2 cm), add 2 segment joints, and keep the cyan tips.
- **Gloves** are fine. Wrist guards can be slimmer.

## Steps
1. **Look** at the attached renders and write a critique against vanilla X2 and the design refs: silhouette, proportions, roughness (faceting, boxiness), missing details, part overlaps and interior faces, readability at tactical zoom. Rank the fixes by impact.
2. **Improve once**: implement the top fixes in `art/xo_enemies/harridan/src/harridan_v2.py` (a new file; keep v1 untouched). Build headless with Blender 5.3 and write the **final** outputs:
   - `harridan.blend`, `harridan.fbx`, `harridan.json` (same fields as v1, plus `"version": 2` and a `review_changes` list);
   - `textures/harridan_color.png`, `textures/harridan_ao.png`.
   Re-render with `_char_render` into `renders/v2/` (stem `harridan`, matte and textured, all 6 views, turntable n=8, center_z=1.0, ortho=2.4, the same as v1), plus `renders/v2/harridan_fit_{front,side}.png`. Look again, and fix anything obviously broken before you finish.
3. Sheets (run with normal Python):
   - `python art/xo_enemies/harridan/src/make_sheets.py grid art/xo_enemies/harridan/renders/harridan_v2_views.png --cols 6 --cell 320 --title "Harridan v2 (after review)" <12 view PNGs, textured row then matte row>`
   - `python art/xo_enemies/harridan/src/make_sheets.py grid art/xo_enemies/harridan/renders/harridan_v2_turntable.png --cols 8 --cell 240 --title "Harridan v2 turntable" <8 tt PNGs>`
   - `python art/xo_enemies/harridan/src/make_sheets.py beforeafter art/xo_enemies/harridan/renders/harridan_review_before_after.png --cell 300 --before <v1 textured front, 34front, side, back, 34back + v1 matte 34front> --after <the same 6 from v2>`
   - Write `art/xo_enemies/harridan/review_harridan.md`: the ranked critique, what was fixed, tris before and after, and what is left.

Write only to `art/xo_enemies/harridan/`. Do not edit `tools/`, `ref/`, `_char_render.py`, `make_sheets.py`, `psyon_*.py` or anything from v1. If Blender's temp files are blocked, set TEMP/TMP to `art/xo_enemies/harridan/tmp`.
Final message ≤150 words: the critique (top 5), the fixes made, the tri count before and after, and the paths.
