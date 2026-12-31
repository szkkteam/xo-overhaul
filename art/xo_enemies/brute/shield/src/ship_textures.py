"""Shipping textures from Codex's set: metallic 0 like vanilla laser/plasma maps, smoothness x0.5, metal darker (glowing and red parts keep their colour).
  python ship_textures.py <version> <out stem>"""
import sys,os,numpy as np
from PIL import Image
S=os.path.dirname(os.path.abspath(__file__))+f'/../textures/brute_shield_{sys.argv[1]}_'
for d in('','damaged_'):
    L=lambda n,m:np.asarray(Image.open(S+d+n+'.png').convert(m)).astype(float); b=L('basecolor','RGB'); e=L('emission','RGB').max(2); m=L('metallic','RGBA')
    red=np.clip((b[...,0]-b[...,2]-25)/40,0,1); keep=np.maximum(np.clip(e/60,0,1),red)[...,None]; k=.62+.38*keep
    print(d or 'intact','metal sRGB median',np.median(b[keep[...,0]<.05],0),'->',np.median((b*k)[keep[...,0]<.05],0),'smoothness',m[...,3].mean().round(),'metallic',m[...,0].mean().round())
    m[...,:3]=0; m[...,3]*=.5; O=sys.argv[2]+'_'+d
    Image.fromarray((b*k).astype('uint8')).save(O+'basecolor.png'); Image.fromarray(m.astype('uint8'),'RGBA').save(O+'metallic.png')
    for n in('emission','ao'): Image.open(S+d+n+'.png').convert('RGB').save(O+n+'.png')
