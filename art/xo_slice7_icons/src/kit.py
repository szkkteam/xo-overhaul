"""Small modelling kit for the aircraft weapons. Nose = +X, up = +Z, right wing = -Y. Every call makes one object: the line pass draws a seam between objects."""
import bpy, math
from mathutils import Vector
MAT = {}
def mat(name, col, rough=.55, metal=.0, glow=0, stripes=None, mottle=.10):
    if name in MAT: return MAT[name]
    lin = lambda c: tuple(((v / 255) / 12.92 if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = .4
    if glow: b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = glow; MAT[name] = m; return m
    co = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.3; n.inputs['Detail'].default_value = 6; nt.links.new(co, n.inputs['Vector']); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = 1 - mottle; r.inputs[4].default_value = 1 + mottle * .5; nt.links.new(n.outputs[0], r.inputs[0])
    x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[6].default_value = (*lin(col), 1); nt.links.new(r.outputs[0], x.inputs[7])
    if stripes:                                          # hazard: diagonal bands of (second colour, pitch)
        c2, pitch = stripes; s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(co, s.inputs[0]); a = nt.nodes.new('ShaderNodeMath'); a.operation = 'ADD'; nt.links.new(s.outputs[0], a.inputs[0]); a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ADD'; nt.links.new(s.outputs[1], a2.inputs[0]); nt.links.new(s.outputs[2], a2.inputs[1]); nt.links.new(a2.outputs[0], a.inputs[1])
        q = nt.nodes.new('ShaderNodeMath'); q.operation = 'PINGPONG'; q.inputs[1].default_value = pitch; nt.links.new(a.outputs[0], q.inputs[0]); g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = pitch / 2; nt.links.new(q.outputs[0], g.inputs[0]); y = nt.nodes.new('ShaderNodeMix'); y.data_type = 'RGBA'; y.inputs[6].default_value = (*lin(col), 1); y.inputs[7].default_value = (*lin(c2), 1); nt.links.new(g.outputs[0], y.inputs[0]); nt.links.new(y.outputs[2], x.inputs[6])
    nt.links.new(x.outputs[2], b.inputs['Base Color']); MAT[name] = m; return m
def add(name, V, F, m, bevel=0.0, smooth=35, seg=2):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(28)], offset=bevel, segments=seg, affect='EDGES', profile=.6, clamp_overlap=True)
    bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.set_sharp_from_angle(angle=math.radians(smooth)); return o
def loft(rings, m, name='loft', bevel=.0, smooth=35):    # rings of equal length -> closed solid
    n = len(rings[0]); V = [p for r in rings for p in r]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)] + [tuple(range(n)), tuple(reversed(range((len(rings) - 1) * n, len(rings) * n)))]; return add(name, V, F, m, bevel, smooth)
def lathe(prof, m, y=0, z=0, seg=40, name='lathe', smooth=30, sy=1, sz=1): return loft([[(x, y + sy * max(r, .002) * math.cos(a), z + sz * max(r, .002) * math.sin(a)) for a in [2 * math.pi * k / seg for k in range(seg)]] for x, r in prof], m, name, 0, smooth)
def cyl(x0, x1, r, m, y=0, z=0, b=.05, seg=40): s = 1 if x1 > x0 else -1; return lathe([(x0, r - b), (x0 + s * b, r), (x1 - s * b, r), (x1, r - b)], m, y, z, seg)
def tube(x0, x1, r, w, m, y=0, z=0, seg=40):             # open pipe end at x1
    return lathe([(x0, r - .04), (x0 + .04, r), (x1 - .04, r), (x1, r - .04), (x1, r - w), (x1 - 1.2 * r, r - w), (x1 - 1.2 * r - .01, .01)], m, y, z, seg)
def ex(P, y0, y1, m, bevel=.06, name='ex'): return loft([[(x, y0, z) for x, z in P], [(x, y1, z) for x, z in P]], m, name, bevel)       # side profile (x, z) across Y
def ey(P, x0, x1, m, bevel=.06, k=1.0, name='ey'): cy = sum(p[0] for p in P) / len(P); cz = sum(p[1] for p in P) / len(P); return loft([[(x0, y, z) for y, z in P], [(x1, cy + (y - cy) * k, cz + (z - cz) * k) for y, z in P]], m, name, bevel)      # cross section (y, z) along X
def ez(P, z0, z1, m, bevel=.05, name='ez'): return loft([[(x, y, z0) for x, y in P], [(x, y, z1) for x, y in P]], m, name, bevel)       # outline from above (x, y)
def box(x0, x1, y0, y1, z0, z1, m, bevel=.06): return ex([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, m, bevel, 'box')
def oct_(w, h, c, y=0, z=0): return [(y - w, z - h + c), (y - w + c, z - h), (y + w - c, z - h), (y + w, z - h + c), (y + w, z + h - c), (y + w - c, z + h), (y - w + c, z + h), (y - w, z + h - c)]
def ball(x, y, z, r, m, seg=40): return lathe([(x - r * math.cos(math.pi * k / 24), r * math.sin(math.pi * k / 24)) for k in range(25)], m, y, z, seg, 'ball', 60)
def rod(p, q, r0, r1, m, b=.03, seg=20):                 # cylinder between two points
    o = lathe([(0, r0 - b), (b, r0), (1 - b, r1), (1, r1 - b)] if False else [(0, max(r0 - b, .01)), (b, r0), ((Vector(q) - Vector(p)).length - b, r1), ((Vector(q) - Vector(p)).length, max(r1 - b, .01))], m, 0, 0, seg); d = Vector(q) - Vector(p); o.matrix_world = __import__('mathutils').Matrix.Translation(p) @ d.to_track_quat('X', 'Z').to_matrix().to_4x4(); return o
def ring(x, r, w, t, m, y=0, z=0): return lathe([(x - w / 2, r - t), (x - w / 2, r - .04), (x - w / 2 + .04, r), (x + w / 2 - .04, r), (x + w / 2, r - .04), (x + w / 2, r - t)], m, y, z)
def text(s, at, size, m, face='left', bold=0):           # stencil on the left (+Y), right (-Y) or top side; reads nose-left on +Y, nose-right on -Y and top
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = .004; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.font = bpy.data.fonts.load('C:/Windows/Fonts/STENCIL.TTF', check_existing=True); o = bpy.data.objects.new('decal', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.location = at; o.rotation_euler = {'left': (math.pi / 2, 0, math.pi), 'right': (math.pi / 2, 0, 0), 'top': (0, 0, 0)}[face]; return o
