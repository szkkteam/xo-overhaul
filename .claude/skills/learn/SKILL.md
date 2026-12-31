---
name: learn
description: Self-improvement loop — after a failed task, a user correction, or a newly confirmed in-game fact, update the playbook/doc/validator that should have prevented it and log a lesson. Use whenever the UserPromptSubmit hook prints [learn-loop], after debug-mod, or when the user says /learn.
---

# Learn from a failure

Goal: the same mistake cannot happen twice. A lesson that only lives in `docs/lessons.md` is not enough — change the thing future sessions actually read or run.

1. **State it** in one line each: symptom (as the user saw it), root cause (verified, not guessed), fix applied.
2. **Pick the prevention layer** — the cheapest one that would have caught it, in this order:
   | Layer | When |
   |---|---|
   | `tools/x2.py` validator check | the mistake is detectable statically (path, field, shape, selector) — best: it runs on every edit via the hook |
   | `docs/modding-format.md` | a format fact was missing or wrong; retag `[?]`/`[D]` → `[G]` when the user confirmed it in game, or fix it |
   | the playbook skill (`.claude/skills/<name>/SKILL.md`) | a step was missing or in the wrong order |
   | an agent file (`.claude/agents/*.md`) | an agent's brief misled it |
   | `docs/workflows.md` router | the wrong workflow/model was chosen |
   | a new skill | a recurring kind of job with no playbook (≥2 occurrences) — create `.claude/skills/<new>/SKILL.md` and list it in `.claude/README.md` |
3. **Edit** that file — a concrete rule or check, not a vague reminder. Keep skills short: replace outdated text rather than appending.
4. **Log** at the top of `docs/lessons.md` (format is in that file), naming the file(s) changed.
5. Tell the user in one line what was learned and where it is now enforced.

Also run this after a *success* that confirmed an `[?]` fact in game — knowledge counts too.
