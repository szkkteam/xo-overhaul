# Review pass: strike marks for Xenonauts 2 (look, criticise, improve once)

Read `art/xo_slice8_fx/src/tex.py` (paints four 128 px textures) and look at the attached renders. They come from the real battle camera at the default zoom: one tile is 72 x 36 pixels. Rows: day, fogged tile (37 % brightness), night with our light, night without light. Columns: grass, snow, dark sand, asphalt.

What the marks mean, for a player who gets one turn of warning:
- **Amber ring** (`xo_strike_ring`): a shell of ours lands exactly here. Must be found at once on every ground, also at 37 %.
- **Amber corner marks** (`xo_strike_zone`): this tile can be hit. Up to 110 tiles at once: must stay very quiet, clearly weaker than the ring, but not vanish.
- **Violet frame + standing column** (`xo_strike_frame`, `xo_strike_column`): an alien lance hits these five tiles. The column is a quad behind the occupant, 0.8 m wide, 1.45 m high (fixed: it must end under the next floor). It must look like light, not like a box or a curtain, and must not hide an enemy behind it (middle alpha at most about 0.4).
Fixed: real alpha blending, no particles, no scripts, 128 px, the ring keeps its own corner marks, shape and colour both separate the sides. The shader lets brightness pulse by 35 % (ring) and 30 % (column) every 2.5 s, and a pale band climbs the column.

1. Write a critique: the five changes with the most effect for readability and for the look.
2. Improve once: write `art/xo_slice8_fx/src/tex_v2.py` (copy of `tex.py`, same call, same four file names and size) with your changes, run it with `python art/xo_slice8_fx/src/tex_v2.py art/xo_slice8_fx/tex_v2` (create the folder), and look at the result, squeezed to 72 x 36 px on the four ground colours and at 37 %.
3. If shader values should change (pulse depth, speed, width, how far behind the middle), say the numbers.
Write only `src/tex_v2.py`, `tex_v2/` and `briefs/`. Do not start Unity. Final message at most 150 words: critique, changes, shader numbers.
