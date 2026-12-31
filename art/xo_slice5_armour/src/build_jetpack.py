"""Steel-grey variant of the vanilla jetpack for the Sentinel line (material `jetpack`, 1024 px). python build_jetpack.py"""
import numpy as np
from PIL import Image
from s5 import *

a = np.array(Image.open(TMP/'jetpack_MainTex.png').convert('RGBA'), np.float32)
rgb, alpha = a[..., :3], a[..., 3]
lum = rgb@np.array([.299, .587, .114], np.float32)
sat = (rgb.max(-1)-rgb.min(-1))/np.maximum(rgb.max(-1), 1)
out = lum[..., None]*np.array([.90, .97, 1.07], np.float32)
# the orange lamps and marks turn a muted cold blue
m = np.clip((sat-.45)/.2, 0, 1)*((rgb[..., 0] > rgb[..., 2]*1.6) & (rgb[..., 0] > 70))
out += (np.clip(lum[..., None]/95, .4, 1.4)*np.array([92, 160, 188], np.float32)-out)*m[..., None]
(OUT/'xo_jetpack_steel').mkdir(parents=True, exist_ok=True)
Image.fromarray(np.dstack([np.clip(out, 0, 255), alpha]).astype(np.uint8), 'RGBA').save(OUT/'xo_jetpack_steel/xo_jetpack_steel_clr.png', optimize=True)
print('jetpack')
