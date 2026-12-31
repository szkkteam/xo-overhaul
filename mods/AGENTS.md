# mods/

- `_xo_next/` — **the working copy of XO Overhaul: every change goes here.**
- `xo_overhaul/` — the released version, written only by `tools/xo_release.py`; never edit it. Not in git: it is a copy of `_xo_next` at the release.
- `xo_devtools/` — F10 developer console · `xo_autotest/` — runs test scripts for `tools/harness/run.py`; never shipped.
- `_xo_undo/` — the release before (git-ignored), for `xo_release.py --undo`. Frozen test copies `_xo_slice*` (git-ignored) are deleted after their release.

One folder per mod — the source of truth. `python tools/x2.py deploy <name>` copies it into the game's Mods folder; never edit the deployed copy.

```
<name>/                    lowercase_with_underscores, one theme per mod
  manifest.json            created by `x2.py new` (fresh UID) — bump asset.Version on player-visible changes
  template/<screen>/...    mirrored base-pack paths (.json overrides / new templates, .patch files)
  patches/*.patch          multi-target patches
  README.md                player-facing effect, file table, in-game test, changelog   (not deployed)
  NOTES.md                 optional design/dependency notes                              (not deployed)
  .deploy.json             deploy stamp written by x2.py                                 (not deployed)
```

Index of mods and their status: `docs/mod-catalog.md`. Folders starting with `_` or `.` are ignored by x2.py, except when named.
