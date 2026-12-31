"""The alien Lance and its clip: vanilla plasma sniper's grip half in old brass, a long split spike behind a hand guard in place of the barrel.
  python art/xo_slice6_icons/src/lance.py"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from mech_guns import *
from mag_pulse_extra import vanilla_gun
VREF = R / 'art/_reference/slice6/texture/groundcombat/ui/item'
BRS, DKB, COB, SMOKE = (136, 108, 58), (92, 72, 40), (104, 150, 255), (38, 40, 48)

def brass(c):                                            # red shell -> old brass, cyan light -> cobalt, rubber stays
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; red = np.clip((r - np.maximum(g, b) - 18) / 34, 0, 1)[..., None]; cy = np.clip((np.minimum(g, b) - r - 14) / 30, 0, 1)[..., None]
    v = (c[..., :1] * .72 + c.mean(2, keepdims=True) * .28) / 255; s = np.clip(v, 0, 1) ** 1.25 * 235; o = c * (1 - red) + s * np.array([.80, .64, .36]) * red; hi = c.max(2, keepdims=True) / 255
    return o * (1 - cy) + (np.array(COB) * hi * .9 + 255 * np.clip(hi - .8, 0, 1) * .9) * cy

def lance():
    g = vanilla_gun('alien_plasma_sniper', brass); a = np.asarray(g.im).copy(); X, _ = g.xy(272, 0); a[:, :X, 3] = 0; g.im = Image.fromarray(a, 'RGBA'); y = 82
    q = Gun((560, 224))                                  # behind the grip half
    q.shape(box_pts(20, y - 2, 300, y + 3), (20, 22, 30), bevel=.8); q.light(6, y - 1.6, 276, y + 1.6, col=COB, halo=5, core=.8)
    q.shape([(2, y - 2), (120, y - 11), (290, y - 19), (290, y - 4), (60, y - 3.4)], BRS, bevel=2.6, mottle=.04); q.shape([(2, y + 2), (60, y + 3.4), (290, y + 4), (290, y + 19), (120, y + 11)], DKB, bevel=2.6, mottle=.04)
    for x, h in ((74, 14), (118, 18), (162, 22)):        # three field rings, growing to the hand
        q.shape([(x + 3, y - h), (x + 15, y - h), (x + 11, y + h), (x - 1, y + h)], SMOKE, bevel=2, mottle=.03); q.shape([(x + 5, y - h - 4), (x + 12, y - h - 4), (x + 12, y - h + 4), (x + 5, y - h + 4)], BRS, bevel=1.4); q.light(x + 3, y - 3.4, x + 10, y + 3.4, col=COB, halo=2.4, core=.6)
    g.im = Image.alpha_composite(q.im, g.im)
    for s, col, l in ((-1, BRS, 1), (1, DKB, .95)):          # hand guard: two swept wings
        g.shape([(196, y + s * 5), (232, y + s * 24), (262, y + s * 62), (286, y + s * 68), (296, y + s * 40), (300, y + s * 6)], col, bevel=4, mottle=.04, light=l)
        g.recess([(222, y + s * 12), (244, y + s * 26), (266, y + s * 52), (280, y + s * 56), (286, y + s * 34), (288, y + s * 12)], mul=.62); [g.slot(min(238 + i * 15, 999), y + s * (18 + i * 6) - 4, 244 + i * 15, y + s * (18 + i * 6) + 4, slant=-3 * s) for i in range(3)]; g.dot(283, y + s * 61, 1.5)
    g.shape([(262, y - 13), (308, y - 13), (314, y), (308, y + 13), (262, y + 13), (254, y)], SMOKE, bevel=2.6, mottle=.03); g.slot(268, y - 5, 302, y + 5); g.light(270, y - 3.4, 300, y + 3.4, col=COB, halo=3, core=.6)
    return g

def clip():                                              # one long charge spike in a brass claw
    g = Gun((112, 224)); y = 56
    g.shape([(30, 78), (82, 78), (86, 92), (80, 104), (32, 104), (26, 92)], SMOKE, bevel=3, mottle=.03); g.shape([(38, 84), (74, 84), (74, 98), (38, 98)], DKB, bevel=2); [g.slot(43 + i * 9, 87, 48 + i * 9, 95) for i in range(3)]
    g.shape([(56, 6), (66, 34), (68, 82), (44, 82), (46, 34)], (28, 30, 40), bevel=2.4); g.light(0, 0, 0, 0, col=COB, halo=4, core=.7, pts=[(56, 14), (61, 36), (61.5, 76), (50.5, 76), (51, 36)])
    for s in (-1, 1): g.shape([(56 + s * a, b) for a, b in ((8, 80), (26, 82), (30, 66), (24, 42), (13, 22), (15, 44), (12, 60))], BRS, bevel=3, mottle=.04, light=1 if s < 0 else .84); g.bolt(56 + s * 21, 72, 2.4, SMOKE)
    g.shape([(42, 52), (70, 52), (72, 60), (40, 60)], BRS, bevel=2, mottle=.03); return g

if __name__ == '__main__':
    one('alien_lance', lance, 'alien_plasma_sniper', 'laser_sniper_mask'); one('alien_lance_clip', clip, '../ammo/ammo_gauss_sniper', None)
