# Strike marks · one revision

The six shell impacts are easier to pick out in the [110-tile field](strike_v2_field.png), especially at the pulse minimum. The weakest case is the shaft on fogged snow. The five diamond outlines carry the warning there.

## Five changes

1. The narrow amber arcs lost contrast as the ring dimmed. Wider arcs with a yellow inner lip and a dark border keep the silhouette visible against grass and snow.
2. The small impact dot nearly disappeared into the tinted disc. A larger dot, dark surround and lighter fill make the exact centre easier to locate. The outer arcs still carry the signal under an occupant.
3. Long adjacent corners formed a repeating field of Xs. Shorter, inset elbows leave space between tips. A slightly thicker stroke keeps the isolated marks visible at 37%. The ring retains its own four corners.
4. The thin violet lines merged with the shafts at shared edges. A wider, dark-edged diamond with bright points and a clearer interior separates the five tiles.
5. Two bright rails and parallel stripes made a curtain. A narrow, tapering core, violet spill at the foot and two unequal wisps leave the sides open. The texture's peak alpha is 74/255.

## Suggested shader settings

| Parameter | Current | Preview v2 |
|---|---:|---:|
| Ring pulse | 35% | 18% |
| Frame pulse | 25% | 15% |
| Zone / column pulse | 0% / 30% | unchanged |
| Pulse rate | 0.40 Hz | unchanged |
| Band alpha boost | 35% | 5% |
| Band colour mix / travel rate | 35% / 0.20 cycles per second | unchanged |
| Width / height / setback | 0.80 / 1.45 / 0.30 m | unchanged |

The flat shader attenuates RGB and alpha together. The proposed ring minimum retains about 75% of peak foreground contribution, up from 54%. With the existing band, one v2 shaft stays below 0.392 alpha, including the brightest texel. At mid-height the maximum is 0.249. Two projected shafts can overlap near the front shaft's foot. Sampling the five-second animation cycle at 10 ms intervals with a 72-texel vertical offset gave an estimated combined peak of 0.471 with the current band and 0.397 with the proposed boost.

## Offline inspection

Compare [peak](strike_v2_comparison.png) and [minimum](strike_v2_trough.png) at 72 × 36 px, or inspect a [larger projection](strike_v2_camera.png). The previews use ground swatches from the daylight row of v1_theirs.png, straight-alpha compositing and a final 0.37 brightness multiplier. Each version uses its corresponding shader values above. These estimates omit engine filtering, depth and occupants. No Unity run or shader edit was made.
