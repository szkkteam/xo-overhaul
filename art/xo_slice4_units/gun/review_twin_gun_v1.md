# Gundrone twin mass driver

The barrel centres are 280 mm apart. The muzzle plane is 406 mm ahead of the eye, and the bore axes sit 311 mm below it. The midpoint in the JSON is a socket reference. Each emitting ring surrounds its own bore.

## Review history

1. Established the chin fit with three swept shells on each barrel. The initial unwrap folded ten pairs of triangles at the first coil and bridge. The first render also showed overly bright steel against the brown hull.
2. Changed the shoulder sweep, opened the first transition, reduced the projection angle, toned down the finish and shaped the two orange indicators. An independent Codex review found the muzzle stripe ended abruptly, the slot flared at the nose and the shoulders had too little separation.
3. Wrapped the muzzle stripe around the block, gave the channel a brighter core and aligned the painted shadows with the swept coil edges.
4. Continued the drone's red dorsal panel across the yoke and added slanted recesses to the housing paint. The wide mounted views include the complete side profile.

## Rebuild

From the repository root in PowerShell, with Blender 5.3 and system Python containing NumPy, Pillow, SciPy and Shapely on PATH, run the commands below. The Blender script imports the repository helpers and launches the system Python painter. The body OBJ files and unit textures are preview inputs. Only the gun is exported.

```powershell
$g = Join-Path $PWD 'art/xo_slice4_units/gun'
$env:TEMP = $env:TMP = Join-Path $g 'tmp'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python "$g/src/twin_gun_v1.py"
& $blender --background --factory-startup --python-exit-code 1 --python "$g/src/verify.py"
python "$g/src/review.py" 4
python "$g/../src/shots.py" gundrone --out gun_v4
```

The comparison uses archived first-pass frames in `tmp/pass1` and the final pass. Run `python "$g/src/compare.py" 4` to regenerate it.

## Checks and limitations

The generator removes unused vertices from the bridge windows before checking the closed surface and testing for self-intersections. The painter checks triangle intersections in UV space. The verifier applies the FBX axis conversion on import, compares the result to the saved mesh and measures contact with both sides of the hull in the rest, idle, firing and running poses.

The 60 px/m images use an orthographic height of 1.70 m over 102 pixels. The two tiny lamps are secondary accents at this scale. The project preview shader uses fixed smoothness. The packed metallic and smoothness map is wired into the blend file. Unity and live gameplay remain untested.
