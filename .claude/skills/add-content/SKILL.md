---
name: add-content
description: Playbook for adding NEW Xenonauts 2 content — a weapon, ammo, armour, equipment, or research/engineering project — as new templates cloned from the closest vanilla peer. Use when the mod must add something that does not exist in vanilla.
---

# Add new content

Format reference: `docs/modding-format.md` ("Items come in pairs", "Research / unlocks", "Display text").

## 1. Plan (show the user before building — this is an M-size workflow)
- The closest vanilla peer (e.g. a new rifle → `ballistic_rifle`; new armour → a peer in `template/groundcombat/item/armour/`).
- Stats vs. 2–4 peers (a small table) and how the player gets it: research project → engineering/manufacture, or starting equipment.
- New internal name: lowercase, unique, prefixed to avoid collisions with future vanilla/other mods (e.g. `xm_marksman_rifle`).

## 2. Map the peer (send `scout`s in parallel)
- ground-combat template + its Parent master; strategy template; ammo template + `CompatibleAmmo`;
- research project that unlocks the peer (`find "item/weapon/<peer>.json" --in template/strategy/projects`);
- engineering/manufacture project, if any; other references (`find "<peer>"` across `reference/vanilla` — loadouts, xenopedia, RecoveredItems).

## 3. Build
- New files at the mirrored paths with the new name: `template/groundcombat/item/<kind>/<new>.json`, `template/strategy/item/<kind>/<new>.json` (+ ammo pair if it needs new ammo).
- Each new template: `Parent` = the **peer's own Parent** (the master), not the peer — unless you want to inherit everything from the peer, then Parent = `GC-::-item/weapon/<peer>.json` and list only differences. Prefer inheriting from the peer: smaller files, fewer mistakes.
- Text: set `Name` and `Description` components with player-facing text. The peer's `LocalizableGUID` would replace them with the peer's translated text, so:
  - Parent = master → simply don't include `LocalizableGUID`.
  - Parent = peer → override it with `{"$content": [], "$t": "LocalizableGUID"}` (a child component replaces the parent's of the same `$t`) [?].
  Record what the user sees in game in `docs/modding-format.md` (→ [G]).
- Assets (Portrait, Prototype prefab, sounds): reuse the peer's paths — new art needs asset bundles, which is out of scope unless the user asks.
- Unlock: add the new item to an existing research project's `Prerequisites` unlock list via a `.patch` (`add` op, copy the vanilla `AggregateItemsPq` block shape exactly), or create a new project cloned from a vanilla one with new name/text/prereqs.
- Never edit the locale CSVs for this.

## 4. Review & ship
- `mod-reviewer` agent: loads? complete (both screens, unlock path, text)? balance vs peers?
- `python tools/x2.py deploy <name>`. README: what it is, how to get it in a campaign (which research), stats table vs peer.
- Tell the user it needs a new campaign **or** the research state that unlocks it; existing saves may already have the unlocking research completed.
