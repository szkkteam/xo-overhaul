"""Timberwolf field armour. Run in Blender 5.3 with --factory-startup.

Dimensions below are millimetres in the supplied bind frame. Profiles run
from the first station to the last, including the return into each jet.
"""
import sys
from pathlib import Path
from math import cos, sin, pi
import bpy
import bmesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from export import export

bpy.ops.wm.read_factory_settings(use_empty=True)
materials = [bpy.data.materials.new(n) for n in ('armour', 'trim', 'stripe', 'glow')]
parts = []
charts = []


def chart_mesh(mesh, label):
    """Split at changes of dominant projection, preserving the bevel strips.
    Connected charts keep both insignia and panel faces in continuous UVs.
    """
    mesh.uv_layers.new()
    mesh.update()
    edges = {}
    axes = {}
    for f in mesh.polygons:
        axis = max(range(3), key=lambda k: abs(f.normal[k]))
        axes[f.index] = axis, f.normal[axis] > 0
        for e in f.edge_keys:
            edges.setdefault(e, []).append(f.index)
    remaining = set(axes)
    while remaining:
        start = min(remaining)
        axis, positive = axes[start]
        a, b = (axis+1) % 3, (axis+2) % 3
        if not positive:
            a, b = b, a
        todo = [start]
        loops = []
        while todo:
            i = todo.pop()
            if i not in remaining or axes[i] != axes[start]:
                continue
            remaining.remove(i)
            f = mesh.polygons[i]
            for li in f.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                loops.append((li, v[a], v[b]))
            for e in f.edge_keys:
                todo.extend(edges[e])
        x0 = min(p[1] for p in loops)
        y0 = min(p[2] for p in loops)
        w = max(p[1] for p in loops)-x0
        h = max(p[2] for p in loops)-y0
        boost = 1.65 if (label == 'chest' and axis == 1 and positive or
                         label == 'shoulder' and axis in (0, 2)) else 1
        uv = [(i, (x-x0)*boost, (y-y0)*boost) for i, x, y in loops]
        if w < h:
            uv = [(i, y, (w*boost)-x) for i, x, y in uv]
        charts.append((max(w, h)*boost, min(w, h)*boost, mesh, uv))


def atlas():
    # First-fit shelves in decreasing height. Four texels between rectangles
    # even after rounding the exported UVs, with a separate border at 0/1.
    charts.sort(key=lambda c: (-c[1], -c[0]))
    def pack(scale):
        shelves = []
        result = []
        bottom = 3
        for w, h, mesh, uv in charts:
            w, h = w*scale, h*scale
            for row in shelves:
                if row[0]+w <= 1021:
                    break
            else:
                if bottom+h > 1021 or w > 1018:
                    return None
                row = [3, bottom]
                shelves.append(row)
                bottom += h+4.1
            result.append(tuple(row))
            row[0] += w+4.1
        return result
    lo, hi = 0, 2048
    for _ in range(20):
        mid = (lo+hi)/2
        if pack(mid):
            lo = mid
        else:
            hi = mid
    for (_, _, mesh, uv), (x, y) in zip(charts, pack(lo)):
        data = mesh.uv_layers.active.data
        for i, u, v in uv:
            data[i].uv = ((x+u*lo)/1024, (y+v*lo)/1024)
    print(len(charts), 'UV islands at', round(lo), 'pixels/m')


