# Steam Workshop cover art for the mod "XO Overhaul" (Xenonauts 2)

Paint a spectacular, imaginative **epic science-fantasy cover**, the kind of picture people stop at: a legendary last stand of mankind against something vast. Not a sober vehicle picture. It is shown as a small square tile, so it must also hit at 200x200 px.

## Attached references (our own models: keep their design, shapes, colours and markings)
1. The **Mastiff**: low armoured carrier, four big wheels, olive green, turret with cannon and rotary gun, orange ring badge with a white X.
2. The **URSA**: giant assault mech, olive green, two shoulder launchers with yellow/black hazard frames, a cannon arm and a rotary gun arm, orange accents.
Use the machines only. Do NOT reuse the hangar in their background; it is not ours.

## The picture
- Square, richly painted fantasy/sci-fi book-cover quality: dramatic light, huge depth, heroic low camera, strong colour contrast (deep blue and violet storm against burning orange and gold), glowing particles, god rays, volumetric smoke.
- The URSA is the hero: towering like a titan on a broken ridge, storm light round its edges, guns blazing or about to. The Mastiff charges below it, throwing up earth. A handful of armoured soldiers stand with them, small, one of them raised as a clear heroic silhouette.
- The sky does the fantasy: a colossal swirling rift of clouds and cyan-violet energy, lightning, falling burning fragments, a dark mountain-sized shape only hinted at behind the clouds.
- Strong clear silhouettes, a calmer area in the upper quarter for the title.
- **No aliens or creatures visible, no detailed alien ship, no blood, no injured people, no real flags, emblems or insignia, no logos or characters of other games, no imitation of a living artist, no watermark, no signature.** Aliens are a spoiler.

## Title
"XO OVERHAUL", exactly these letters, in the upper quarter. First generate the picture WITHOUT any text. Then set the title with a Pillow script: heavy, striking letters with a metal-and-ember look (gradient off-white to gold, thin orange rim light, soft dark shadow), about 85 % of the width; two lines are fine ("XO" big, "OVERHAUL" below) if that reads better small. No other text. Use a font installed in C:/Windows/Fonts.

## Work
1. Generate two different compositions with your image generation tool: `art/xo_workshop/raw/preview_a.png` and `raw/preview_b.png` (1024x1024 or larger, no text).
2. Look at both next to the references. Choose the better one and say why. If a machine lost its key shapes (legs, launchers, wheels, turret), or the picture is not exciting enough, improve it once.
3. Write `art/xo_workshop/src/title.py` (Pillow; reads the chosen raw picture, sets the title) and save `art/xo_workshop/preview_master.png`, 1024x1024.
4. Look at the master at full size and scaled to 200x200, fix what does not read, save again.

If the image tool refuses, stop and report it word for word; do not reword to get round it.
Write only under `art/xo_workshop/`. Do not touch `mods/`, `reference/` or the game folder.
Reply with: files made, which composition and why, what you improved, font used, anything wrong that is left.
