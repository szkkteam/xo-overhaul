# Brief for Codex (gpt-6.3-astra): Division MK1 inventory icons, group b

Use your **image generation tool** to paint the inventory icons below for a Xenonauts 2 mod. Read `art/STYLE.txt` first. Do not write code that draws the weapons, and do not build 3D models: these must be generated images.

Attached images, in order:
1. `division_rifle_mk1.png`: the finished icon of the **Division Rifle MK1**. It defines the family look. Every icon must look like it was made by the same artist, in the same factory, on the same day as this rifle.
2. The others, `look_*.png`: vanilla weapon icons. They define the weapon class, its proportions, the rendering style and the amount of detail. Do not copy them: keep the class recognisable and rebuild it in the Division look.

## The Division look (take it from image 1)
- Dark gunmetal-grey receiver with a slightly raised, screwed-on side panel; black polymer grip and stock; steel-grey magazine.
- **Slanted alien-alloy plates in desaturated dark teal-grey (about #4d6063), each with a dark horizontal slot**, around the barrel or fore-end. This is the family signature.
- One thin ochre ring (about #a8814a) where the plates meet the receiver, and one tiny ochre tick mark on the side panel. Nothing else is coloured.
- Matte to satin, flat light from above, light edge wear. No glow, no lights, no cables, no yellow hazard boxes. No text or lettering except an optional tiny "D-01".
- Overall brightness like image 1 (mean colour about RGB 84,86,87). Not darker.

## Items
- `xo_division_shotgun_mk1` (class reference: `look_shotgun.png`): a pump-action combat shotgun: long thick barrel over a tube magazine, a big ribbed pump fore-end, a ventilated teal-grey alloy barrel shroud of three slanted slotted plates, a smooth receiver with shell ejection port, solid black polymer stock. NO box magazine, no scope. Overall aspect about 3.4:1.
- `xo_division_sniper_mk1` (class reference: `look_sniper.png`): a bolt-action precision rifle of the L96/AWP family: very long barrel with a large multi-port muzzle brake, a long large-objective scope, visible bolt handle, small flush box magazine, thumbhole/adjustable-cheek stock, folded bipod under the fore-end, two teal-grey alloy slotted plates around the rear of the barrel. Overall aspect about 4.6:1.

## Framing rules for every image
- Strict orthographic side view, **muzzle pointing LEFT**, no perspective, no tilt, barrel exactly horizontal. The whole weapon is visible with clear margin on every side; nothing is cropped.
- One weapon per image, on a **perfectly flat solid magenta #FF00FF background**: no shadow, glow, floor, gradient or border. No magenta or pink on the weapon. Holes (trigger guard, skeleton stock) show the magenta.
- Generate at the largest landscape size available, with the weapon filling about 90 % of the width.

## Procedure
1. Generate each icon separately, passing the attached rifle and that item's own look image as references.
2. View every result next to the rifle. Regenerate if it: does not point left, is cropped, reads as another class, has the wrong number of barrels or magazines, has a different material or colour family, or has a non-flat background. Up to 4 tries per item.
3. Save the chosen raw image, unscaled, to `art/xo_weapons_division/icons/raw/<id>.png` (ids below). Copy it there from wherever the tool stores it, and check that the file exists.

Write only under `art/xo_weapons_division/icons/`. Never touch `mods/`, `unity/`, `tools/`, `reference/` or the game install. Do not crop, scale or key the images: that is done afterwards.

## Final message (at most 120 words)
Per id: saved path, pixel size, number of tries, and anything that is still wrong. If image generation is unavailable or rate-limited, say exactly that and stop. Do not substitute drawn or recoloured images.
