# MAG and Pulse rifles: shapes for the 3D models

Pictures (side view, muzzle left, 3x icon size): `art/xo_weapons_division/refs/xo_{mag,pulse}_rifle_mk{1,2,3}_x3.png`. Exact outlines: functions `mag_rifle` and `pulse_rifle` in `src/mag_pulse.py`; every part there is a named box, cylinder or polygon in icon pixels.
Scale proposal: 1 icon px = 1.9 mm, so MK1 is about 0.91 m long, MK2 0.97 m, MK3 1.03 m (vanilla rifles 0.80 to 0.99 m). Barrel axis at y = 91. x grows towards the butt, y grows downwards. Widths below are proposals: the icon does not show them.

## MAG rifle: hard edges, two bare rails, copper coils (1 material, no glow on MK1 and MK2)
| Part | Icon px (x, y) | Build as | Width |
|---|---|---|---|
| Rails, 2 | muzzle to 292; y 72-83 and 99-110 | bars with chamfered muzzle end, open gap between | 22 mm |
| Coils | y 63-119, 42-46 px long; first px of each: MK1 106, 222; MK2 70, 142, 222; MK3 30, 88, 146, 222 | rounded square block with grooves plus 2 steel flanges | 75 mm |
| Return yoke (MK2, MK3) | on top of the coils, y 58-65, to x 272 | flat trapezoid bar with bolts | 30 mm |
| Receiver | x 278-432, y 64-114 | soot slab, raised steel side plate, port with 1/2/3 copper bars | 50 mm |
| Magazine | x 300-346, y 112-164, leans forward 7 px | box with 1/2/3 copper bands | 30 mm |
| Stock | x 424-540, y 76-134 | slab with triangular hole (MK3: closed, with capacitor block x 438-512) | 32 mm |
| Sight | MK1 two iron posts; MK2 and MK3 box sight x 312-408, y 38-60 | | 32 mm |

MK3 only: hot orange line in the rail gap and along the lower edge of each coil (emission). Muzzle x: 62 / 30 / -4.

## Pulse rifle: rounded edges, vaned emitter, upright glowing cells
| Part | Icon px (x, y) | Build as | Width |
|---|---|---|---|
| Emitter bell | front at x 70 / 38 / 16, radius 22 px | flared ring with recessed lens | round |
| Vanes | to x 172, radius 16-20 px, growing to the muzzle; 7 / 10 / 11 discs | discs on a glowing core | round |
| Crown (MK3) | ring 11-19 px in front of the bell, held by 2 bars | ring plus bars | round |
| Collar | x 164-178, y 70-113 | short round titanium sleeve | round |
| Housing | x 172-442, y 60-118 | plum shell, 8-10 mm edge rounding, vent recess, titanium side plate with 1/2/3 lights | 55 mm |
| Top spine | x 198-338, y 54-74 | titanium strip with slots | 25 mm |
| Cells = magazine | 24 px wide, y 108-162, 1/2/3 side by side ending at x 320-335, in a titanium tray | glass cylinders with caps (emission) | round |
| Stock | x 416-539, y 73-134 | rounded loop, soft pad (MK3: closed, light line on the side) | 34 mm |
| Sight | MK1 posts; MK2 and MK3 tube x 296-400, y 36-55 | | round |

Colours: MAG soot (62,61,60), bare steel (142,144,144), copper (178,100,62), hot line (255,138,44). Pulse plum (66,60,80), titanium (134,134,142), violet light (150,66,240).
Grip and trigger guard: same as the Division rifle, so hand positions stay the same.
