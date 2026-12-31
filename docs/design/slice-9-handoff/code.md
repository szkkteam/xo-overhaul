# WP 6 code: `fastturns` and the quiet Xenopedia pages (C# engineer, 2026-12-23)

Merged into `_xo_next` with code 1.12.0; the draft folder is gone. Never run in the game. Tests: `s9_1_fastturns`, `s9_2_oldpages`. Still to do: code version in `mods/_xo_next/README.md`.

**Good to know**
- `fastturns` has no patch. It is fast (x3) only while the "hidden movement" screen is up. The game itself never writes `Time.timeScale`. Any speed other than 1 at that moment belongs to somebody else and is left alone for that phase.
- Animations and waits get shorter, the AI's computing time does not. The gain has to be measured: `xo_fastlog` prints it. The harness plays alien turns at x3 by itself, so `s9_1` sets `policy speed 1`.
- After an exception it stays slow for the rest of that phase; after an error of our own, for the session.
- Quietly opened pages count as read, as after the game's own window. Only pages CatchUp has just added are touched. If one fails, it stays locked and the game announces it.
