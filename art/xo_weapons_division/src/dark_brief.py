"""Model and review briefs for our own Alien Dark rifle and LMG (carried by Sebillian, Wraith, Psyon, Andron). python dark_brief.py"""
from pathlib import Path
B = Path(__file__).resolve().parents[1] / 'briefs'
FIT = '''## Hands (measured on four posed vanilla aliens; not negotiable)
Fit references, OBJ, objects `seb`, `wra`, `psy`, `and` = body parts of Sebillian, Wraith, Psyon, Andron around the gun in the aim pose, in the gun's own coordinates: `art/_reference/hands/alien_rifle_aim.obj` and `art/_reference/hands/alien_lmg_aim.obj` (import with forward/up so that coordinates stay unchanged: `forward_axis='Y', up_axis='Z'`; only for checking, never copy or ship).
- Right hands hold the pistol grip at the origin, within Y -0.13 to +0.10, Z -0.10 to +0.10. Heads and shoulders begin behind Y -0.10 above Z +0.10 on one side: rear body at most 0.024 half width there.
- **Rifle:** left hands fill Y -0.340 to -0.140, Z -0.065 to +0.135, one thumb to Y -0.370. Body there: half width at most 0.024, flat underside at Z +0.046, nothing sticking out. Socket `left_handler` (0, -0.235, 0.042).
- **LMG:** left hands fill Y -0.330 to -0.140, Z -0.080 to +0.125, one thumb to Y -0.360. Body there: half width at most 0.034, flat underside at Z +0.034, nothing sticking out. Socket `left_handler` (0, -0.225, 0.030).
- Render each gun with each of the four bodies (left, right, battle camera) and look: sphere and claws free of every hand, palms at the underside.'''
MODEL = f'''# Brief for Codex (gpt-6.3-astra): model the Alien Dark Rifle and the Alien Dark LMG in headless Blender

You are the 3D modeller. Build two game-ready meshes at **Xenonauts 2 vanilla quality**. Read `AGENTS.md`, `art/STYLE.txt` and `.agents/skills/blender-game-model/SKILL.md` first. These are the last and most sinister guns the aliens bring; humans later build the AntiMatter guns from them.

## References (attached, in this order)
1. and 2. the icons, muzzle left, 3x: `art/xo_weapons_division/refs/alien_dark_rifle_x3.png`, `alien_dark_lmg_x3.png`. **The side view must match them** except where the measurements say otherwise. Exact shapes of sphere, claws and lines: `dark`, `thread`, `claws` in `art/xo_slice5_icons/src/antimatter.py` (read-only).
3. `art/xo_weapons_division/refs/alien_fusion_posed.png`: the vanilla alien guns in the hands of the four aliens. Smooth, monolithic, alien; **that is the language**, not human bolts and rails.
4. `art/_reference/renders/vanilla_advanced_rifle_views.png`: quality target of vanilla shading.
5. `art/xo_weapons_division/renders/antimatter_rifle_vs_ref.png`: the human copy of this technology. Same black core, same violet-grey light; the alien original must look cleaner, smoother and stranger.
Copy from (do not edit): `src/antimatter_rifle_v2.py` (core, rim, bone material, painting, emission map).

## Shape
Blender axes: **-Y muzzle, +Z up, origin on the pistol grip**, metres, left is +X. The meshes `art/_reference/extracted/mesh/alien_fusion_rifle_lp.obj` and `alien_fusion_lmg_lp.obj` are vanilla: measure them for size, grip and trigger position, but **build your own geometry, copy no vertices**.
- **Rifle:** icon x (picture x / 3) to model: Y = -0.502 + (x - 54) x 0.00173, Z = 0.165 - (y - 41) x 0.00173. Overall Y -0.520 to +0.282, Z -0.085 to +0.170, body 0.046 wide.
- **LMG:** Y = -0.632 + (x - 22) x 0.00175, Z = 0.191 - (y - 86) x 0.00175. Overall Y -0.632 to +0.280, Z -0.095 to +0.195, body 0.068 wide, rear part slimmer.
- **Black sphere, the signature:** matt black (diffuse about 4,4,6), bulging out of the body on both sides and on top, so that it shows from the side and from above and behind. It sits further forward than in the icon because the hands are there: rifle centre Y -0.425, Z +0.100, ball radius 0.044, housing ring outer radius 0.060; LMG centre Y -0.425, Z +0.104, ball 0.062, ring 0.085. The upper housing opens around it like an eye socket.
- **Rim:** a lit band 9-11 mm wide round the ball on both sides, tilted outward and upward, and the same band round the opening on top. It must read as a pale ring round a black dot at 90 px gun length from the battle camera.
- **Four bone claws** per side grip the ring and curve over the ball, pointed, thick, like talons; two of them reach over the top opening.
- **Light line:** a thin groove along both sides in front of and behind the ball as in the icons, lit violet-grey.
- Body shells: near-black, slightly violet-brown, smooth organic edges with one crisp highlight; bone-coloured inner frame with the big looped trigger guard that runs into the stock, as in the icons. LMG: upper block with five black studs a side, slanted bone foregrip in front of the left hand (root Y -0.375), heavy stock.
- Muzzle: deep black bore, no flat face.

{FIT}
Socket `muzzle`: rifle (0, -0.520, 0.099), LMG (0, -0.632, 0.104). Both unrotated.

## Deliverables (under `art/xo_weapons_division/`; X = rifle, lmg)
- `src/alien_dark.py`: deterministic script for both.
- `models/alien_dark_X.fbx` (one mesh object `alien_dark_X`, no magazine, one material, triangulated, weighted normals, the two empties), `.blend`, `.json` (tris, dimensions, sockets).
- `textures/alien_dark_X_d.png`, `alien_dark_X_e.png` 1024x1024, non-overlapping UVs, baked AO, painted wear.
- `renders/alien_dark_views.png` (each: side, top, front three-quarter, battle camera 48 degrees above and behind large and at 90 px), `renders/alien_dark_vs_ref.png` (icon above, side view below, same scale), `renders/alien_dark_hands.png` (the four bodies).

## Budget and rules
- Rifle at most **5,000 tris**, LMG at most **6,000**. Spend them on ball, ring, claws and the smooth loop of the frame. No n-gons, no hidden interior faces.
- Colours (sRGB, before AO): shells 22-30, bone 134,127,112 on the sides and 100,95,84 on upward faces with dark wear, ring housing 40-50 with a violet tint, light about 178,171,216 in the emission map (black elsewhere), painted a little darker in the diffuse. The game is in gamma space with a bright top light: everything comes out lighter than in Blender.
- No lettering or logos. **Look at your renders after every build**, iterate at least 3 times.
- Write only inside `art/xo_weapons_division/`, only files named `alien_dark*`, scratch in `tmp/alien_dark/`. Other jobs run next to you: leave their files, `refs/`, `tools/`, `reference/`, `mods/`, `unity/` alone.

Final message (at most 200 words): tris, dimensions, what each iteration fixed, honest gaps, paths.
'''
NOTES = '''- Hands, sockets, sphere position and claws are right on all four aliens; keep them. The black dot in its ring reads from the battle camera.
- **Darker:** in the engine shells come out mid grey and the bone nearly white, so the claws outshine the rim. Shells 14-19 (0-255) with a violet-brown tint, upward faces another 25 % darker, a few narrow worn edges up to 90; bone 100,94,82 on the sides, 74,69,60 on upward faces, darker grime in every seam; ring housing 26-32.
- **Lights:** the game adds diffuse and emission. Diffuse under every light 9,8,13; emission 156,147,190 over the bands, inner line 204,197,230 next to the ball, light lines 156,147,190. Ball and the inside of the opening pure black (2,2,3).
- **LMG foregrip** looks like a comb: make it one solid slanted grip with three broad rings as in the icon. Close the thin white gaps between upper block, middle and lower shell of the LMG (visible in the side view).
- **Trigger guard** is a thick slab from below and lost the icon's elegance: thinner strip (about 9 mm), smooth curve that flows into the stock, dark underside rail as in the icon.
- Surfaces are a little empty: panel seams, the oval recesses with a lit-edge highlight, tiny glyph row (abstract, not letters) on the bone inlay, as in the icons.
- Rifle: the front block is short because the ball moved forward; taper it into a real muzzle with a deep bore, so that the ball does not look like the end of the gun.'''
REVIEW = f'''# Codex review pass: Alien Dark Rifle and LMG (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`. Under review: `art/xo_weapons_division/src/alien_dark.py`, brief `art/xo_weapons_division/briefs/alien_dark_model.md` (its shape, hand, colour and budget rules still hold).
Attached in order: views, comparison with the icons, posed renders on four aliens in the game engine, the vanilla alien guns on the same aliens, the icons.

1. **Look** and write a critique against vanilla and the icons: silhouette, smoothness, core and claws, value range, sharpness, reading at 90 px, hands. Rank by impact.
2. **Improve once**, both guns: `src/alien_dark_v2.py`, `models/alien_dark_X_v2.{{fbx,blend,json}}`, `textures/alien_dark_X_v2_d.png` and `_v2_e.png`. Keep the first version, sockets stay.
3. `renders/alien_dark_v2_views.png`, `alien_dark_v2_vs_ref.png`, `alien_dark_v2_before_after.png`, `review_alien_dark_v2.md`.
Write only files named `alien_dark*v2*` and the review file, scratch in `tmp/alien_dark/`.

What the engineer saw in the engine:
%s

Final message (at most 150 words): top five critique points, fixes, tris before and after, paths.
'''
(B / 'alien_dark_model.md').write_text(MODEL, encoding='utf-8')
if NOTES: (B / 'alien_dark_review.md').write_text(REVIEW % NOTES, encoding='utf-8')
