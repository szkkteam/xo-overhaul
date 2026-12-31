"""Raw side views -> vanilla-framed icons + masks for the Division MK1 set, plus the review sheet.

  python art/xo_weapons_division/src/finish_icons.py [--install mods/xo_overhaul]

Raw = icons/raw/<id>.png: RGBA render (rifle) or generated image on flat #FF00FF (the rest).
Framing: the weapon is fitted into its vanilla peer's solid bbox (alpha > 128) and centred on it.
Halo/outline: alpha by distance from the shape, measured on 5 vanilla icons (docs' "alpha 3, 10 px" is too weak).
"""
import argparse, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, label

H = Path(__file__).resolve().parents[1]; ROOT = H.parents[1]
V = ROOT / 'reference/assets/texture/groundcombat/ui/item/weapon'
SETS = {  # id: (icon peer, mask peer)
    'pistol': ('accelerated_pistol', 'accelerated_pistol_mask'), 'smg': ('ballistic_smg', 'ballistic_smg_mask'),
    'rifle': ('accelerated_rifle', 'accelerated_rifle_mask'), 'shotgun': ('accelerated_shotgun', 'accelerated_shotgun_mask'),
    'sniper': ('accelerated_sniper', 'accelerated_sniper_mask'), 'heavy': ('accelerated_lmg', 'accelerated_lmg_mask'),
    'minigun': ('accelerated_lmg', 'accelerated_lmg_mask'), 'cannon': ('accelerated_lmg', 'accelerated_lmg_mask')}
HALO_D = [0, 1, 2, 3, 4, 6, 8, 12, 16, 20, 25, 30]
HALO_A = [255, 100, 31, 28, 26, 22, 19, 13, 7.5, 4, 1, 0]
TARGET = 88.0   # mean luminance of the solid area: rifle 94, vanilla accelerated line 77-83


def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(float)
    if a[..., 3].min() > 250:                       # generated on magenta: key and un-mix
        rgb = a[..., :3]
        m = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
        bg = np.median(np.concatenate([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3)]), 0)
        full = min(bg[0], bg[2]) - bg[1]
        assert full > 150, f'{p}: background is not magenta ({bg})'
        al = 1 - np.clip((m - 14) / (full * .92 - 14), 0, 1)
        c = (rgb - (1 - al[..., None]) * bg) / np.maximum(al, .05)[..., None]
        c = np.clip(c, 0, 255)
        c[..., 0] = np.minimum(c[..., 0], np.maximum(c[..., 1], c[..., 2]) + 60)      # keep ochre, drop spill
        spill = np.clip(np.minimum(c[..., 0], c[..., 2]) - c[..., 1], 0, None)
        c[..., 0] -= spill; c[..., 2] -= spill
        lab, n = label(al > .5)                     # drop specks
        if n > 1:
            sz = np.bincount(lab.ravel()); sz[0] = 0
            keep = np.isin(lab, np.where(sz > sz.max() * .002)[0])
            near = edt(~keep) < 4
            al = al * near
        a = np.dstack([c, al * 255])
    return a


def resize(a, w, h):                                # premultiplied, so keyed edges stay clean
    al = a[..., 3:] / 255
    chans = [Image.fromarray((x).astype(np.float32)).resize((w, h), Image.LANCZOS) for x in np.moveaxis(np.dstack([a[..., :3] * al, a[..., 3]]), 2, 0)]
    o = np.dstack([np.asarray(c) for c in chans]); al = np.clip(o[..., 3:], 0, 255)
    return np.dstack([np.clip(o[..., :3] / np.maximum(al / 255, 1e-3), 0, 255), al])


def solid_box(a, t=128):
    ys, xs = np.where(a[..., 3] > t); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def place(a, size, box):
    W, Hh = size; x0, y0, x1, y1 = box
    b = solid_box(a); a = a[b[1]:b[3], b[0]:b[2]]
    s = min((x1 - x0) / a.shape[1], (y1 - y0) / a.shape[0])
    w, h = max(1, round(a.shape[1] * s)), max(1, round(a.shape[0] * s))
    r = resize(a, w, h); out = np.zeros((Hh, W, 4))
    x, y = round((x0 + x1 - w) / 2), round((y0 + y1 - h) / 2)
    x, y = min(max(x, 0), W - w), min(max(y, 0), Hh - h)
    out[y:y + h, x:x + w] = r
    return out


