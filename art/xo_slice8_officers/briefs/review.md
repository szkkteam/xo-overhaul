You review and improve a texture repaint for a Xenonauts 2 mod (tactical game, small figures seen from above).

The alien "field officer" marks tiles for a strike from orbit. The player sees no names: he must pick this unit out of a crew at normal zoom, by day, in fog and at night, and shoot him first. Three species (Psyon, Sebillian, Wraith), each a vanilla officer body repainted: near-black plates plus one sign in the same places on all three, bright violet bands and shoulder marks in the colour of the alien lance (RGB about 118,44,224 with light lilac 206,150,255). Vanilla style: hand-painted, clean panels, no glow (these materials have no emission map), paint only.

Attached: art/xo_slice8_officers/renders/officers.png (each officer beside his crew at exact game size; grass and snow; day, fog, night lit, night unlit; below a big view beside the vanilla officer).

What I already see and you should judge: (1) the violet drifts to pink/magenta in the game's light, it should read as the lance's violet; (2) on unlit and fogged tiles near-black bodies melt into the ground: the violet must carry the sign there and the body needs a light enough edge; (3) are the bands in the same places on all three, is it one face to learn; (4) does anything look like a flat fill instead of painted armour.

Do: look at the picture, then edit ONLY art/xo_slice8_officers/src/paint.py to improve it, and run `python -B art/xo_slice8_officers/src/paint.py` to check that it runs (it writes art/xo_slice8_officers/textures/; look at the PNGs if useful). Do NOT start Unity or Blender (another agent uses Unity; I render afterwards). Do not touch any other file or folder. Keep head, hands and skin as vanilla. Finish with a short list of what you changed and why.
