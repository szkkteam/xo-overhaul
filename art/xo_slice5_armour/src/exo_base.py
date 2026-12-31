"""Shared base of the Sentinel line on the exosuit: regions, materials (cloth, plate, wear, dirt), save.
Each suit has its own build_<name>.py with its palette and markings."""
from PIL import ImageFilter
from s5 import *
from paint import *
import paint

paint.J = json.loads((TMP/'joints_exo.json').read_text())
OFFWHITE = C(190, 188, 180)
CHIP = C(158, 160, 162)
DUST = C(96, 82, 62)

def img(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def flt(a, f): return np.array(img(a).filter(f), np.float32)

class Suit:
    def __init__(self, plate, under):
        t = self.t = Tex(TMP/'exo_d.png', 'exo')
        # the vanilla bolt holes read as speckles on a light suit: fill small round dark spots, keep the thin grooves
        closed = flt(flt(t.lum, ImageFilter.MaxFilter(21)), ImageFilter.MinFilter(21))
        holes = flt(flt(((closed-t.lum) > 9)*255, ImageFilter.MinFilter(7)), ImageFilter.MaxFilter(11))/255
        lum = self.lum = t.lum+(closed-t.lum)*np.clip(flt(holes*255, ImageFilter.GaussianBlur(1.5))/255, 0, 1)
        y, ax, z = self.y, self.ax, self.z = t.y, t.ax, t.z
        self.x = t.x
        self.orange = (t.hue < 35)*smooth(.6, .75, t.sat)*smooth(.2, .32, t.val)
        self.patch = smooth(30, 36, t.hue)*(1-smooth(55, 62, t.hue))*smooth(.45, .6, t.sat)
        green = smooth(55, 65, t.hue)*(1-smooth(175, 195, t.hue))*smooth(.06, .12, t.sat)*smooth(7, 15, lum)*(1-self.patch)
        green = np.clip(green+holes*(flt(green*255, ImageFilter.GaussianBlur(9))/255 > .5), 0, 1)
        self.plate = flt(flt(green*255, ImageFilter.MedianFilter(7)), ImageFilter.GaussianBlur(.8))/255
        self.cloth = (1-self.plate)*(1-self.orange)*(1-self.patch)
        near = flt(lum, ImageFilter.GaussianBlur(4))   # of the filled map, or every closed hole keeps a bright ring
        self.edge = np.clip((lum-near-2)/9, 0, 1)*smooth(25, 50, lum)
        self.shade = np.clip(lum/np.maximum(t.local, 8), .6, 1.5)
        self.ue, self.de = seg(t.m, joint('UpperArm'), joint('Forearm'))
        self.uf, self.df = seg(t.m, joint('Forearm'), joint('Hand'))
        self.front = z > .02
        self.head = (y > 1.09)*(ax < .1)*1.0
        self.PLATE = plate
        # undersuit: dark, flat and matte, only its folds and a fine weave; plates: painted metal with shading
        weave = 1+(noise(2, 71)-.5)*.16
        t.paint(under*(np.clip(lum/30, .45, 1.6)**.7*weave)[..., None], self.cloth)
        t.paint(plate*np.clip(lum/36, .35, 1.75)[..., None], self.plate)
        t.paint(plate*.92*np.clip(lum/80, .45, 1.35)[..., None], self.orange*(1-self.head))

    def pale(self, mask, col=OFFWHITE):
        self.t.paint(col*np.clip(self.lum/37, .68, 1.16)[..., None], mask*self.plate)

    def wear(self, col=CHIP, amount=.7):
        """worn rims: along the raised ridges and the border of every plate, broken into chips, plus few scratches"""
        rim = np.clip(self.plate-flt(self.plate*255, ImageFilter.MinFilter(7))/255, 0, 1)
        chips = smooth(.35, .7, noise(16, 73))
        self.t.paint(col, np.clip(self.edge*self.plate*.6+rim*.8, 0, 1)*(.35+.65*chips)*amount)
        self.t.paint(col, self.plate*smooth(.84, .94, noise(2, 75))*smooth(.66, .82, noise(32, 77))*.3*amount)

    def dirt(self, strength=1.0):
        y = self.y
        patchy = .45+.55*smooth(.3, .75, noise(32, 79)*.6+noise(8, 81)*.4)
        boots = (1-smooth(.09, .26, y))*.62
        knees = band(y, .325, .425, .03)*(self.z > 0)*(self.ax < .2)*.42
        self.t.paint(DUST*np.clip(self.lum/40, .5, 1.4)[..., None], self.t.body*np.maximum(boots, knees)*patchy*strength)

    def visor(self, col, hot):
        lens = self.orange*self.head
        self.t.paint(np.clip(col*(.55+.55*np.clip(self.lum/90, 0, 1.3))[..., None], 0, 255), lens)
        self.t.paint(hot, lens*smooth(100, 135, self.lum)*.7)

    def line(self, where, dist, col, width=.0042):
        """a thin painted light line in a dark groove"""
        self.t.paint(self.t.out*.3, where*(1-smooth(width*2, width*2.4, dist)))
        self.t.paint(col, where*(1-smooth(width, width*1.3, dist)))

    def save(self, name):
        t = self.t
        out = t.out*(.97+.06*noise(32, 83))[..., None]
        (OUT/name).mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.dstack([np.clip(out, 0, 255).astype(np.uint8), t.alpha]), 'RGBA').save(OUT/name/f'{name}_exosuit_clr.png', optimize=True)
        print(name)