def finish(i, raw, peer, mpeer, target=TARGET, frame=None):
    """raw (path or HxWx4 float array) -> icons/<i>.png + _mask.png in the peer's frame; target=None keeps brightness."""
    a = raw if isinstance(raw, np.ndarray) else load(raw)
    pv = np.asarray(Image.open(V / f'{peer}.png').convert('RGBA')); pm = np.asarray(Image.open(V / f'{mpeer}.png').convert('RGBA')) if mpeer else None
    size = (pv.shape[1], pv.shape[0]); box = solid_box(pv)
    box = (max(box[0], 6), max(box[1], 6), min(box[2], size[0] - 6), min(box[3], size[1] - 6))
    if frame:                                      # drawn at K px per icon px: keep that size, centred
        b = solid_box(a); w, h = (b[2] - b[0]) / frame, (b[3] - b[1]) / frame; box = ((size[0] - w) / 2, (size[1] - h) / 2, (size[0] + w) / 2, (size[1] + h) / 2)
        assert w <= size[0] - 4 and h <= size[1] - 4, (i, w, h)
    ic = place(a, size, box)
    al = ic[..., 3] / 255; s = al > .98; lum = ic[s][:, :3].mean()
    g = target / lum if target else 1
    ic[..., :3] = np.clip(ic[..., :3] * g, 0, 255)
    halo = np.interp(edt(ic[..., 3] < 128), HALO_D, HALO_A)     # black layer under the weapon
    ha = halo / 255; oa = al + ha * (1 - al)
    rgb = ic[..., :3] * (al / np.maximum(oa, 1e-6))[..., None]
    Image.fromarray(np.dstack([rgb, oa * 255]).round().astype(np.uint8), 'RGBA').save(H / f'icons/{i}.png')
    if mpeer:
        m = place(a, (pm.shape[1], pm.shape[0]), solid_box(pm, 60)); m[..., :3] = 255
        Image.fromarray(m.round().astype(np.uint8), 'RGBA').save(H / f'icons/{i}_mask.png')
    print(f'{i}: {size} solid={tuple(map(int, solid_box(ic)))} peer={tuple(map(int, solid_box(pv)))} raw lum {lum:.0f} gain {g:.2f}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ns = ap.parse_args()
    done = []
    for k, (peer, mpeer) in SETS.items():
        i = f'xo_division_{k}_mk1'; raw = H / f'icons/raw/{i}.png'
        if not raw.exists(): print('missing', raw); continue
        finish(i, raw, peer, mpeer, None if k == 'rifle' else TARGET)
        done.append((i, peer, mpeer))
    # review sheet: vanilla left, ours right, native pixels, masks x2
    rows = len(done); S = Image.new('RGBA', (1220, 30 + rows * 262), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    d.text((10, 8), 'VANILLA PEER', fill='white'); d.text((620, 8), 'DIVISION MK1', fill='white')
    for r, (i, p, mp) in enumerate(done):
        y = 30 + r * 262
        for x, ic, mk, n in ((10, V / f'{p}.png', V / f'{mp}.png', p), (620, H / f'icons/{i}.png', H / f'icons/{i}_mask.png', i)):
            im = Image.open(ic).convert('RGBA'); S.alpha_composite(im, (x, y))
            mm = Image.open(mk).convert('RGBA'); S.alpha_composite(mm, (x + 460, y + 226)); d.text((x, y + 232), n, fill=(200, 200, 200))
    S.convert('RGB').save(H / 'renders/mk1_icons_vs_vanilla.png')
    if ns.install:
        t = ROOT / ns.install / 'texture/groundcombat/ui/item/weapon'; t.mkdir(parents=True, exist_ok=True)
        for i, *_ in done:
            for sfx in ('', '_mask'): shutil.copy2(H / f'icons/{i}{sfx}.png', t / f'{i}{sfx}.png')
        print('installed', len(done), 'icons ->', t)


if __name__ == "__main__":
    main()
