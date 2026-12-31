# Strike marks (slice 8): what lies on the ground before a strike lands

Look: `renders/strike_marks.png` (sheet), `renders/strike_marks.gif`. Bundle: `bundle/xo_strike_fx_assets` (D3D11, own shaders). v3 ran in the game (`art/xo_live/strike_*.png`). v4 (2026-12-23: thicker zone corners with a dark edge, wider alien frame, because v3 faded at the widest zoom; `renders/zone_before_after.png`) ran on concrete. v5 (2026-12-23: same textures, the marks show through plants up to 38 cm; `renders/crops_before_after.png`, scenes `src/crops.py`) ran in the game. v6 (2026-12-23: fallen bodies stay readable, marks a little lighter in the fog; `renders/bodies_before_after.png`) is in `mods/_xo_next` only and not seen in the game yet. The sheet and the GIF still show v3.

| Use | `Prototype` | Light in the blueprint |
|---|---|---|
| our shell (`xo_shell_*`) | `GC-::-effects/xo_strike/xo_strike_ring.prefab` | on ONE shell blueprint per strike: `LightRange` = radius of the zone + 1, `LightIntensity` `_min` = `_val` = `_max` = 255, `LightAngle` 360 |
| our zone (`xo_zone_*`) | `GC-::-effects/xo_strike/xo_strike_zone.prefab` | none |
| their zone, five tiles (`xo_zone_lance`) | `GC-::-effects/xo_strike/xo_strike_column.prefab` | `LightRange` 3, intensity and angle as above |
| the lance itself (`xo_shell_lance`) | `GC-::-effects/xo_strike/xo_strike_lance.prefab` | none |
| the mark (`xo_mark_*`) | vanilla `GC-::-effects/environmental/smoke.prefab` | none |

- **All four carry `SimplePrefabFootprintVisualization`**, the shells too: a blast creates every entity at its own centre and keeps the tile in the footprint only (`ExplosionDamage.cs:404-429`). Without the script all rings would lie on the centre tile. `*_1x1` are the tiles; never reference them.
- **One entity draws the whole zone.** Per tile it adds one quad; mesh and material are shared, instancing is on, nothing is animated.
- **The light shines from the centre of the blast**, not from the tiles, and stops at walls. Hence one light with a range over the whole zone.
- The script is a stub in `unity/X2ModKit/Assets/GameStubs/`; its identity and fields in the bundle equal those of vanilla `smoke.prefab`. Stubs of the same kind bind in the game (our rifles, `docs/modding-format.md`); this one has not been seen there.
- **Low plants do not hide the marks:** second pass of `XO/StrikeFlat`. It reads the camera's depth texture and draws a covered part only where the cover ends below `_Low` (0.38 m) and nothing taller stands there. Walls, covers, vehicles and standing units keep hiding the marks; corn does too. Covered parts are drawn at 60 %.
- **Fallen bodies are told from plants by layer:** the wrappers of zone and column carry a `Projector` that sees only layers 8 (Corpse) and 9 (Combatant) and writes stencil 42 there (`XO/StrikeBodies`); over such pixels the mark keeps 12 %. A ring without a zone has no projector. Renderers on layer 0 (parts of the Wraith, arid civilians, some hair and hats) are not caught, the ring covers them at 60 %.
- **Fog of war:** ring and zone read the game's screen map `_GCShroudFowLight` (green = fogged, one frame old) and turn lighter there (`_Fog`).
- Pulse 0.4 Hz in the shader. A mark lives one round, so there is no faster last round.
- The column is 1.45 m high, a floor 1.5 m: it ends below every ceiling. It stands 0.3 m behind the middle of the tile, so whoever stands there is drawn in front.

## Rebuild
1. `python src/tex_v4.py tex_v4`, copy the PNGs to `unity/X2ModKit/Assets/Assets/xenonauts/texture/groundcombat/effects/xo_strike/` (`tex.py`, `tex_v2.py`, `tex_v3.py` are the earlier rounds; v2 is the review by the other model, `briefs/`).
2. `bash src/kit.sh` runs `X2FxFactory.Strike` and the bundle build (one Unity at a time).
3. Pictures: `src/scenes.py <jobs>`, `src/fx.sh <jobs> <out>` with `Fx.cs` in a scratch Unity project (path at the top of `fx.sh`), then `src/gif.py`. `X2ZOOM=11` renders the widest zoom (normal 7.5). `src/live.py` lays a mark texture over a real battle picture on the tile grid (`cand.py`, `before_after.py` use it).
