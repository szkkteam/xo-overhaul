"""Import the vanilla Psyon OBJs (reference only, read from reference/assets), assemble them with the prefab's
Variants offsets, measure, and render the 'X2 quality' reference views. Never ships anything.

blender --background --factory-startup --python art/xo_enemies/harridan/src/psyon_reference.py -- [--all] [--json out.json]\n    [--renders DIR] [--scale 1.30 (Harridan framing)] [--joints joints.json (overlay check)]

Prefab (psyon_armour_light_red^default^default): Variants at Unity (0,0.67,0); child offsets below (Unity x,y,z).
UnityPy OBJ flips X; Blender OBJ import (Y up) maps OBJ(x,y,z) -> Blender(x,-z,y). So Unity(x,y,z) -> Blender(-x,-z,y).
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _char_render as R  # noqa: E402

MESH = ROOT / "reference/assets/mesh"
TEX = ROOT / "reference/assets/texture/groundcombat/actor/combatant/psyon"
VAR_Y = 0.67
PARTS = {  # name: (obj, unity child pos, texture, active in this prefab)
    "PysonBody": ("PysonBody.obj", (0, 0.222, 0.0496), "officer/psyon_officer_clr.png", True),
    "PsyonArmor": ("PsyonArmor.obj", (0, -0.153, -0.0166), "basic/psyon_engineer_mediumarmor_color.png", True),
    "PsyonBackArmor": ("PsyonBackArmor.obj", (0, -0.164, -0.0676), "basic/psyon_engineer_mediumarmor_color.png", True),
    "PsyonHelmet": ("PsyonHelmet.obj", (0, 0.462, -0.0032), "officer/psyon_officer_mediumarmour_color.png", False),
    "PsyonLegsArmor": ("PsyonLegsArmor.obj", (0, -0.543, -0.0355), "basic/psyon_engineer_mediumarmor_color.png", True),
    "PsyonThighArmor": ("PsyonThighArmor.obj", (0, -0.198, -0.00264), "basic/psyon_engineer_mediumarmor_color.png", False),
    "PysonArmsArmor": ("PysonArmsArmor.obj", (0, 0.0257, 0.0379), "basic/psyon_engineer_mediumarmor_color.png", False),
}


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a


def tex_mat(name, img_path):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(img_path))
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def main():
    a = args()
    no_off = "--no-offset" in a
    include_inactive = "--all" in a
    out_json = Path(a[a.index("--json") + 1]) if "--json" in a else None
    out_dir = Path(a[a.index("--renders") + 1]) if "--renders" in a else None
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    info = {}
    objs = []
    for name, (fn, pos, tex, active) in PARTS.items():
        bpy.ops.wm.obj_import(filepath=str(MESH / fn))
        o = bpy.context.selected_objects[0]
        o.name = name
        lo, hi = bounds([o])
        info[name] = {"raw_min": list(lo), "raw_max": list(hi), "tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
                      "active_in_light_red": active}
        if not no_off:
            ux, uy, uz = pos
            o.location = Vector((-ux, -uz, VAR_Y + uy))
        o.data.materials.clear()
        o.data.materials.append(tex_mat("m_" + name, TEX / tex))
        if not active and not include_inactive:
            o.hide_render = True
        else:
            objs.append(o)
        bpy.context.view_layer.update()
        lo, hi = bounds([o])
        info[name].update({"placed_min": [round(v, 4) for v in lo], "placed_max": [round(v, 4) for v in hi]})
    lo, hi = bounds(objs)
    info["_assembled"] = {"min": [round(v, 4) for v in lo], "max": [round(v, 4) for v in hi],
                          "size": [round(v, 4) for v in (hi - lo)]}
    print("[psyon]", json.dumps(info, indent=1))
    if out_json:
        out_json.write_text(json.dumps(info, indent=1))
    if "--joints" in a:  # overlay joint spheres (red) to verify the skeleton against the mesh
        jj = json.loads(Path(a[a.index("--joints") + 1]).read_text())["joints"]
        for o in objs:
            o.hide_render = True if "--joints-only-body" in a and o.name != "PysonBody" and o.name != "PsyonArmor" else o.hide_render
        mat = bpy.data.materials.new("_joint"); mat.diffuse_color = (1, 0.1, 0.1, 1)
        for n, p in jj.items():
            if any(k in n for k in ("Finger", "Toe")) and not n.endswith(("Finger1", "Toe0")):
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=p, segments=10, ring_count=6)
            s = bpy.context.active_object; s.data.materials.append(mat); s.show_in_front = True
        R.render_views(out_dir, "psyon_joints", views=("front", "side"), mode="matte")
        return
    if out_dir and "--scale" in a:  # Harridan framing: Psyon x1.30 (= Harridan target size), camera z 1.0, ortho 2.4
        sc = float(a[a.index("--scale") + 1])
        for o in objs:
            o.location *= sc
            o.scale = (sc, sc, sc)
        bpy.context.view_layer.update()
        R.render_views(out_dir, f"psyon_x{sc:.2f}", views=("front", "34front", "side", "back"), mode="matte", center_z=1.0, ortho=2.4)
        R.render_views(out_dir, f"psyon_x{sc:.2f}", views=("front", "34front", "side", "back"), mode="textured", center_z=1.0, ortho=2.4)
        return
    if out_dir:
        stem = "psyon_ref_all" if include_inactive else "psyon_ref"
        R.render_views(out_dir, stem, mode="textured")
        R.render_views(out_dir, stem, mode="matte")
        R.turntable(out_dir, stem, n=8, mode="textured")


main()
