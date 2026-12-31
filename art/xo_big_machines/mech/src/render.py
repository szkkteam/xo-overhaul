"""Textured Eevee pictures of the painted walker.
blender -b art/xo_big_machines/mech/export/ursa.blend --python art/xo_big_machines/mech/src/render.py -- sheet|walk|fire|stomp|death|turn [first last]
sheet -> tmp/cells/p_*.png; a clip -> tmp/anim/<clip>/f###.png (python src/gifs.py builds the sheet and the GIFs)."""
import bpy, bmesh, math, random, sys
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent))
import mech, anim
A = mech.A; args = sys.argv[sys.argv.index('--')+1:]; mode = args[0]
sc = bpy.context.scene; arm = bpy.data.objects['ursa']
parts = [o for o in arm.children if o.type == 'MESH']; empties = {o.name: o for o in arm.children if o.type == 'EMPTY'}

def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def flat(name, col, rough=.9, emit=0.0, alpha=1.0):
    m, nt, b = nodes(name)
    lin = [c**2.2 for c in col]
    b.inputs['Base Color'].default_value = (*lin, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*lin, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    return m
def textured():
    m, nt, b = nodes('ursa_paint')
    def tex(stem, data=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(A/f'textures/ursa_{stem}.png'))
        if data: n.image.colorspace_settings.name = 'Non-Color'; n.image.alpha_mode = 'CHANNEL_PACKED'
        return n
    nt.links.new(tex('basecolor').outputs['Color'], b.inputs['Base Color'])
    met = tex('metallic', True)
    half = nt.nodes.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = .6
    nt.links.new(met.outputs['Color'], half.inputs[0]); nt.links.new(half.outputs[0], b.inputs['Metallic'])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    nt.links.new(met.outputs['Alpha'], inv.inputs[1]); nt.links.new(inv.outputs[0], b.inputs['Roughness'])
    nt.links.new(tex('emissive').outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.0
    return m, b
paint, paint_bsdf = textured()
for o in parts:
    for i in range(len(o.data.materials)): o.data.materials[i] = paint

# ---------------------------------------------------------------- stage
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.30, .34, .42, 1); bg.inputs['Strength'].default_value = .95
def sun(name, energy, yaw, pitch, col, angle=8):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = energy; l.color = col; l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.rotation_euler = (math.radians(90-pitch), 0, math.radians(yaw)); return o
sun('key', 3.0, -35, 46, (1, .93, .82)); sun('rim', 1.8, 150, 35, (.75, .85, 1)); sun('fill', .9, 60, 25, (.85, .9, 1))
def obj(name, me, m):
    me.materials.append(m); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def plane(x0, y0, x1, y1, z, m):
    me = bpy.data.meshes.new('q'); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); return obj('q', me, m)
plane(-60, -60, 60, 60, -.012, flat('ground', (.40, .37, .32)))
line = flat('line', (.29, .27, .24))
for i in range(-20, 21):
    plane(i+.5-.007, -20, i+.5+.007, 20, -.008, line); plane(-20, i+.5-.007, 20, i+.5+.007, -.007, line)

def baked(path, name, m, shadow=('shadow',)):
    V, F, on = [], [], True
    for l in open(path):
        s = l.split()
        if not s: continue
        if s[0] == 'v': x, y, z = map(float, s[1:4]); V.append((x, -z, y))
        elif s[0] == 'g': on = not any(k in s[1].lower() for k in shadow)
        elif s[0] == 'f' and on: F.append([int(c.split('/')[0])-1 for c in s[1:]])
    used = sorted({i for f in F for i in f}); at = {i: n for n, i in enumerate(used)}
    me = bpy.data.meshes.new(name); me.from_pydata([V[i] for i in used], [], [[at[i] for i in f] for f in F]); me.update(); return obj(name, me, m)
def soldier(x, y, yaw):
    o = baked(A/'tmp/geo/soldier.obj', 'soldier', flat('man', (.27, .30, .24), .6)); o.location = (x, y, 0); o.rotation_euler.z = math.radians(yaw); return o
