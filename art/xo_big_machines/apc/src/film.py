"""The two films, played with the clips of mastiff_rig.blend.  blend -b --python src/film.py -- <fire|ramp> [every nth frame] [size]  -> tmp/film_<name>/####.png ; then python src/film_gif.py <name>"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage as T
from stage import *
a = sys.argv[sys.argv.index('--')+1:]; NAME = a[0]; STEP = int(a[1]) if len(a) > 1 else 1; W = int(a[2]) if len(a) > 2 else 760; FPS = 15; OUT = os.path.join(ROOT, 'tmp', 'film_'+NAME); ONLY = [int(q) for q in a[3].split('-')] if len(a) > 3 else None; os.makedirs(OUT, exist_ok=True); ONLY or [os.remove(f) for f in glob.glob(OUT+'/*.png')]      # 4th argument 126-140 = only these frames
sc, o, cam = setup(blend='mastiff_rig.blend', samples=20); rig = o['mastiff_rig']; grid(); R = .56*K; SPEED = 2*math.pi*R; ACT = {x.name: x for x in bpy.data.actions}
curves = lambda a: a.fcurves if hasattr(a, 'fcurves') else [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
CV = {n: [(c.data_path, c.array_index, c) for c in curves(x)] for n, x in ACT.items()}; rig.animation_data.action = None
def ease(t): t = min(max(t, 0), 1); return t*t*(3-2*t)
def play(*q):          # (clip, seconds, bones or None): sets the pose, a later clip only drives its bones
    for n, t, bones in q:
        for p, i, c in CV[n]:
            b = p.split('"')[1]
            if bones is None or b in bones: getattr(rig.pose.bones[b], p.rsplit('.', 1)[1])[i] = c.evaluate(t*30)
def light(n, col, r): l = bpy.data.lights.new(n, 'POINT'); l.color = col; l.energy = 0; l.shadow_soft_size = r; x = bpy.data.objects.new(n, l); sc.collection.objects.link(x); return x
def glow(n, c, st): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = st; b.inputs['Specular IOR Level'].default_value = 0; return m
def star(n, ln, w, m):          # muzzle flash: crossed blades and a cone along local Z
    bm = new()
    for k in range(6): bm = join(bm, blade(k*math.pi/3, ln*(1 if k % 2 else .6), w)) if k else blade(0, ln*.6, w)
    x = obj(n, bm); x.data.materials.append(m); x.hide_render = True; return x
def ball(n, m):          # soft fire ball, long along Z, fading to the rim
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); x = bpy.context.object; x.name = n; bpy.ops.object.shade_smooth()
    for v in x.data.vertices: v.co = V((v.co.x*(.17+.05*math.sin(5*math.atan2(v.co.y, v.co.x))), v.co.y*(.17+.05*math.sin(5*math.atan2(v.co.y, v.co.x))), .50+.55*v.co.z)); v.co.x *= .55+.45*min(v.co.z, .7)/.7; v.co.y *= .55+.45*min(v.co.z, .7)/.7
    m = m.copy(); x.data.materials.append(m); mr = soft(m, 1.0); mr.inputs['From Min'].default_value = .97; mr.inputs['From Max'].default_value = .12; nt = m.node_tree; cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements      # hot core, orange rim
    e[0].position, e[0].color = .10, (1, .97, .78, 1); e[1].position, e[1].color = .85, (.95, .30, .05, 1); k = e.new(.45); k.color = (1, .70, .25, 1); nt.links.new(next(n for n in nt.nodes if n.type == 'LAYER_WEIGHT').outputs['Facing'], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Emission Color']); x.hide_render = True; return x
def soft(m, top):
    m.surface_render_method = 'BLENDED'; nt = m.node_tree; lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = 1; mr.inputs['From Max'].default_value = .30; mr.inputs['To Max'].default_value = top; nt.links.new(lw.outputs['Facing'], mr.inputs['Value']); nt.links.new(mr.outputs[0], nt.nodes['Principled BSDF'].inputs['Alpha']); return mr
def join(a, b): m = bpy.data.meshes.new('t'); b.to_mesh(m); a.from_mesh(m); return a
def blade(an, ln, w):
    bm = new(); c, s = math.cos(an), math.sin(an); v = [bm.verts.new(p) for p in ((0, 0, 0), (c*w, s*w, ln*.35), (0, 0, ln), (-c*w, -s*w, ln*.35), (c*w*2.2, s*w*2.2, ln*.12))]; bm.faces.new((v[0], v[4], v[1])); bm.faces.new((v[0], v[1], v[2])); bm.faces.new((v[0], v[2], v[3])); return bm
def shoot(frame):
    if ONLY and not ONLY[0] <= frame <= ONLY[1]: return
    sc.render.filepath = os.path.join(OUT, f'{frame:04d}.png'); bpy.ops.render.render(write_still=True)
sc.render.resolution_x, sc.render.resolution_y = W, int(W*.62)
if NAME == 'fire':
    look(cam, 40, 23, (.10, -.28, .60), dist=7.9, lens=48); yel = glow('fl', (1, .78, .36), 1.0); org = glow('fo', (1, .50, .14), 1.0); smoke = material('smoke', (.42, .41, .39)); smoke.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0; smoke.surface_render_method = 'BLENDED'; nt = smoke.node_tree; lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = 1; mr.inputs['From Max'].default_value = .25; nt.links.new(lw.outputs['Facing'], mr.inputs['Value']); nt.links.new(mr.outputs[0], nt.nodes['Principled BSDF'].inputs['Alpha'])
    fm, fb = star('f_mg', .42, .045, yel), ball('f_main', yel); fo = ball('f_out', org); lt = light('flash', (1, .72, .38), .15); tr = obj('tracer', box(-.011, .011, -.011, .011, 0, 1.0)); tr.data.materials.append(yel); tr.hide_render = True
    puffs = []
    import random; rnd = random.Random(3)
    for k in range(20): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); q = bpy.context.object; bpy.ops.object.shade_smooth(); q.data.materials.append(smoke); puffs.append((q, V((rnd.uniform(-.20, .20), rnd.uniform(-.12, .20), rnd.uniform(.05, .95))), rnd.uniform(.8, 1.7)))
    t1 = 1.6; D0 = SPEED*(t1+.5); tS = t1+1.4; SW = 3.2; tB = tS+.2+SW; tM = tB+1.8+.15; END = tM+1.7
    for f in range(0, int(END*FPS), STEP):
        t = f/FPS; idle = ('idle', t % 2, None)
        if t < t1: play(('drive', t % 1, None)); y = D0-SPEED*t
        elif t < tS: u = min(t-t1, 1); play(('drive_stop', t-t1, None)); y = SPEED*.5*(1-u)**2
        else: y = 0; play(idle, *([('turret_sweep', (t-tS-.2)/SW*4, None)] if tS+.2 <= t < tB else [('mg_burst', t-tB, None)] if tB <= t < tB+1.8 else [('main_gun', min(t-tM, 1.6), None)] if t >= tM else []))
        rig.location.y = y; bpy.context.view_layer.update(); mu, mg = o['muzzle_main'].matrix_world, o['muzzle_mg'].matrix_world
        def aim(x, m, s, spin): x.matrix_world = M.Translation(m.translation)@M.Rotation(math.radians(90), 4, 'X')@M.Rotation(spin, 4, 'Z')@M.Scale(s, 4); x.hide_render = False
        for x in (fm, fb, fo, tr): x.hide_render = True
        lt.data.energy = 0; tb, tm = t-tB, t-tM-4/30
        if .33 <= tb <= 1.33: aim(fm, mg, rnd.uniform(.65, 1.15), rnd.uniform(0, 6)); lt.location = mg.translation+V((0, -.25, .05)); lt.data.energy = rnd.uniform(3, 7); aim(tr, mg, 1, 0); tr.location.y -= rnd.uniform(.5, 2.2)
        if 0 <= tm < .13: aim(fo, mu, 1.25 if tm < .06 else .7, .8); aim(fm, mu, 2.1 if tm < .06 else .9, .5); lt.location = mu.translation+V((0, -.5, .1)); lt.data.energy = 60 if tm < .06 else 22
        for q, at, s in puffs:
            q.hide_render = not 0.07 <= tm < 1.5; e = max(tm, 0); r = s*(.06+.17*(1-math.exp(-e*3.2))); q.scale = (r, r, r*.9); q.location = mu.translation+V((at.x*(1+e*1.3), -at.z*(1+.45*(1-math.exp(-e*4)))-.05, at.y+.05+e*.22))
        mr.inputs['To Max'].default_value = max(.50*(1-max(tm, 0)/1.45), 0); shoot(f)
else:
    look(cam, 152, 27, (-.22, 1.72, .30), dist=9.0, lens=47); [setattr(bpy.data.objects[q].rotation_euler, 'z', math.radians(152+dz)) for q, dz in (('key', -4), ('second', -98))]
    # soldiers: one mesh each, points blended between the baked vanilla frames
    def pts(p):
        vs, on, wp = [], True, []
        for l in open(os.path.join(GEO, f'sol_{p}.obj'), encoding='utf-8'):
            if l[:2] == 'g ': on = 'dropshadow' not in l; gun = 'ballistic' in l
            elif l[:2] == 'v ': x, y, z = map(float, l.split()[1:4]); vs.append((-x, -z, y)); wp.append(gun)
        return np.array(vs), np.array(wp)
    RUN = [f'{s}{i}' for s in 'LR' for i in range(6)]; PT = {}; gun = None
    for n in ['sit', 'aim', 'idle']+['run'+r for r in RUN]+['st'+r for r in RUN]: PT[n], w = pts(n); gun = w if n == 'aim' else gun
    print({n: len(p) for n, p in PT.items() if n in ('sit', 'aim', 'runL0', 'stL0')}, 'weapon points', gun.sum()); same = len(set(len(p) for p in PT.values())) == 1; assert same
    hips = lambda p: p[(~gun)][:, :2].mean(0)
    ME = []; base = loadobj(os.path.join(GEO, 'sol_aim.obj'))
    def cyc(kind, ph): ph %= 12; i = int(ph); u = ph-i; return PT[kind+RUN[i]]*(1-u)+PT[kind+RUN[(i+1) % 12]]*u
    ORDER = [4, 5, 2, 3, 0, 1]; GOAL = [(-1.75, 2.75, 205), (1.75, 2.95, 150), (-1.15, 3.75, 195), (1.05, 3.9, 165), (-.42, 4.5, 185), (.38, 4.65, 176)]; V0 = 2.33; FLO = .15*K; T0 = .3; GO = T0+1.25; GAP = .46
    class Man:
        def __init__(s, k):
            i = ORDER[k]; x, y, _, s.yaw0 = SEATS[i]; s.k = k; s.go = GO+k*GAP; s.x0, s.y0 = x, y; s.me = base.copy(); s.ob = bpy.data.objects.new('man', s.me); sc.collection.objects.link(s.ob); g = GOAL[k]; s.goal = g
            P = [V((x*.35, y+.12)), V((x*.22, 1.75)), V((x*.22, 2.45)), V((g[0]*.45, 2.45+(g[1]-2.45)*.5)), V(g[:2])]; L = [P[0]]      # path, smoothed
            for a, b, c, d in zip([P[0]]+P[:-2], P[:-1], P[1:], P[2:]+[P[-1]]): L += [.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3) for u in [q/12 for q in range(1, 13)]]
            s.L = L; s.S = [0]
            for a, b in zip(L, L[1:]): s.S.append(s.S[-1]+(b-a).length)
        def on(s, d):
            d = min(max(d, 0), s.S[-1]); i = max([k for k in range(len(s.S)-1) if s.S[k] <= d] or [0]); u = (d-s.S[i])/max(s.S[i+1]-s.S[i], 1e-6); return s.L[i].lerp(s.L[i+1], u), s.L[min(i+2, len(s.L)-1)]-s.L[max(i-1, 0)]
        def set(s, t):
            UP = .42; e = t-s.go; r = ease(e/UP); d = V0*max(e-UP*.6, 0)*1.0; end = s.S[-1]; p, dr = s.on(d); done = ease((d-end+.35)/.6); yaw = math.degrees(math.atan2(dr.x, -dr.y)) % 360; ph = d/V0/(.4/6)+s.k*4.5
            st = ease((p.y-1.70)/.55); A = cyc('st', ph)*(1-st)+cyc('run', ph)*st if 0 < st < 1 else cyc('run' if st >= 1 else 'st', ph); A = A*(1-done)+PT['aim']*done
            yaw += ((s.goal[2]-yaw+180) % 360-180)*done; y0 = s.yaw0 % 360; yaw = y0+((yaw-y0+180) % 360-180)*ease(e/(UP*1.2)); sit = PT['sit'].copy(); sit[gun] = A[gun]*0+np.array((0, 0, -1.0)); v = sit*(1-r)+A*r
            if r < .55: v[gun] = (0, 0, -3)
            z = FLO if p.y < 1.75 else FLO*(1-(p.y-1.75)/.72)+.035 if p.y < 2.42 else 0; z += 0 if p.y < 2.42 or p.y > 2.6 else .035*(1-(p.y-2.42)/.18); z = -.207*(1-r)+z*r
            s.me.vertices.foreach_set('co', v.ravel()); s.me.update(); s.ob.location = (s.x0*(1-r)+p.x*r, s.y0*(1-r)+p.y*r, z); s.ob.rotation_euler.z = math.radians(yaw); return d >= end+.3
    men = [Man(k) for k in range(6)]; dr = man('sit', (0, -.86*K, -.207), 0); lp = light('cabin', (1, .74, .44), .3); lp.location = (0, .75, .95); END = GO+5*GAP+2.9
    for f in range(0, int(END*FPS), STEP):
        t = f/FPS; play(('idle', t % 2, None), ('ramp_open', min(max(t-T0, 0), 4/3), None)); lp.data.energy = 5*ease((t-T0)/.6); [m.set(t) for m in men]; shoot(f)
print('FILM DONE', NAME)
