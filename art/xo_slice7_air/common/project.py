"""python common/project.py : build project pictures 248x165 in vanilla's way (from above, nose right, no weapons, clear background, soft shadow) from the hangar pictures
-> <plane>/export/texture/strategy/ui/engineering/xo_air_<plane>.png, the same into mods/_xo_next, and project_sheet.png beside vanilla's"""
import sys, shutil
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from paint import *
MOD = R.parents[1]/'mods/_xo_next/texture/strategy/ui/engineering'; VAN = R/'common/tmp/vanilla/eng'; O = []
for p in ('corsair', 'lancer', 'merlin', 'contrail', 'z1', 'awacs'):
    f = np.asarray(Image.open(R/p/f'export/texture/strategy/ui/aircraft/portrait/normal/xo_{p}.png').convert('RGBA'), np.float32)/255; a = np.clip((f[..., 3]-.55)/.45, 0, 1); ys, xs = np.where(a > .5); f = np.dstack([f[..., :3]*a[..., None], a])[ys.min():ys.max()+1, xs.min():xs.max()+1]
    k = min(204/f.shape[1], 144/f.shape[0]); f = cv2.resize(f, (round(f.shape[1]*k), round(f.shape[0]*k)), interpolation=cv2.INTER_AREA); a = f[..., 3:]; c = f[..., :3]+(f[..., :3]-blur(f[..., :3], .8))*.55; c = np.clip(c/np.maximum(a, 1e-3), 0, 1)
    i = Image.fromarray((np.dstack([c, a])*255).round().astype(np.uint8), 'RGBA'); o = Image.new('RGBA', (248, 165), (0, 0, 0, 0)); o.paste(i, ((248-i.width)//2+1, (165-i.height)//2+1)); o = ground(o, (-4, -4), .55); q = R/p/f'export/texture/strategy/ui/engineering/xo_air_{p}.png'; q.parent.mkdir(parents=True, exist_ok=True); o.save(q, optimize=True); shutil.copy2(q, MOD/q.name); O.append((p, o)); print(p, o.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
O = O[:3]+[('vanilla Phantom', Image.open(VAN/'interceptor_tier2.png').convert('RGBA'))]+O[3:]+[('vanilla Angel', Image.open(VAN/'interceptor_tier1.png').convert('RGBA'))]
s = Image.new('RGB', (4*508, 2*370), (24, 26, 28)); d = ImageDraw.Draw(s); f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
for i, (n, o) in enumerate(O): x, y = i % 4*508+6, i//4*370+30; s.paste((52, 58, 62), (x, y, x+496, y+330)); b = o.resize((496, 330), Image.LANCZOS); s.paste(b, (x, y), b); d.text((x+4, y-28), n, font=f, fill=(230, 230, 222))
s.save(R/'project_sheet.png')
