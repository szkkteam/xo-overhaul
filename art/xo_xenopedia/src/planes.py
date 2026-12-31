"""The slice 7 aircraft at the full size of their painter (three times the hangar portrait) -> tmp/raw/plane_<name>.png.   python art/xo_xenopedia/src/planes.py [z1 awacs corsair contrail merlin lancer]"""
import importlib.util, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; A = H.parent; todo = sys.argv[1:] or ['z1', 'awacs', 'corsair', 'contrail', 'merlin', 'lancer']; sys.path.insert(0, str(A / 'xo_slice7_air/common'))
HOME = H; from paint import *
for n in todo:                                            # as body() in common/pictures.py
    sys.argv = ['x', n]; sp = importlib.util.spec_from_file_location('scheme_' + n, A / f'xo_slice7_air/{n}/src/paint.py'); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S); p = Paint(n); S.lines(p); S.coat(p); lab = cv2.connectedComponents(((p.panel < .3) & ~p.drop & ~p.seam & p.a).astype(np.uint8), connectivity=4)[1]; v = np.random.default_rng(4).uniform(-.55, .55, lab.max() + 1); v[0] = 0; p.cells += blur(v[lab].astype(np.float32), 1); p.finish()
    im = Image.fromarray(shrink(p.rgb, p.a, 1), 'RGBA'); im = im.crop(im.getbbox()); im.save(HOME / f'tmp/raw/plane_{n}.png'); print(n, im.size, flush=True); del p
