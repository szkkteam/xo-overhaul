# Brief for Codex (gpt-6.3-astra): two workshop component pictures for Xenonauts 2

Use your **image generation tool** to paint two inventory/workshop pictures of industrial components. Not weapons: they are laboratory/engineering parts that lie on a store shelf. Do not draw them with code.

Attached, in order: `resource_alenium.png`, `resource_alloys.png`, `aircraft_lance_tier3.png`: vanilla Xenonauts 2 workshop pictures, 248x165. They set the style: one object, three-quarter view from slightly above, floating with no floor, semi-realistic painted render, crisp dark outline, soft light from above, strong readable shape at small size, saturated main colour, nothing else in the picture. Also read `art/STYLE.txt`.

1. `xo_core_ballistic`: **Accelerator Core**. A compact electromagnetic coil block: a chunky horizontal cylinder wound with thick, shiny **brass/copper windings** in three separated coil packs, held in a rugged gunmetal-grey steel cradle with four corner posts and bolts, short terminals with thick black cables on one end, a visible round bore through the middle. Colours: brass and neutral grey. No glow.
2. `xo_core_energy`: **Emitter Core**. A glass and metal emitter: a stout clear-glass tube between two machined silver-grey metal end caps, held by four thin metal rods, with a bright **green-blue (teal-cyan) plasma light** glowing inside around a slim electrode, a small lens on the front cap, a few cooling fins on the back cap. Colours: silver grey and teal light. The glow stays inside the glass and very close around it.

Both: same viewing angle, same size, same family of machined metal parts, so they read as a pair. The object fills about 80 % of the picture width and is not cropped.
Background: perfectly flat solid magenta #FF00FF, no shadow, floor, gradient or halo. No magenta or pink on the object. No text.

Generate each separately at the largest landscape size. View each result next to the vanilla pictures, also scaled down to 248x165. Regenerate, up to 4 tries each, if the shape is unclear at that size, the style differs from vanilla, or the two do not match each other.
Save the chosen raw images unscaled as `art/xo_weapons_division/cores/raw/xo_core_ballistic.png` and `art/xo_weapons_division/cores/raw/xo_core_energy.png`. Write only under `art/xo_weapons_division/cores/`. Do not touch `mods/`, `unity/`, `tools/`, `reference/` or the game install.
Final message, at most 80 words: path, size and tries per image, anything still wrong. If the image tool refuses or is unavailable, say so and stop; no substitutes.
