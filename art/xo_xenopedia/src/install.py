"""Put the page pictures into the working mod and connect them.   python art/xo_xenopedia/src/install.py [--write] [--grey] [--mod _xo_next]
Copies pages/<research id>.png to texture/strategy/ui/research/, the place where tools/xo_pages.py takes a finished page as it is (no later `gen --pages` replaces it), then writes the
Xenopedia pages exactly as `xo_tree.py gen <mod> --slice 9 --pages` does, without the research projects. Our machines stand in the game's hangar (accepted 2026-12-23); --grey: on the grey ground of the other pages."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; sys.path.insert(0, str(R / 'tools')); import xo_pages as P, xo_tree as X
import numpy as np; from PIL import Image
def light(p, q):                                          # painted parts in even colour values: a quarter smaller, nothing to see (1 of 255); the plain ground keeps its fine steps
    a = np.asarray(Image.open(p).convert('RGB')).astype(int); g = np.median(np.concatenate([a[:, :24], a[:, -24:]], 1), 1)[:, None]; o = np.abs(a - g).max(2, keepdims=True) > 5; Image.fromarray(np.where(o, np.minimum((a + 1) // 2 * 2, 254), a).astype(np.uint8)).save(q, optimize=True)
name = sys.argv[sys.argv.index('--mod') + 1] if '--mod' in sys.argv else '_xo_next'; W = '--write' in sys.argv
if name.startswith('_xo_slice') or name == 'xo_overhaul' or name in X.FROZEN: sys.exit(f'{name} is frozen')
M = R / 'mods' / name; D = M / P.PICTURES; src = {p.name: p for p in (H / 'pages').glob('*.png')}
if '--grey' not in sys.argv: src |= {p.name: p for p in (H / 'hangar').glob('*.png')}
ids = P.research_ids(M); bad = [n for n in src if n[:-4] not in ids]; mine = H / 'installed.json'; old = set(json.loads(mine.read_text())) if mine.exists() else set(); clash = [n for n in src if (D / n).exists() and n not in old]
print(f'{len(src)} pages, unknown {bad}, files of somebody else {clash}')
if bad or clash: sys.exit(1)
if W:
    for n, p in src.items(): light(p, D / n)
    mine.write_text(json.dumps(sorted(src), indent=1)); pages, pics, gaps = P.plan(X.rows(9), ids, [M])
    if gaps: sys.exit(str(gaps))
    before = {k: (M / k).read_text(encoding='utf-8') if (M / k).exists() else '' for k in pages}; made = pages | P.vanilla_texts(); same = [k for k in made if (M / k).exists() and (M / k).read_text(encoding='utf-8') == X.as_text(made[k])]
    P.write(M, made, pics); live = ''.join(k.read_text(encoding='utf-8', errors='ignore') for k in (M / 'template/strategy').rglob('*.*')); idle = [q for q in D.glob('xo_page_*.png') if q.stem not in live]; [q.unlink() for q in idle]; print('small icon pages no longer used, deleted:', len(idle)); ch = [k for k in pages if before[k] != X.as_text(pages[k])]; other = [k for k in ch if Path(k).stem + '.png' not in src]; print(len(pages), 'pages,', len(pics), 'pictures from icons; pages changed', len(ch), 'of these not by a new picture', other, '; unchanged files', len(same), 'of', len(made))
