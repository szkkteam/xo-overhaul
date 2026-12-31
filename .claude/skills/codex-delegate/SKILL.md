---
name: codex-delegate
description: Offload art work to the Codex CLI (gpt-6.3-astra) via `codex exec` - generating or iterating icons/images, parallel art batches, parametric Blender scripts, or a second-opinion critique of renders. Use when art volume is high or a different model's take is wanted.
---

# codex-delegate

Details and flags: `docs/codex.md`. Codex reads `AGENTS.md` itself; keep briefs to task specifics.

1. Write a brief to `art/<mod>/briefs/<name>.md`: mod, exact item ids, output paths and sizes, style refs (`art/STYLE.txt`), acceptance checks, and "write only under art/<mod>/ and mods/<mod>/". Templates in `docs/codex.md`.
2. Run in background (Bash `run_in_background`), one job per brief/output folder for parallelism:
   `python tools/art/codex_art.py art/<mod>/briefs/<name>.md [-i ref.png ...] [--out art/<mod>/briefs/<name>.result.md]`
3. Wait for the completion notification (do not poll). Read the `.result.md`.
4. Verify the promised files exist and sizes are right (`python tools/art/icon.py info ...`); build a contact sheet (`icon.py sheet`) and look at it.
5. `python tools/x2.py validate <mod>`; hand renders to the art-reviewer agent for the gate.
6. Iterate with a new brief naming concrete fixes (or `codex exec resume --last`).

Never let Codex touch the game install, `reference/`, or other mods' folders. Critique-only runs: use read-only (`codex exec --sandbox read-only`).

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

