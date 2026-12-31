"""Shorten the stock of a finished gun without touching UVs or textures.
blender -b --factory-startup -P shorten_stock.py -- <in.blend> <out.fbx> <from Y> <new butt Y> [<z low> <z high>]
Vertices behind <from Y> are squeezed along Y; with z limits the pad height is eased into them towards the butt. Normals follow the deformation."""
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; src, dst, y0, y1 = a[0], a[1], float(a[2]), float(a[3]); zl = tuple(map(float, a[4:6])) if len(a) > 5 else None
bpy.ops.wm.open_mainfile(filepath=src)
me = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]; em = [o for o in bpy.context.scene.objects if o.type == 'EMPTY']; print('SCENE', [(o.name, o.type, [m.type for m in o.modifiers]) for o in bpy.context.scene.objects]); far = max((o.matrix_world @ v.co).y for o in me for v in o.data.vertices); k = (y1 - y0) / (far - y0)
Z = [(o.matrix_world @ v.co).z for o in me for v in o.data.vertices if (o.matrix_world @ v.co).y > far - .04]; lo, hi = min(Z), max(Z)
def f(p):
    if p.y <= y0: return p.copy()
    t = (p.y - y0) / (far - y0); q = Vector((p.x, y0 + (p.y - y0) * k, p.z))
    if zl: q.z = p.z + t * ((zl[0] + (p.z - lo) / (hi - lo) * (zl[1] - zl[0])) - p.z)
    return q
moved = 0
for o in me:
    m, mi = o.matrix_world.copy(), o.matrix_world.inverted(); d = o.data; r = m.to_3x3(); ri = r.inverted()
    P = [m @ v.co for v in d.vertices]; N = [(r @ Vector(c.vector)).normalized() for c in d.corner_normals]; out = []
    for i, l in enumerate(d.loops):
        p, n = P[l.vertex_index], N[i]
        if p.y > y0:                                   # carry the tangent plane along
            t1 = n.orthogonal().normalized(); t2 = n.cross(t1); e = 1e-4
            c = (f(p + t1 * e) - f(p - t1 * e)).cross(f(p + t2 * e) - f(p - t2 * e)); n = c.normalized() if c.length > 1e-14 else n
        out.append((ri @ n).normalized())
    for v, p in zip(d.vertices, P):
        if p.y > y0: v.co = mi @ f(p); moved += 1
    d.update(); d.normals_split_custom_set(out)
bpy.ops.object.select_all(action='DESELECT')
for o in me + em: o.hide_set(False); o.select_set(True)
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, object_types={'MESH', 'EMPTY'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', global_scale=1., axis_forward='-Z', axis_up='Y', bake_space_transform=True, use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='RELATIVE', embed_textures=False, bake_anim=False)
print('RESULT butt', round(far, 4), '->', y1, 'pad z', round(lo, 3), round(hi, 3), 'moved', moved, 'tris', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in me}, {o.name: (tuple(round(c, 4) for c in o.location), tuple(round(c, 3) for c in o.rotation_euler), tuple(round(c, 3) for c in o.scale)) for o in bpy.data.objects})
