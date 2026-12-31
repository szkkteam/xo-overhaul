# art/

Art **sources** per mod (not shipped): `art/<mod>/spec.json` (references, sizes, tier per item), `*.weapon.json` (parametric model specs), `raw/` (generator output), `export/` (FBX for Unity), `renders/` (review images — agents Read these to look at results; not kept in git, the scripts make them again). Finished icons and pages (`icons/`, `pages/`, `export/`) are not in git either: what ships is in `mods/_xo_next/texture/`.
`STYLE.txt` — shared style prefix for image prompts and the icon style guide (create from vanilla references via the `art-icon` playbook).

Shipped art goes to `mods/<mod>/texture/…` (loose PNG) or `mods/<mod>/assetbundle/windows/` (bundles). Pipeline and tiers: `docs/art-pipeline.md`.
