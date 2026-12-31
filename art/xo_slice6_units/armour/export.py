"""Blender side of the armour pipeline. In the model script:
    import sys; sys.path.insert(0, 'art/xo_slice6_units/armour'); from export import export
    export(objects, 'art/xo_slice6_units/armour/timberwolf.obj')
Every object is one rigid part, named <bone>__<label> (bones: armour/ref/rig.json), modelled in armour space where the body
stands in armour/ref/body.obj. Object transforms and modifiers are applied by the exporter. Material names choose the paint:
armour (camouflage), trim (dark steel), glow (cyan light), stripe (yellow-black hazard)."""
import bpy, bmesh
def export(objects, path):
    dg = bpy.context.evaluated_depsgraph_get(); base_v = base_t = 1; tris = 0
    with open(path, 'w') as f:
        for o in objects:
            e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(o.matrix_world); me.calc_loop_triangles()
            uv = me.uv_layers.active.data if me.uv_layers.active else None
            assert uv, f'{o.name} has no UVs'
            f.write(f'o {o.name.split(".")[0]}\n')
            for v in me.vertices: f.write('v %.5f %.5f %.5f\n' % tuple(v.co))
            mat = None; k = 0
            for t in me.loop_triangles:
                m = me.materials[t.material_index].name.split('.')[0] if me.materials else 'armour'
                if m != mat: f.write(f'usemtl {m}\n'); mat = m
                for li in t.loops: f.write('vt %.5f %.5f\n' % tuple(uv[li].uv))
                f.write('f '+' '.join(f'{base_v+me.loops[li].vertex_index}/{base_t+k+j}' for j, li in enumerate(t.loops))+'\n'); k += 3
            base_v += len(me.vertices); base_t += k; tris += len(me.loop_triangles); e.to_mesh_clear()
    print('exported', len(objects), 'parts', tris, 'triangles ->', path)
