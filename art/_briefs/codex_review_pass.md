# Codex review pass (template; rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Model under review: {MODEL_NAME}
- Spec / script: {SPEC_OR_SCRIPT}
- Current renders (attached): {OUR_RENDERS}
- Vanilla quality reference (attached): {VANILLA_RENDERS}; meshes in `reference/assets/mesh/` (read-only)

1. **Look** at the attached renders and write a critique against vanilla Xenonauts 2: silhouette, proportions, roughness (faceting, boxiness), missing details, part overlaps/interior faces, readability at icon size. Rank the fixes by impact.
2. **Improve once**: implement the top fixes into {OUTPUT_SPEC_OR_SCRIPT} (new file: keep the previous version), rebuild headless with Blender 5.3 (`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python ...`), re-render, and look again.
3. Write `{OUTPUT_DIR}/renders/{MODEL_SLUG}_before_after.png` (before above, after below; same camera and scale) and `{OUTPUT_DIR}/review_{MODEL_SLUG}.md` (critique, what was fixed, what is left).
Write only to: {WRITABLE}. If Blender's temp files are blocked, set TEMP/TMP to `{OUTPUT_DIR}/tmp`.
Final message ≤150 words: the critique (top 5), the fixes made, tri count before and after, and the paths.
