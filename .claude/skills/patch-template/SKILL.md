---
name: patch-template
description: Playbook for changing existing Xenonauts 2 content — stats, costs, durations, fire modes, flags — via .patch files (preferred) or $next-:- Parent overrides. Use for balance tweaks and behaviour changes on vanilla templates or parameters.
---

# Change existing content

Format reference: `docs/modding-format.md` (sections "Template files" and "JSON patches").

## 1. Find the exact target
- Locate with a `scout` (or directly if it's one lookup): `python tools/x2.py find <regex> --files`, then `python tools/x2.py show <relpath> --brief`.
- A stat may be **inherited**: if the component isn't in the file, walk the Parent chain (`show` the master) — patch the file where it should change (the item → only that item; the master → every child that doesn't override it).
- Items have a ground-combat and a strategy template; stats are on the ground-combat side, store/meta on the strategy side.
- Several items at once (all rifles, all alien armour)? Use one multi-target patch in `patches/` with a glob target — but check every matched file actually has the component (a selector that matches nothing is skipped with only a warning).

## 2. Choose the technique
| Situation | Use |
|---|---|
| change values / add / remove components on a file | `.patch` at the target's path (`.json` → `.patch`) |
| same edit on many files | `patches/<name>.patch` with `target` list or glob |
| rewriting most of a template | override at the same path with `"Parent":{"$content":"$next-:-<GC|ST>-::-<own path>","$t":"ar_Template"}`, listing only changed components |
| flag-list components (`SItemMeta`, other `$content` sets) | `add` / `remove` / `merge` ops — never plain `replace` |

## 3. Write the patch
```json
{
  "$version": 1,
  "target": "template/groundcombat/item/weapon/ballistic_rifle.json",
  "operations": [
    { "op": "test",    "path": "/_components/<Damage>/_val", "value": 34.0 },
    { "op": "replace", "path": "/_components/<Damage>/_val", "value": 42.0 }
  ]
}
```
- Put a `test` op with the current vanilla value before each `replace` you care about: if a game update changes the base value, the patch fails loudly instead of silently stacking.
- Selector names are the component `$t` exactly as shown by `show --brief` (case-sensitive).
- Nested arrays (e.g. fire modes in `GCAbilityDefinitions`) — check the element shape with `show` (full) first; select by `<id=…>` only if elements have an `id`; otherwise use the numeric index and note it in the README as fragile.

## 4. Validate, deploy, describe
- The PostToolUse hook runs validation; also run `python tools/x2.py validate <name>` yourself if you edited with a script.
- `python tools/x2.py deploy <name>`. README: before → after numbers for each changed stat.
- If this is the first `.patch` mod the user tests, ask them to confirm the effect in game, then retag the patch facts in `docs/modding-format.md` from [D] to [G].
