"""Raw picture layers of one plane from straight above, nose to the right, for common/paint.py.
sh common/pass.sh <plane> [set] [samples]     set: body (default, without loads) or cons (also without the parts in HIDE_CONS of src/paint.py)
-> <plane>/tmp/pass/<set>_{info,nrm,lit,met,gls}.png, SS x the hangar canvas, cropped to the visible box; fit.json: scale and shift on the 1536x864 canvas"""
import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)       # below normal: the user may be playing
import sys, os, json, math, re, importlib.util
C = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, C)
from kit import *
argv = sys.argv[sys.argv.index('--')+1:]; NAME = argv[0]; SET = argv[1] if len(argv) > 1 else 'body'; SPP = int(argv[2]) if len(argv) > 2 else 96
SS = 3; W, H = 1536, 864; BOX = (200, 77, 1240, 767); SH = 16     # canvas, allowed box (code.md), reach of the ground shadow to the upper left
ROOT = os.path.join(os.path.dirname(C), NAME); OUT = os.path.join(ROOT, 'tmp/pass'); os.makedirs(OUT, exist_ok=True)
[bpy.data.objects.remove(x) for x in list(bpy.data.objects)]
sp = importlib.util.spec_from_file_location('plane', os.path.join(ROOT, 'src/build.py')); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A); o = A.build(); bpy.context.view_layer.update(); sc = bpy.context.scene
body = {n: x for n, x in o.items() if not n.startswith('loads')}; [setattr(x, 'hide_render', True) for n, x in o.items() if n.startswith('loads')]
dg = bpy.context.evaluated_depsgraph_get(); pts = []
for x in body.values(): m = x.evaluated_get(dg).to_mesh(); pts += [x.matrix_world@v.co for v in m.vertices]
lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]; L, SP = hi[1]-lo[1], hi[0]-lo[0]
s = min((BOX[2]-BOX[0]-SH-8)/L, (BOX[3]-BOX[1]-SH-6)/SP); cx, cy = 740+SH/2, 422+SH/2       # middle of the plane; with its shadow the picture sits on (740, 422)
fit = {'px_per_m': s, 'cx': cx, 'cy': cy, 'mid_y': (lo[1]+hi[1])/2, 'mid_x': (lo[0]+hi[0])/2, 'z': [lo[2], hi[2]], 'ss': SS, 'box': BOX, 'parts': sorted(o)}; json.dump(fit, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1); print('FIT', s, L, SP)
if SET == 'cons':
    t = open(os.path.join(ROOT, 'src/paint.py'), encoding='utf-8').read(); m = re.search(r'^HIDE_CONS\s*=\s*(\[.*?\])', t, re.M | re.S)
    for n in eval(m.group(1)) if m else []: o[n].hide_render = True
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = W/s; cam.data.clip_end = 100
# picture right = -Y (nose), picture up = +X (the plane's left)
px = lambda x, y: (cx-(y-fit['mid_y'])*s, cy-(x-fit['mid_x'])*s)
cam.matrix_world = M(((0, 1, 0, fit['mid_x']+(cy-H/2)/s), (-1, 0, 0, fit['mid_y']+(cx-W/2)/s), (0, 0, 1, 40), (0, 0, 0, 1)))
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W*SS, H*SS; r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x = BOX[0]/W, BOX[2]/W; r.border_min_y, r.border_max_y = 1-BOX[3]/H, 1-BOX[1]/H
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; r.film_transparent = True; r.threads_mode = 'FIXED'; r.threads = 6
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: p.compute_device_type = t; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'; print('GPU', t); break
        except Exception: pass
except Exception as e: print('CPU', e)
def node(m): m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return t, t.nodes.new('ShaderNodeOutputMaterial')
def flat_mat(t, out, src): e = t.nodes.new('ShaderNodeEmission'); t.links.new(src, e.inputs[0]); t.links.new(e.outputs[0], out.inputs[0])
for i, x in enumerate(sorted(o)): o[x].pass_index = i+1
def setup(mode):
    for i, n in enumerate(MATS):
        t, out = node(bpy.data.materials.get(n) or bpy.data.materials.new(n)); N = t.nodes.new
        if mode == 'info':         # R = material, G = part, B = height
            c = N('ShaderNodeCombineXYZ'); c.inputs[0].default_value = (i+1)/32; ob = N('ShaderNodeObjectInfo'); d = N('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = 64; t.links.new(ob.outputs['Object Index'], d.inputs[0]); t.links.new(d.outputs[0], c.inputs[1])
            g = N('ShaderNodeNewGeometry'); q = N('ShaderNodeSeparateXYZ'); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value = fit['z']; t.links.new(g.outputs['Position'], q.inputs[0]); t.links.new(q.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], c.inputs[2]); flat_mat(t, out, c.outputs[0])
        elif mode == 'nrm':
            g = N('ShaderNodeNewGeometry'); v = N('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = (.5, .5, .5); v.inputs[2].default_value = (.5, .5, .5); t.links.new(g.outputs['Normal'], v.inputs[0]); flat_mat(t, out, v.outputs[0])
        else:
            b = N('ShaderNodeBsdfPrincipled'); t.links.new(b.outputs[0], out.inputs[0]); b.inputs['Base Color'].default_value = (.5, .5, .5, 1) if mode == 'lit' else (.9, .9, .9, 1); b.inputs['Metallic'].default_value = 0 if mode == 'lit' else 1; b.inputs['Roughness'].default_value = {'lit': .8, 'met': .36, 'gls': .07}[mode]
            if mode == 'lit': b.inputs['Specular IOR Level'].default_value = .15
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
lights = []
def sun(rot_from, en, ang):    # light comes from this direction
    l = bpy.data.lights.new('s', 'SUN'); l.energy = en; l.angle = math.radians(ang); q = bpy.data.objects.new('s', l); q.rotation_euler = V(rot_from).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(q); lights.append(q)
sun((-.55, -.50, 1.0), 2.3, 6); sun((.8, .3, .7), .35, 40)      # key from the lower right of the picture, as in the vanilla hangar pictures
def area(co, size, en):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = en; q = bpy.data.objects.new('a', l); q.location = co; q.rotation_euler = V(co).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(q); lights.append(q)
area((-9, -4, 13), (3, 14), 3200); area((8, -2, 15), (1.6, 12), 1100); area((0, -14, 9), (10, 2), 900)
def render(mode):
    setup(mode); raw = mode in ('info', 'nrm'); sc.cycles.samples = 1 if raw else SPP; sc.cycles.use_denoising = not raw; sc.cycles.denoising_use_gpu = True; sc.cycles.use_adaptive_sampling = not raw; sc.cycles.filter_width = .01 if raw else 1.2; sc.cycles.pixel_filter_type = 'BOX' if raw else 'BLACKMAN_HARRIS'
    sc.view_settings.view_transform = 'Raw' if raw else 'Standard'; bg.inputs[0].default_value = (.80, .88, 1, 1); bg.inputs[1].default_value = {'lit': .85, 'met': .30, 'gls': .16}.get(mode, 0)
    for i, l in enumerate(lights): l.hide_render = raw or (mode == 'lit') != (i < 2)
    r.filepath = os.path.join(OUT, f'{SET}_{mode}.png'); bpy.ops.render.render(write_still=True)
for m in ('info', 'nrm', 'lit', 'met', 'gls'): render(m)
print('DONE')
