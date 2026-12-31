# Brute energy shield · v1 → v2

[Matched comparison](renders/brute_shield_before_after.png) · [Both states](renders/brute_shield_v2_views.png) · [Intact poses](renders/brute_shield_v2_poses.png) · [Damaged poses](renders/brute_shield_v2_poses_damaged.png)

The front view sells the energy field. The idle and running views have a harder job. From those angles the player often sees just the rim, the mount and a sliver of light. I prioritised those views in this pass.

## Ranked critique and changes

1. **Edge-on weight.** V1 has 84 mm of relief across the whole plate, but the exposed wall is a straight 22 mm strip. It looks especially thin against the Brute’s layered pauldrons. V2 carries the mass out to the perimeter. The side wall varies from 28 to 76 mm, with rolled bevels and narrow joints between overlapping scales. From above, red clamps interrupt a recessed-looking cyan band. The full depth envelope is 88 mm.
2. **Grip and rear structure.** Two thin tubes made the old mount look fragile beside that fist. I kept the 27 mm bar on its original axis and flared the supports toward the rear carrier. The upper strut grows to 60 × 62 mm and the lower to 64 × 74 mm. Faceted shoulders, contrasting bevels and red collars connect them visually to the hub. The rear still shows the charge state around the hand.
3. **Cell depth and bloom.** V1’s cyan borders and centres both hit full intensity. At distance they merged into a flat patch. V2 sinks the field 18 mm below the socket crest, with a cobalt perimeter grading toward a soft cyan core. The strongest intact emission channel is 187/255. The narrow highlights on the alien plasma gun informed the amount of light left on the rim.
4. **Silhouette and plate shapes.** The upright ears, unbroken taper and pointed centre ornament suggested a crest. The new swept shoulders, short projecting side scales and blunt lower spine echo the Brute’s spiked navy armour. The broad seven-cell layout stays legible when foreshortened. The new outline reaches ±430 mm horizontally and −620 to +548 mm vertically.
5. **Surface and damage at 60 px.** The navy and lacquer red already belong with the armour and pistol. V1’s uniform speckle competed with the bevels, and fine cracks disappear at play size. I reduced the grain and varied the value across each scale. Four blacked-out cells, three uneven blue survivors, broken rim lighting and a warm hub carry the damage signal. Cracks, soot and a bite through the upper right plate reward a closer look. The interference bands are painted and static.

## Geometry and checks

| Mesh | v1 triangles | v2 triangles |
|---|---:|---:|
| shield_undamaged | 2,512 | 3,080 |
| grip | 360 | 384 |
| Intact including grip | 2,872 | 3,464 |
| shield_damaged | 2,640 | 3,224 |

Both plates stay between 1 and 89 mm forward of the sloped safety plane. The FBX reimport has unit scales, custom normals, closed triangular plates, no self-crossings and no UV overlap for either plate with the grip. The grip has two open ends seated in the carrier. Each state has four 1024² maps, including baked AO and smoothness in metallic alpha. The shared grip uses the intact material.

I ran the unchanged `check_fit.py` against the exported FBX with each selector. The triples below count body, pistol and arm-in-grip vertices across the clips marked key.

| Selector | large_light | large_powerarmor_helmet |
|---|---|---|
| [^shield_undamaged](tmp/v2/fit_undamaged.txt) | 0 / 0 / 0 | 0 / 0 / 0 |
| [^shield_damaged](tmp/v2/fit_damaged.txt) | 0 / 0 / 0 | 0 / 0 / 0 |

## Limits

The checker reports the lowest point separately. In low cover the rim reaches about 5 cm below ground in `lowcov_shoot+ik-2` and `lowcov_stand`. V1 reached 6 cm in the former and 4 cm in the latter. The lower edge remains at the approved −620 mm.

The standard grip check ignores vertices within 170 mm of the palm. A separate vertex test including that area found no finger or forearm vertices inside the bracket sections on the key clips. The helmet still overlaps the fixed grip and upper elbow in low cover, peaking at nine helmet vertices during low-cover hit reaction, equal to v1’s worst count. The required handhold location limits what a shield-only edit can fix. Vault, climb and jump clips still intersect the shield.

The supplied pose renderer uses placeholder body materials and omits the pistol. Colour judgements use the supplied [old equipment poses](ref/old_poses.png) and plasma weapon reference. The checker includes the pistol geometry. Bloom and final material balance remain unverified in game. No Unity work was performed.