def mars(x, y, yaw):
    o = baked(A.parents[1]/'xo_slice6_units/tmp/geo/mars_idle.obj', 'mars', flat('marsm', (.34, .37, .40), .6)); o.location = (x, y, 0); o.rotation_euler.z = math.radians(yaw); return o

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def look(yaw, pitch, target, dist=40, lens=150, ortho=None, shake=(0, 0, 0)):
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((-math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p)))
    cam.location = Vector(target)+d*dist+Vector(shake); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.data.ortho_scale = ortho
    else: cam.data.lens = lens
def shot(path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)

def play(name):
    act = bpy.data.actions[name]; arm.animation_data.action = act
    if getattr(act, 'slots', None): arm.animation_data.action_slot = act.slots[0]
def at_frame(f): sc.frame_set(f); bpy.context.view_layer.update()

# ---------------------------------------------------------------- effects (preview only), rebuilt every frame
FX = []
def ico(m, at, size, sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); me = bpy.data.meshes.new('fx'); bm.to_mesh(me); bm.free()
    o = obj('fx', me, m); o.location = at; o.scale = (size,)*3 if not hasattr(size, '__len__') else size; o.visible_shadow = False; FX.append(o); return o
def streak(m, a, b, r):
    a, b = Vector(a), Vector(b); d = b-a
    o = ico(m, a.lerp(b, .5), (r, r, max(d.length/2, r)), 1); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o
fire_m = flat('flash', (1.0, .80, .32), emit=2.2); core_m = flat('core', (1.0, .97, .85), emit=3); tracer_m = flat('tracer', (1.0, .72, .25), emit=2.5)
rocket_m = flat('rocket', (.75, .72, .66)); spark_m = flat('spark', (1.0, .55, .15), emit=2.5); rock_m = flat('rock', (.28, .24, .19))
def puffmat(name, col):
    return [flat(f'{name}{i}', col, 1.0, alpha=a) for i, a in enumerate((.6, .42, .26, .12))]
dust_m = puffmat('dust', (.62, .54, .40)); smoke_m = puffmat('smoke', (.55, .55, .55)); black_m = puffmat('black', (.14, .13, .12))
def puff(mats, at, size, age): ico(mats[min(3, int(age*4))], at, size, 2)
def clear():
    while FX:
        o = FX.pop(); me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
