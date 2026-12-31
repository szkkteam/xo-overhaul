# Codex review pass: Pulse Rifle MK-1, MK-2, MK-3 (rule: every generated model gets one)

You are the 3D modelling reviewer and fixer. Read `AGENTS.md`, `art/STYLE.txt`, `.agents/skills/blender-game-model/SKILL.md`.

Models under review: `art/xo_weapons_division/src/pulse_rifle.py`, original brief `art/xo_weapons_division/briefs/pulse_rifle_model.md` (its shape, hand and budget rules still hold).
Attached in order: views, comparison with the design, posed renders on a soldier in the game engine, the vanilla quality target, then the **current** design pictures MK-1 to MK-3 (they gained surface detail while you were modelling; outlines are unchanged).

1. **Look** and write a critique against vanilla Xenonauts 2 and the design: silhouette, proportions, faceting, missing details, overlaps and hidden faces, value range, texture sharpness, readability from the battle camera (about 45 degrees above, gun about 90 px long), hands. Rank the fixes by impact.
2. **Improve once**, all three marks: `src/pulse_rifle_v2.py` producing `models/pulse_rifle_mkN_v2.{fbx,blend,json}`, `textures/pulse_rifle_mkN_v2_d.png` and `_v2_e.png` where the mark glows. Keep the first version. Sockets stay. Run `src/grip_views.py` on each mark (0 vertices in the hand box) and look again.
3. Write `renders/pulse_rifle_v2_views.png`, `renders/pulse_rifle_v2_vs_ref.png`, `renders/pulse_rifle_v2_before_after.png` (same camera and scale) and `review_pulse_rifle_v2.md`.

Write only inside `art/xo_weapons_division/`, only files named `pulse_rifle*v2*` and the review file, scratch in `art/xo_weapons_division/tmp/pulse/`. Other jobs run next to you: leave their files, `refs/` and `icons/` alone.

What the engineer saw: Hands, sockets and hold are right in the engine: do not move them. (1) In the engine the glow is diffuse plus emission, and the cells, core and lens wash out to near white. Paint the diffuse under every light a dark violet (about 60,20,110) and keep the emission saturated violet (about 150,66,240), pale only in a narrow centre line. (2) The shell is one flat purple-grey: the current design has a near-black plum lower half, a darker vent field with black slots, a lighter violet edge along the top, dark seams. Match that contrast. (3) Vanes: all the same light grey; the design has dark steel vanes with a light rim, so the glowing gaps read. The core is thinner in the design. (4) Bring all marks to the current design detail: rivets, slotted side plate with dark inset, slotted cell bands, cell tray groove, oval rubber butt pad, ribbed grip. Remove the lettering P-01 to P-03, it is not in the design. (5) Grip: shorter and more upright in the design (it ends about 0.012 higher); the trigger housing above it is a plain block. (6) From above the spine strip alternates pure white and black: tone the white down by about 30 %. (7) MK-3: the short pale rod inside the crown is not wanted; leave the crown empty with the lens behind it.

Final message (at most 150 words): top five critique points, fixes made, tris before and after per mark, paths.
