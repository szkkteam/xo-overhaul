"""python common/refine.py <plane>: writes the brief, runs the one gpt-6.3-astra pass on the clay model"""
import sys, subprocess
from pathlib import Path
R = Path(__file__).resolve().parents[1]; W = R.parents[1]; P = sys.argv[1]
WHAT = {'corsair': ('XF-26 CORSAIR', 'a short twin-boom dogfighter with a big bubble canopy, an engine in each boom, 2 cannon pods and 2 light missiles under a straight wing, a captured alien impeller between the booms and a chevron tail', 'build_corsair.py', ''),
 'lancer': ('XF-27 LANCER', 'a torpedo carrier: long thin spine, one engine on the back, 4 torpedoes in two cradles, a point defence turret, small canted tail', 'build.py', ' `spine()`, `cradle()`, `tip()` and `rack()` are used by the Merlin too: keep their names and arguments.'),
 'merlin': ('XF-28 MERLIN', "a heavy torpedo carrier: the Lancer's body between two wing pairs, 6 torpedoes hung across both, armoured flanks", 'build.py', ' The body comes from `art/xo_slice7_air/lancer/src/build.py`: read it, do not change it.'),
 'contrail': ('XF-44 CONTRAIL', 'a late dogfighter: wings swept forward from the tail, captured alien panels, one glowing spine, 3 cannons and 1 missile', 'build.py', ''),
 'z1': ('XZ-1', 'a prototype interceptor: thin half disc with a captured saucer rim along the round front edge, no tail, two slot nozzles, 1 cannon, 1 missile', 'build.py', ''),
 'awacs': ('XE-19 AWACS', 'a flying radar: fat body, two propeller engines on a high straight wing, flat radar disc on a pylon, butterfly tail, no weapons', 'build.py', '')}[P]
t = (R/'common/refine.md').read_text('utf-8')
for k, v in (('@NAME@', WHAT[0]), ('@WHAT@', WHAT[1]), ('@FILE@', WHAT[2]), ('@EXTRA@', WHAT[3]), ('@P@', P)): t = t.replace(k, v)
b = R/P/'briefs'; b.mkdir(exist_ok=True); (b/'refine.md').write_text(t, 'utf-8'); c = f'art/xo_slice7_air/{P}/tmp/clay/'
sys.exit(subprocess.run([sys.executable, 'tools/art/codex_art.py', f'art/xo_slice7_air/{P}/briefs/refine.md', '--model', 'gpt-6.3-astra', '-i', *[c+f'{v}.png' for v in ('q', 'top', 'under', 'qb')], '--out', f'art/xo_slice7_air/{P}/briefs/refine.result.md'], cwd=W).returncode)