def muzzle(name):
    o = empties[name]; return o.matrix_world.translation.copy(), (o.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
def flash(at, d, size, seed):
    r = random.Random(seed)
    streak(fire_m, at, at+d*size*3.2, size*.55); ico(core_m, at+d*size*.4, size*.65, 1)
    for i in range(5):
        side = d.orthogonal().normalized(); side.rotate(Matrix.Rotation(r.uniform(0, 6.28), 3, d))
        streak(fire_m, at, at+(d*.6+side*r.uniform(.6, 1.1)).normalized()*size*r.uniform(1.4, 2.4), size*.16)
def dust_burst(t, t0, centre, spread, count, seed, life=.9, big=1.0):
    age = (t-t0)/life
    if not 0 <= age < 1: return
    r = random.Random(seed)
    for i in range(count):
        a, d, s = r.uniform(0, 6.28), r.uniform(.55, 1.0), r.uniform(.6, 1.25)
        reach = spread*(.35+.65*(1-(1-age)**2))*d
        k = .15*s*big*(.4+age)
        puff(dust_m, Vector(centre)+Vector((math.cos(a)*reach, math.sin(a)*reach, .04+.28*age*d*big)), (k, k, k*.65), age)
def shake(t, hits, amp):
    v = sum((math.exp(-(t-h)*9) for h in hits if t >= h), 0.0)
    return (0, 0, amp*v*math.sin(t*67))

# ---------------------------------------------------------------- the pictures
if mode == 'sheet':
    out = A/'tmp/cells'; out.mkdir(parents=True, exist_ok=True)
    play('idle'); at_frame(0)
    for name, yaw, pitch in (('front', 0, 4), ('side', 90, 4), ('back', 180, 10)):
        look(yaw, pitch, (0, 0, 1.9), ortho=4.4); shot(out/f'p_{name}.png', 640, 640)
    look(32, 14, (0, -.1, 1.9), dist=22, lens=150); shot(out/'p_q_front.png', 640, 640)
    look(148, 24, (0, 0, 1.9), dist=22, lens=150); shot(out/'p_q_back.png', 640, 640)
    look(40, 48, (0, -.1, 1.6), dist=30, lens=170); shot(out/'p_battle.png', 640, 640)
    look(20, 8, (0, -.9, 2.6), dist=14, lens=165); shot(out/'p_face.png', 640, 640)
    arm.animation_data.action = None; mech.apply(arm, mech.pose(**dict(anim.fire(2.0), feet=anim.STAND, recoil=0))); bpy.context.view_layer.update()
    look(-24, 18, (.2, -.4, 2.6), dist=20, lens=160); shot(out/'p_open.png', 640, 640)
    play('idle'); at_frame(0)
    soldier(-2.0, -.6, -15); mars(2.5, -.4, 20)
    look(14, 14, (.15, 0, 1.85), dist=30, lens=130); shot(out/'p_compare.png', 960, 640)
    look(34, 48, (.15, -.2, 1.35), dist=40, lens=165); shot(out/'p_compare_battle.png', 960, 640)
else:
    out = A/'tmp/anim'/mode; out.mkdir(parents=True, exist_ok=True)
    W, H = 900, 640
    clip = {'walk': 'walk', 'fire': 'fire_all', 'stomp': 'stomp', 'death': 'death', 'turn': 'turn_left'}[mode]
    play(clip); F = anim.FPS
    length = anim.CLIPS[clip][1]
    if mode == 'walk': n = int(round(anim.WALK_T*3*F)); soldier(-2.2, -.4, -10)
    else:
        n = int(round(length*F))+(12 if mode == 'death' else 0)
        soldier(*{'fire': (-2.3, .5, 0), 'stomp': (-2.4, -.6, -30), 'death': (-2.7, -1.0, -35), 'turn': (-2.3, -.6, -20)}[mode])
    first, last = (int(args[1]), int(args[2])) if len(args) > 2 else (0, n)
    for f in range(first, last):
        t = f/F; clear()
        cf = f % int(round(anim.WALK_T*F)) if mode == 'walk' else min(f, int(round(length*F)))
        if mode == 'walk': arm.location = (0, anim.WALK_UNITS*(anim.WALK_T*1.5-t), 0)
        if mode == 'turn': arm.rotation_euler.z = math.radians(anim.turn_yaw(t))
        at_frame(cf)
        if mode == 'walk':
            half = anim.WALK_T/2; strikes = [k*half for k in range(-1, 8)]
            for k, ts in zip(range(-1, 8), strikes):
                side = 'R' if k % 2 == 0 else 'L'
                if 0 <= t-ts < .7:
                    span = anim.SPEED*anim.WALK_T*anim.DUTY
                    at = mech.P((1 if side == 'R' else -1)*mech.TOE.x, mech.TOE.y+span/2-.15, 0)+Vector((0, anim.WALK_UNITS*(anim.WALK_T*1.5-ts), 0))
                    dust_burst(t, ts, at, .75, 12, 100+k, .7)
            look(40, 40, (0, arm.location.y*.75-.2, 1.6), dist=40, lens=185, shake=shake(t, strikes, .025))
        elif mode == 'fire':
            cannon, c_dir = muzzle('muzzle_cannon'); rotary, r_dir = muzzle('muzzle_rotary')
            for i, s in enumerate(anim.FIRE['cannon']):
                a = t-s
                if 0 <= a < .12: flash(cannon, c_dir, .30, i*7+f)
                if 0 <= a < .15: streak(tracer_m, cannon+c_dir*(.8+a*40), cannon+c_dir*(2.6+a*40), .05)
                if 0 <= a < 1.3:
                    r = random.Random(30+i)
                    for q in range(9): puff(smoke_m, cannon+c_dir*(.2+q*.11+a*.5)+Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(-.1, .2)+a*.5)), .08+a*.18+r.uniform(0, .04), a/1.3)
                dust_burst(t, s+.02, arm.matrix_world @ Vector((0, -.2, 0)), 1.6, 26, 60+i, .8)
            r0, r1 = anim.FIRE['rotary']
            if r0 <= t < r1:
                flash(rotary, r_dir, .11+.05*(f % 2), 200+f)
                for q in range(3):
                    s0 = .6+((t*13+q*.37) % 1.0)*3.6
                    jit = Vector((random.Random(f*5+q).uniform(-.03, .03), 0, random.Random(f*7+q).uniform(-.04, .02)))
                    streak(tracer_m, rotary+(r_dir+jit)*s0, rotary+(r_dir+jit)*(s0+.6), .02)
                for q in range(6):
                    r = random.Random(f*11+q); ico(spark_m, rotary-r_dir*.9+Vector((r.uniform(-.25, -.05), r.uniform(-.1, .2), -.2-q*.14)), .02, 1)
            m0, m1 = anim.FIRE['missiles']
            for i in range(6):
                s = m0+i*(m1-m0)/5; a = t-s; box = 'muzzle_missile_R' if i % 2 == 0 else 'muzzle_missile_L'
                if a < 0 or a > 1.6: continue
                p0, d0 = muzzle(box)
                r = random.Random(400+i)
                side = Vector((r.uniform(-.5, .5), 0, r.uniform(.3, .8)))
                path = lambda u: p0+d0*(2.5*u+7*u*u)+side*(1.8*u-2.0*u*u)
                if a < .6:
                    head = path(a); tail = path(max(0, a-.06))
                    streak(rocket_m, tail, head+(head-tail)*.3, .045); ico(fire_m, tail, .08, 1)
                for q in range(9):
                    u = min(a, .6)-q*.06
                    age = (a-max(u, 0))/1.1
                    if u > 0 and age < 1: puff(smoke_m, path(u)+Vector((0, 0, age*.3)), .06+age*.24, age)
                if a < .12: flash(p0, d0, .14, 500+i)
            look(56, 30, (0, -1.0, 1.9), dist=40, lens=155, shake=shake(t, list(anim.FIRE['cannon']), .06))
        elif mode == 'stomp':
            h = anim.STOMP_HIT; at = arm.matrix_world @ mech.P(mech.TOE.x, mech.TOE.y+.5, 0)
            dust_burst(t, h, at, 2.1, 46, 9, 1.2, 1.4); dust_burst(t, h+.05, at, 1.2, 18, 10, 1.0, 1.1)
            if 0 <= t-h < .6:
                r = random.Random(3); u = t-h
                for q in range(16):
                    a, v = r.uniform(0, 6.28), r.uniform(1.6, 3.4)
                    ico(rock_m, at+Vector((math.cos(a)*v*u, math.sin(a)*v*u, max(.02, 3.0*u-6.5*u*u))), r.uniform(.025, .06), 1)
            look(36, 26, (-.2, -.2, 1.9), dist=40, lens=180, shake=shake(t, [h], .11))
        elif mode == 'death':
            torso = arm.pose.bones['torso'].matrix @ arm.data.bones['torso'].matrix_local.inverted()
            for i, h in enumerate(anim.DEATH_HITS):
                a = t-h; at = arm.matrix_world @ (torso @ mech.P((-.5, .45)[i], 1.0, 3.2))
                if 0 <= a < .25:
                    flash(at, Vector((.3, -1, .2)).normalized(), .26*(1-a*2.5), 700+i)
                    for q in range(10):
                        r = random.Random(800+i*20+q); d = Vector((r.uniform(-1, 1), r.uniform(-1.2, 0), r.uniform(-.3, 1))).normalized()
                        streak(spark_m, at+d*a*3, at+d*(a*3+.25), .015)
            for i in range(30):             # black smoke from the back
                born = .5+i*.13; a = (t-born)/1.6
                if 0 <= a < 1:
                    r = random.Random(900+i)
                    base_at = arm.matrix_world @ (torso @ mech.P(r.uniform(-.4, .4), -1.1, 3.7))
                    puff(black_m, base_at+Vector((r.uniform(-.15, .15)+a*.25, a*.2, a*1.3)), .10+a*.30, a)
            dust_burst(t, 2.55, arm.matrix_world @ mech.P(0, .4, 0), 2.4, 44, 12, 1.5, 1.5)
            glow = 2.0*(1.0 if t < .3 else (random.Random(int(t*F)).choice((.15, 1.0, .5)) if t < 2.6 else max(0, 1-(t-2.6)/.5)*.6))
            paint_bsdf.inputs['Emission Strength'].default_value = glow
            look(46, 30, (-.2, -.3, 1.75), dist=40, lens=175, shake=shake(t, [.3, .9, 2.55], .07))
        else:
            look(36, 34, (-.2, 0, 1.75), dist=40, lens=190)
        bpy.context.view_layer.update()
        shot(out/f'f{f:03d}.png', W, H)
    print('frames', mode, first, last)