def loft(bone, label, rings, bevel, bands=(), caps=(0, 0), facets=None):
    """One closed shell, with face materials on bands, ends and selected facets."""
    bm = bmesh.new()
    rows = [[bm.verts.new((side*x/1000, y/1000, z/1000)) for x, y, z in row] for row in rings]
    def face(v, m):
        bm.faces.new(v).material_index = m
    face(rows[0][::-1], caps[0])
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(len(a)):
            k = (i+1) % len(a)
            face([a[i], a[k], b[k], b[i]], (facets or {}).get((j, i), bands[j] if bands else 0))
    face(rows[-1], caps[1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    # The octagons already have broad machined corners. Reserve fine bevels
    # for the lips and hard breaks, especially on the concentric jet rings.
    edges = [e for e in bm.edges if e.calc_face_angle() > 1.01]
    bmesh.ops.bevel(bm, geom=edges, offset=bevel/1000, segments=1, affect='EDGES',
                    clamp_overlap=True, loop_slide=True)
    bm.normal_update()
    assert all(v.is_manifold for v in bm.verts) and all(e.is_contiguous for e in bm.edges)
    assert bm.calc_volume(signed=True) > 0, label
    name = bone+'__'+label
    mesh = bpy.data.meshes.new(name)
    for mat in materials:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    parts.append(obj)
    chart_mesh(mesh, label)


def deck(z, x0, x1, y0, y1, dx, dy):
    return [(x, y, z) for x, y in (
        (x0+dx, y0), (x1-dx, y0), (x1, y0+dy), (x1, y1-dy),
        (x1-dx, y1), (x0+dx, y1), (x0, y1-dy), (x0, y0+dy))]


def stack(bone, name, stations, *args, **kw):
    loft(bone, name, [deck(*s) for s in stations], *args, **kw)


torso = 'upperChest_EX'
side = 1
# The lower plastron slopes back sharply to clear the cannon's receiver.
stack(torso, 'chest', [
    (1033, -54, 54, 121, 145, 13, 8),
    (1094, -121, 121, 109, 158, 33, 15),
    (1164, -122, 122, 104, 158, 34, 18),
    (1180, -94, 94, 80, 120, 25, 12)
], 4, [1, 0, 0], (1, 1), {(1, 3): 1, (1, 5): 1})
# Central load path from the existing breastbone to the number panel.
stack(torso, 'cradle', [
    (1090, -55, 55, 75, 120, 13, 12),
    (1150, -59, 59, 47, 118, 16, 13),
    (1175, -46, 46, 42, 107, 12, 14)
], 3, [1, 1], (1, 1))
stack(torso, 'reactor', [
    (905, -71, 71, -179, -53, 21, 22),
    (985, -119, 119, -219, -62, 33, 32),
    (1170, -119, 119, -219, -84, 33, 30),
    (1220, -89, 89, -184, -89, 24, 21)
], 6, [1, 0, 0], (1, 0))

# Deep armoured waist. The cannon breech sweeps behind the right arm,
# so the right return draws in above the belt. Leave the centreline
# available for the long stroke of the original spinal joint.
stack('spine_EX', 'lumbar', [
    (771, -100, 92, -96, 59, 29, 34),
    (847, -125, 86, -122, 76, 35, 40),
    (955, -132, 71, -126, 62, 33, 39),
    (1012, -113, 48, -96, 39, 31, 26)
], 5, [1, 0, 1], (1, 1), {(1, 2): 1, (1, 6): 1})
stack('spine_EX', 'abdomen', [
    (785, -51, 51, 66, 116, 17, 16),
    (846, -98, 88, 46, 132, 35, 31),
    (916, -97, 74, 54, 124, 32, 29),
    (970, -76, 52, 48, 101, 25, 16)
], 4, [1, 0, 1], (1, 1))
stack('hips_EX', 'pelvis', [
    (642, -37, 37, 46, 97, 15, 13),
    (715, -79, 79, 47, 134, 30, 31),
    (782, -129, 129, 28, 122, 48, 39),
    (809, -114, 114, 21, 107, 40, 35)
], 5, [1, 0, 1], (1, 1))

# Armoured cooling fins over the dark rear bulkhead.
for i in range(4):
    z = 995+40*i
    stack(torso, 'louvre_'+str(i), [
        (z, -74, 74, -246, -214, 12, 7),
        (z+26, -74, 74, -227, -204, 12, 6)
    ], 2.5, [1], (1, 0))

for side, prefix in [(1, 'R_'), (-1, 'L_')]:
    mount = prefix+'clavicle_EX'
    thigh = prefix+'upper_leg_ROLL_EX'
    shin = prefix+'lower_leg_ROLL_EX'
    stack('hips_EX', 'skirt_'+prefix[0], [
        (666, 131, 197, -72, 67, 19, 33),
        (710, 109, 207, -110, 93, 29, 39),
        (802, 81, 158, -99, 85, 24, 34),
        (830, 65, 123, -71, 51, 21, 26)
    ], 4, [1, 0, 0], (1, 1), {(2, 2): 1})
    # Heavy heel and separate sloping toe shoe. The toe tips turn up:
    # in walk2 the stock claws themselves cross the ground plane.
    stack(prefix+'foot_EX', 'sabot', [
        (13, 98, 235, -127, 67, 30, 27),
        (44, 91, 246, -130, 79, 28, 34),
        (101, 107, 231, -94, 40, 29, 33),
        (123, 123, 213, -70, 16, 23, 24)
    ], 4, [1, 0, 1], (1, 1))
    def shoe(y, x, w, low, high):
        return [(a, y, b) for a, b, _ in deck(0, x-w, x+w, low, high, 16, 7)]
    loft(prefix+'toe_EX', 'toe', [
        shoe(32, 172, 65, 16, 85), shoe(93, 177, 82, 11, 76),
        shoe(158, 181, 78, 20, 56), shoe(189, 184, 60, 31, 51)
    ], 3, [0, 0, 1], (1, 1), {(j, 0): 1 for j in range(3)})
    # Overhanging mantle. The inside return wraps above the stock shoulder.
    def mantle(y, t):
        return [(x, y, z) for x, z in [
            (95+15*t, 1218), (124+8*t, 1298-21*t), (282-17*t, 1298-21*t),
            (308-21*t, 1272-17*t), (308-21*t, 1154+18*t), (265-13*t, 1092+22*t),
            (235, 1092+22*t), (254-8*t, 1212), (230, 1253-9*t), (156, 1241-9*t)]]
    loft(mount, 'shoulder', [mantle(-117, 1), mantle(-81, 0), mantle(59, 0), mantle(110, 1)],
         4.5, facets={(j, i): 1 for j in range(3) for i in (4, 5, 6, 7, 8, 9)})
    # Forward-facing sight housing with a single inset running light.
    def lamp(y, w, h):
        return [(x, y, z) for x, z, _ in deck(0, 206-w, 206+w, 1253-h, 1253+h, 9, 6)]
    loft(mount, 'marker', [lamp(99, 60, 22), lamp(124, 54, 20), lamp(124, 42, 12),
                           lamp(120, 38, 9)], 1.6, [0, 1, 1], (1, 3))
    # The clavicle saddle sits under the roof, inside the stock arm pivot.
    stack(mount, 'saddle', [
        (1150, 92, 123, -44, 44, 8, 16),
        (1208, 91, 131, -59, 57, 12, 16),
        (1250, 106, 150, -52, 48, 11, 16)
    ], 3, [1, 1], (1, 1))
    # Forward cheek behind the lamp. The lower corner sweeps out of the
    # arm's path and masks the painted stock pauldron in a frontal view.
    stack(mount, 'cheek', [
        (1108, 214, 254, 77, 102, 9, 7),
        (1173, 164, 276, 79, 119, 18, 12),
        (1235, 148, 264, 79, 112, 16, 11)
    ], 3, [1, 0], (1, 1), {(1, 2): 1})
    stack(thigh, 'thigh', [
        (456, 84, 178, -29, 82, 22, 23),
        (517, 64, 199, -80, 112, 33, 38),
        (639, 39, 177, -88, 116, 35, 36),
        (706, 39, 149, -51, 79, 24, 25)
    ], 5, [1, 0, 0], (1, 1), {(2, 4): 2})
    stack(shin, 'shin', [
        (98, 134, 194, -45, 37, 17, 16),
        (157, 111, 223, -78, 70, 26, 31),
        (307, 87, 224, -88, 95, 32, 38),
        (356, 83, 190, -43, 99, 26, 29)
    ], 4, [1, 0, 0], (1, 1), {(2, 4): 2})
    stack(shin, 'knee', [
        (343, 112, 165, 29, 92, 12, 16),
        (393, 79, 193, 11, 124, 26, 35),
        (464, 80, 176, 12, 108, 22, 23)
    ], 4, [1, 0], (1, 0))
    # Floating patella trunnion and raised tibial spine.
    def hub(x, r):
        return [(x, 18+r*cos(a*pi/5), 395+r*sin(a*pi/5)) for a in range(10)]
    loft(shin, 'hinge', [hub(152, 47), hub(196, 47), hub(205, 34), hub(205, 23),
                         hub(201, 19)], 1.7, [1, 0, 0, 1], (1, 1))
    stack(shin, 'keel', [
        (147, 143, 180, 39, 70, 8, 8),
        (260, 121, 183, 71, 110, 13, 12),
        (310, 119, 178, 75, 110, 13, 12)
    ], 3, [0, 0], (1, 1))
    # Octagonal flared exhaust with an actual recessed luminous throat.
    def flue(z, x, y, r):
        return [(x+r*cos(a*pi/4+pi/8), y+r*sin(a*pi/4+pi/8), z) for a in range(8)]
    loft(torso, 'exhaust_'+prefix[0], [flue(*r) for r in [
        (1095, 102, -157, 53), (1192, 112, -168, 60), (1255, 123, -193, 46),
        (1312, 126, -204, 46), (1325, 126, -204, 57), (1375, 126, -204, 57),
        (1375, 126, -204, 41), (1363, 126, -204, 40), (1350, 126, -204, 34)
    ]], 2.5, [0, 0, 1, 1, 0, 1, 3, 1], (1, 3))

# Guard the rigid-part contract before replacing the exported model.
assert len({obj.name.split('.')[0] for obj in parts}) == len(parts)
triangles = sum(len(obj.data.loop_triangles) for obj in parts)
assert triangles <= 6000, triangles
atlas()
export(parts, str(HERE/'timberwolf.obj'))
