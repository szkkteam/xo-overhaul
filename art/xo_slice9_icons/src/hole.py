"""A hot approaching limb and a much dimmer counter-image of the accretion disc."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
RAMP = np.array([0, .10, .28, .50, .74, 1.0]), np.array([(7, 6, 9), (30, 11, 13), (98, 30, 26), (188, 86, 58), (246, 190, 148), (255, 250, 244)], float)
def hole(w, h, r, at=None, turn=0.0, reach=2.3, grid=.26, S=3):
    """w x h pixels, r = radius of the black disc; turn = degrees the band is turned (counter-clockwise); reach = length of the band in r."""
    cx, cy = at or (w / 2, h / 2); y, x = np.mgrid[0:h * S, 0:w * S].astype(np.float32); x = ((x + .5) / S - cx) / r; y = (cy - (y + .5) / S) / r; t = np.radians(turn); X = x * np.cos(t) + y * np.sin(t); Y = -x * np.sin(t) + y * np.cos(t); R = np.hypot(X, Y) + 1e-4
    def q(d, width):
        return np.exp(-(d / width) ** 2)

    angle = np.arctan2(Y, X)
    limb = np.clip(.51 - .43 * X / R + .23 * Y / R, .12, 1)
    # The far side curves up over the shadow. Streams diverge at the hot
    # shoulder and converge again on the receding side.
    arc = np.hypot(X + .075, (Y + .07) * np.where(Y > -.07, 1.08, 1.21))
    spread = .66 + .42 * limb + .12 * np.sin(3 * angle)
    filaments = np.zeros_like(R)
    for j, (offset, width, gain) in enumerate(((.0, .057, .86), (.105, .027, .60),
                                             (.19, .036, .38), (.31, .018, .32),
                                             (.43, .025, .17))):
        d = arc - 1.22 - spread * offset - .024 * np.sin(3 * angle + j)
        filaments += gain * q(d, width) * (.79 + .21 * np.cos(j * 3 + angle * 5))
    halo = grid * q(arc - 1.31, .34) + .11 * q(R - 1.24, .53)
    lens = (filaments + halo) * limb * np.clip(1 + .43 * Y / R, .38, 1.15)
    lens += q(R - 1.019, .040) * (.29 + .59 * limb)
    # A thin, foreshortened foreground stream with two trailing threads.
    u = Y + .16 - .085 * X - .11 * np.tanh(X + .6) + .068 * X**2
    fade = np.clip(1 - (np.abs(X) - .88) / reach, 0, 1) ** 1.32
    beam = np.clip(.87 - .33 * X, .31, 1.31) * fade
    thickness = .043 + .038 * q(X + 1.14, .55)
    stream = (.98 * q(u, thickness) + .26 * q(u, thickness * 3.2)
              + .44 * q(u - .093 - .028 * X, .020)
              + .32 * q(u + .10 - .048 * X, .024)) * beam
    I = np.clip(np.where(R < .978, 0, lens) + stream, 0, 1)
    c = np.stack([np.interp(I, RAMP[0], RAMP[1][:, i]) for i in range(3)], -1)
    c = c.reshape(h, S, w, S, 3).mean((1, 3)); return c, I.reshape(h, S, w, S).mean((1, 3))
def glow(rgb, I, s, power=.5): return np.clip(rgb + np.array([255, 128, 92]) * (gf(I, s) * power)[..., None], 0, 255)
def patch(w, h, r, mask, **k):                            # RGBA with a given mask (h x w, 0..1)
    c, I = hole(w, h, r, **k); c = glow(c, I, r * .25, .13); c *= (1 - .75 * np.exp(-np.maximum(0, _d(mask)) / (r * .10)))[..., None]; return Image.fromarray(np.dstack([c, mask * 255]).clip(0, 255).astype(np.uint8), 'RGBA')
def _d(m):
    from scipy.ndimage import distance_transform_edt as edt
    return edt(np.pad(m > .5, 1))[1:-1, 1:-1]
