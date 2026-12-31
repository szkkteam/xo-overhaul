# Codex review pass: Alien Dark Rifle and LMG (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`. Under review: `art/xo_weapons_division/src/alien_dark.py`, brief `art/xo_weapons_division/briefs/alien_dark_model.md` (its shape, hand, colour and budget rules still hold).
Attached in order: views, comparison with the icons, posed renders on four aliens in the game engine, the vanilla alien guns on the same aliens, the icons.

1. **Look** and write a critique against vanilla and the icons: silhouette, smoothness, core and claws, value range, sharpness, reading at 90 px, hands. Rank by impact.
2. **Improve once**, both guns: `src/alien_dark_v2.py`, `models/alien_dark_X_v2.{fbx,blend,json}`, `textures/alien_dark_X_v2_d.png` and `_v2_e.png`. Keep the first version, sockets stay.
3. `renders/alien_dark_v2_views.png`, `alien_dark_v2_vs_ref.png`, `alien_dark_v2_before_after.png`, `review_alien_dark_v2.md`.
Write only files named `alien_dark*v2*` and the review file, scratch in `tmp/alien_dark/`.

What the engineer saw in the engine:
- Hands, sockets, sphere position and claws are right on all four aliens; keep them. The black dot in its ring reads from the battle camera.
- **Darker:** in the engine shells come out mid grey and the bone nearly white, so the claws outshine the rim. Shells 14-19 (0-255) with a violet-brown tint, upward faces another 25 % darker, a few narrow worn edges up to 90; bone 100,94,82 on the sides, 74,69,60 on upward faces, darker grime in every seam; ring housing 26-32.
- **Lights:** the game adds diffuse and emission. Diffuse under every light 9,8,13; emission 156,147,190 over the bands, inner line 204,197,230 next to the ball, light lines 156,147,190. Ball and the inside of the opening pure black (2,2,3).
- **LMG foregrip** looks like a comb: make it one solid slanted grip with three broad rings as in the icon. Close the thin white gaps between upper block, middle and lower shell of the LMG (visible in the side view).
- **Trigger guard** is a thick slab from below and lost the icon's elegance: thinner strip (about 9 mm), smooth curve that flows into the stock, dark underside rail as in the icon.
- Surfaces are a little empty: panel seams, the oval recesses with a lit-edge highlight, tiny glyph row (abstract, not letters) on the bone inlay, as in the icons.
- Rifle: the front block is short because the ball moved forward; taper it into a real muzzle with a deep bore, so that the ball does not look like the end of the gun.

Final message (at most 150 words): top five critique points, fixes, tris before and after, paths.
