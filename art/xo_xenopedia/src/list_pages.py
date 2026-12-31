"""Every Xenopedia page of ours with the size of its source picture -> pages.csv.   python art/xo_xenopedia/src/list_pages.py"""
import csv, json, sys
from pathlib import Path
from PIL import Image
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; sys.path.insert(0, str(R / 'tools')); import xo_pages as P, x2, xo_tree as x
M = R / 'mods/_xo_next'; rows = x.rows(9); ids = P.research_ids(M); pages, pics, gaps = P.plan(rows, ids, [M]); out = []
for r in rows:
    k = f"{P.PAGES}/{r['id']}.json"
    if k not in pages: continue
    ref = next(c['$content'] for c in pages[k]['asset']['_components'] if c['$t'] == 'Portrait'); rel = 'texture/strategy/' + ref.split('-::-')[1]; f = pics.get(rel) or ((M / rel) if (M / rel).exists() else None); kind = 'icon' if rel in pics else 'painted' if f and Path(f).name.startswith(r['id']) else 'same as another page' if f else 'vanilla'
    if f:
        im = Image.open(f).convert('RGBA'); b = im.getchannel('A').point(lambda v: 255 * (v > 60)).getbbox(); s = (b[2] - b[0], b[3] - b[1])
    out.append([r['id'], r['slice'], r['name'], P.category(r), kind, Path(f).relative_to(M).as_posix() if f else ref.split('/')[-1], f'{im.width}x{im.height}' if f else '1500x1750', f'{s[0]}x{s[1]}' if f else '1500x1750', max(s) if f else 1500])
csv.writer(open(H / 'pages.csv', 'w', newline='', encoding='utf-8')).writerows([['id', 'slice', 'title', 'category', 'kind', 'source', 'file size', 'solid part', 'longest side']] + out)
print(len(out), 'pages; gaps', gaps[:3])
for o in sorted(out, key=lambda o: (o[4], o[3], o[8])): print('%-26s s%s %-9s %-26s %-9s %4d %s' % (o[0], o[1], o[4][:8], o[3], o[7], o[8], o[5].split('/ui/')[-1]))
