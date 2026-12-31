"""Harridan on the vanilla Psyon officer skeleton (x1.30): armature, skin weights, vanilla clips, preview renders.

Blender 5.3, repo root as cwd:
  blender --background --factory-startup --python art/xo_enemies/harridan/rig/harridan_rig.py -- build
      -> art/xo_enemies/harridan/harridan_rigged.blend (+ rig/harridan_skeleton.json, rig/weights_report.json)
  blender --background art/xo_enemies/harridan/harridan_rigged.blend --python .../harridan_rig.py -- render <frames_dir> [seq ...] [--fps 20] [--res 640]
      [--ortho 2.6 --cz .98 --dir .72,-.72,.30 --frames 4,38]   (close-ups / single frames)
      -> <frames_dir>/<seq>/f_000.png ...   (GIFs: rig/make_gifs.py)
  ... -- render <frames_dir> turntable           idle loop x2 while the camera orbits once

Input: rig/psyon_officer_anim.json, dumped by unity/X2ModKit/Assets/Editor/X2AnimDump.cs from the game bundles
(psyon_officer_rifle.fbx + psyon_officer_rifle_vault.fbx clips sampled at 30 fps; Unity local TRS, left-handed).
Unity -> Blender: v_b = (-x, -z, y) (same as ref/psyon_joints.json); translations x SCALE.
Pose math: every bone gets the Psyon's sampled world matrix (converted), so deformation = Pose * Rest^-1 exactly as in
Unity; the edit-bone frames (head -> child joint, needed for heat weights) are absorbed by a constant per-bone offset.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

H = Path(__file__).resolve().parents[1]
RIG = H / "rig"
ANIM = json.loads((RIG / "psyon_officer_anim.json").read_text())
META = json.loads((H / "harridan.json").read_text())
SCALE = 1.30
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["build"]
MODE = argv[0]

C4 = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CI = C4.inverted()

B = ANIM["bones"]
NAMES = [b["name"] for b in B]
KEEP = [i for i, b in enumerate(B) if b["name"].startswith(("Bip001", "dummy"))]
KEEPN = [NAMES[i] for i in KEEP]
PARENT = {NAMES[i]: (NAMES[B[i]["parent"]] if B[i]["parent"] >= 0 else None) for i in KEEP}
CLIPS = {c["name"]: c for c in ANIM["clips"]}

# ---------------------------------------------------------------- pose maths


def trs(t):
    return (Vector(t[0:3]), Quaternion((t[6], t[3], t[4], t[5])), Vector(t[7:10]))


def local_pose(frame):
    return [trs(frame[i]) for i in KEEP]


def blend(a, b, w):
    out = []
    for (pa, qa, sa), (pb, qb, sb) in zip(a, b):
        if qa.dot(qb) < 0:
            qb = -qb
        out.append((pa.lerp(pb, w), qa.slerp(qb, w), sa.lerp(sb, w)))
    return out


def clip_pose(name, t):
    c = CLIPS[name]
    fr = c["frames"]
    f = max(0.0, min(t, c["length"])) * c["fps"]
    i = int(f)
    if i >= len(fr) - 1:
        return local_pose(fr[-1])
    return blend(local_pose(fr[i]), local_pose(fr[i + 1]), f - i)


def world_b(pose):
    """local TRS list (KEEP order) -> {bone: Blender armature-space matrix, translation x SCALE}"""
    wu = {}
    out = {}
    for n, (p, q, s) in zip(KEEPN, pose):
        m = Matrix.LocRotScale(p, q, s)
        par = PARENT[n]
        wu[n] = wu[par] @ m if par else m
        mb = C4 @ wu[n] @ CI
        mb.translation = mb.translation * SCALE
        out[n] = mb
    return out, wu


REST_B, REST_U = world_b(local_pose(ANIM["rest"]))

# Sequences shown in the GIFs (vanilla clip names; X2's Animator would cross-fade between them).
# ("clip", name, t0, t1|None) plays a range; ("hold", name, t|None, seconds) freezes a frame.
SEQ = {
    "idle": dict(xf=0, spec=[("clip", "idle1", 0, None)]),
    "run": dict(xf=0, spec=[("clip", "runLtoR", 0, None), ("clip", "runRtoL", 0, None)]),
    "fire": dict(xf=.12, spec=[("clip", "idle1", 0, .4), ("clip", "startshoot", 0, None), ("hold", "aim", 0, .25),
                               ("clip", "shoot", 0, None), ("clip", "shoot", 0, None), ("clip", "shoot", 0, None),
                               ("hold", "aim", 0, .2), ("clip", "endshoot", 0, None), ("clip", "idle1", .4, 1.0)]),
    "crouch_fire": dict(xf=.12, spec=[("clip", "idle1", 0, .3), ("clip", "lowcov_crouch", 0, None),
                                      ("clip", "lowcov_idle", 0, .5), ("clip", "lowcov_startshoot", 0, None),
                                      ("hold", "lowcov_aim", 0, .2), ("clip", "lowcov_shoot", 0, None),
                                      ("clip", "lowcov_shoot", 0, None), ("clip", "lowcov_endshoot", 0, None),
                                      ("clip", "lowcov_idle", .5, 1.0), ("clip", "lowcov_stand", 0, None),
                                      ("clip", "idle1", .3, .7)]),
    "hit": dict(xf=.1, spec=[("clip", "idle1", 0, .4), ("clip", "hitreact", 0, None), ("clip", "idle1", .4, .9)]),
    "death": dict(xf=.1, spec=[("clip", "idle1", 0, .4), ("clip", "death", 0, None), ("hold", "death", None, 1.0)]),
    "grenade": dict(xf=.12, spec=[("clip", "idle1", 0, .3), ("clip", "grenade_throw", 0, None),
                                  ("clip", "idle1", .3, .8)]),
}


def seq_poses(seq, fps):
    spec, xf = SEQ[seq]["spec"], SEQ[seq]["xf"]
    out = []
    for kind, name, a, b in spec:
        if kind == "clip":
            t1 = CLIPS[name]["length"] if b is None else b
            n = max(1, round((t1 - a) * fps))
            times = [a + k * (t1 - a) / n for k in range(n)]
        else:
            t = CLIPS[name]["length"] if a is None else a
            times = [t] * max(1, round(b * fps))
        prev = out[-1] if out and xf else None
        nx = max(1, round(xf * fps))
        for k, t in enumerate(times):
            p = clip_pose(name, t)
            if prev is not None and k < nx:
                p = blend(prev, p, (k + 1) / (nx + 1))
            out.append(p)
    return out

# ---------------------------------------------------------------- armature


PREF = {"Pelvis": "Spine", "Spine": "Spine1", "Spine1": "Neck", "Neck": "Head", "Clavicle": "UpperArm",
        "UpperArm": "Forearm", "Forearm": "Hand", "Thigh": "Calf", "Calf": "Foot"}
NODEFORM = ("Bip001", "Bip001 Prop1")


def split(n):
    parts = n.split(" ")
    side = parts[1] + " " if len(parts) > 2 and parts[1] in ("L", "R") else ""
    return side, parts[-1]


def build_armature():
    arm_d = bpy.data.armatures.new("Harridan_Skeleton")
    arm = bpy.data.objects.new("Harridan_Rig", arm_d)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    heads = {n: REST_B[n].translation.copy() for n in KEEPN}
    kids = {n: [c for c in KEEPN if PARENT[c] == n and not c.startswith("dummy")] for n in KEEPN}
    ebs = {}
    for n in KEEPN:
        eb = arm_d.edit_bones.new(n)
        side, key = split(n)
        h = heads[n]
        want = "Bip001 " + side + PREF[key] if key in PREF else None
        if n == "Bip001":
            tail = h + Vector((0, 0, .15))
        elif want in heads:
            tail = heads[want]
        elif kids[n]:
            tail = sum((heads[c] for c in kids[n]), Vector()) / len(kids[n])
        else:
            par = PARENT[n]
            d = h - heads[par] if par else Vector((0, 0, 1))
            if d.length < 1e-4:
                d = Vector((0, 0, 1))
            ln = .22 if key == "Head" else max(.35 * d.length, .025)
            tail = h + d.normalized() * ln
        if (tail - h).length < .01:
            tail = h + Vector((0, 0, .05))
        eb.head, eb.tail = h, tail
        eb.align_roll(REST_B[n].col[2].xyz)
        ebs[n] = eb
    for n in KEEPN:
        if PARENT[n]:
            ebs[n].parent = ebs[PARENT[n]]
            ebs[n].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for n in NODEFORM:
        arm_d.bones[n].use_deform = False
    arm_d.display_type = "STICK"
    return arm


def offsets(arm):
    E = {n: arm.data.bones[n].matrix_local.copy() for n in KEEPN}
    O = {n: REST_B[n].inverted() @ E[n] for n in KEEPN}
    return E, O


def apply_pose(arm, pose, E, O):
    wb, _ = world_b(pose)
    P = {n: wb[n] @ O[n] for n in KEEPN}
    for n in KEEPN:
        par = PARENT[n]
        basis = (E[n].inverted() @ E[par] @ P[par].inverted() @ P[n]) if par else E[n].inverted() @ P[n]
        arm.pose.bones[n].matrix_basis = basis
    return wb

# ---------------------------------------------------------------- skin weights


def seg_dist(p, a, b):
    ab = b - a
    t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def chain_weights(ob, verts, bones, power=6):
    segs = [(b, ob_arm.data.bones[b].head_local, ob_arm.data.bones[b].tail_local) for b in bones]
    for b in bones:
        if b not in ob.vertex_groups:
            ob.vertex_groups.new(name=b)
    for vi in verts:
        p = ob.data.vertices[vi].co
        ws = [(b, 1.0 / (seg_dist(p, a, t) + 1e-3) ** power) for b, a, t in segs]
        tot = sum(w for _, w in ws)
        ws = sorted(((b, w / tot) for b, w in ws), key=lambda x: -x[1])[:3]
        tot = sum(w for _, w in ws if w > .03)
        for b, w in ws:
            if w > .03:
                ob.vertex_groups[b].add([vi], w / tot, "REPLACE")


def piece_verts(ob, piece):
    g = ob.vertex_groups[piece].index
    return [v.index for v in ob.data.vertices if any(x.group == g for x in v.groups)]


def clear_bone_weights(ob, verts):
    for vg in ob.vertex_groups:
        if vg.name in KEEPN:
            vg.remove(verts)


def skin(arm):
    global ob_arm
    ob_arm = arm
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Harridan_")]
    body = bpy.data.objects["Harridan_Body"]
    # 1) heat weights on the flexible suit (Body), only trunk/limb bones deform during the solve
    core = [n for n in KEEPN if not any(k in n for k in ("Finger", "Toe", "dummy", "Prop1")) and n != "Bip001"]
    for b in arm.data.bones:
        b.use_deform = b.name in core
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for b in arm.data.bones:
        b.use_deform = b.name not in NODEFORM
    report = {"heat_bones": core}
    rigid = META["rigid_bind"]
    for ob in meshes:
        if ob is not body:
            ob.parent = arm
            ob.matrix_parent_inverse = Matrix()
            mod = ob.modifiers.new("Armature", "ARMATURE")
            mod.object = arm
        mod_name = ob.name.removeprefix("Harridan_")
        for vg in list(ob.vertex_groups):
            piece = vg.name
            if piece in KEEPN:
                continue
            verts = piece_verts(ob, piece)
            key = mod_name + "/" + piece
            side = piece[:2] if piece[:2] in ("L ", "R ") else ""
            if key in rigid:
                clear_bone_weights(ob, verts)
                bone = rigid[key]
                if bone not in ob.vertex_groups:
                    ob.vertex_groups.new(name=bone)
                ob.vertex_groups[bone].add(verts, 1.0, "REPLACE")
            if key in rigid and piece.endswith("boot"):
                # Flexing sole: the Psyon rolls onto its front toes in run/crouch/throw; a boot rigid on Foot drove its
                # toe tip 8-12 cm into the floor. The toe box follows Toe0 (outer front toe, stays flat on the floor);
                # Toe1 is not used: vanilla clips curl its chain up to 5 cm (x1.3: 7 cm) below the floor. 5 cm ramp.
                bones = ["Bip001 " + side + t for t in ("Foot", "Toe0")]
                for b in bones:
                    if b not in ob.vertex_groups:
                        ob.vertex_groups.new(name=b)
                ball = arm.data.bones[bones[1]].head_local.y
                for vi in verts:
                    y = ob.data.vertices[vi].co.y
                    t = max(0.0, min(1.0, (ball + .02 - y) / .05))
                    w = t * t * (3 - 2 * t)
                    ob.vertex_groups[bones[0]].add([vi], 1 - w, "REPLACE")
                    ob.vertex_groups[bones[1]].add([vi], w, "REPLACE")
                report.setdefault("boot_ball_y", {})[piece] = round(ball, 4)
            elif piece.endswith("glove"):
                clear_bone_weights(ob, verts)
                bone = "Bip001 " + side + "Hand"
                if bone not in ob.vertex_groups:
                    ob.vertex_groups.new(name=bone)
                ob.vertex_groups[bone].add(verts, 1.0, "REPLACE")
            elif "digit" in piece:
                k = {"0": "0", "1": "1", "2": "2", "shared": "2"}[piece.split()[-1]]
                f = "Bip001 " + side + "Finger" + k
                clear_bone_weights(ob, verts)
                chain_weights(ob, verts, ["Bip001 " + side + "Hand", f, f + "1", f + "2"])
    # 2) suit: limit to 4 influences (Unity default skin quality), normalise, report unweighted verts
    bpy.context.view_layer.objects.active = body
    with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body]):
        bpy.ops.object.vertex_group_limit_total(group_select_mode="BONE_DEFORM", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="BONE_DEFORM", lock_active=False)
    bone_idx = {vg.index for vg in body.vertex_groups if vg.name in KEEPN}
    zero = [v.index for v in body.data.vertices if not any(g.group in bone_idx and g.weight > 1e-4 for g in v.groups)]
    report["suit_unweighted_verts"] = len(zero)
    if zero:  # fallback: nearest core bone segment
        for vi in zero:
            p = body.data.vertices[vi].co
            b = min(core, key=lambda n: seg_dist(p, arm.data.bones[n].head_local, arm.data.bones[n].tail_local))
            body.vertex_groups[b].add([vi], 1.0, "REPLACE")
    report["suit_groups"] = sorted(vg.name for vg in body.vertex_groups if vg.name in KEEPN)
    return report

# ---------------------------------------------------------------- preview rifle (vanilla, never shipped)


def read_obj(path):
    vs, vts, faces = [], [], []
    for line in open(path, encoding="utf-8"):
        t = line.split()
        if not t:
            continue
        if t[0] == "v":
            vs.append(Vector((-float(t[1]), float(t[2]), float(t[3]))))  # undo UnityPy's X flip -> Unity mesh space
        elif t[0] == "vt":
            vts.append((float(t[1]), float(t[2])))
        elif t[0] == "f":
            faces.append([tuple(int(x) - 1 if x else -1 for x in (c.split("/") + ["", ""])[:2]) for c in t[1:]])
    return vs, vts, faces


def add_rifle(arm):
    meta = json.loads((RIG / "prop/rifle.json").read_text())
    palm = REST_U["dummy_rifle"]
    S = Matrix.Diagonal((SCALE, SCALE, SCALE, 1))
    to_b = S @ C4 @ palm
    img = None
    objs = []
    for part in meta["parts"]:
        chain = Matrix()
        for c in part["chain"]:
            chain = chain @ Matrix.LocRotScale(Vector(c["p"]), Quaternion((c["q"][3], *c["q"][:3])), Vector(c["s"]))
        vs, vts, faces = read_obj(RIG / "prop" / part["obj"])
        me = bpy.data.meshes.new("PreviewRifle_" + part["chain"][-1]["name"])
        bm = bmesh.new()
        bv = [bm.verts.new((to_b @ chain @ v.to_4d()).to_3d()) for v in vs]
        uvl = bm.loops.layers.uv.new("UV")
        for f in faces:
            try:
                face = bm.faces.new([bv[i] for i, _ in f])
            except ValueError:
                continue
            for loop, (_, ti) in zip(face.loops, f):
                if ti >= 0:
                    loop[uvl].uv = vts[ti]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if img is None and "tex" in part:
            img = bpy.data.images.load(str(RIG / "prop" / part["tex"]))
        mat = bpy.data.materials.new("m_preview_rifle")
        tree = mat.node_tree
        bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Roughness"].default_value = .45
        if img:
            tx = tree.nodes.new("ShaderNodeTexImage")
            tx.image = img
            tree.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
        me.materials.append(mat)
        ob.parent = arm
        vg = ob.vertex_groups.new(name="dummy_rifle")
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        objs.append(ob)
    return objs

# ---------------------------------------------------------------- build


def keyframe_actions(arm, E, O, fps=30):
    arm.animation_data_create()
    made = []
    for seq in SEQ:
        act = bpy.data.actions.new("harridan_" + seq)
        act.use_fake_user = True
        arm.animation_data.action = act
        for f, pose in enumerate(seq_poses(seq, fps)):
            apply_pose(arm, pose, E, O)
            for n in KEEPN:
                pb = arm.pose.bones[n]
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=f + 1, group=n)
        made.append((act.name, f + 1))
    arm.animation_data.action = bpy.data.actions["harridan_idle"]
    return made


def build():
    bpy.ops.wm.open_mainfile(filepath=str(H / "harridan.blend"))
    sc = bpy.context.scene
    sc.render.fps = 30
    arm = build_armature()
    E, O = offsets(arm)
    report = skin(arm)
    add_rifle(arm)
    report["actions"] = keyframe_actions(arm, E, O)
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
    sc.frame_start, sc.frame_end = 1, dict(report["actions"])["harridan_idle"]
    # skeleton data for other tools
    skel = {"source": ANIM["rig"], "prefab": ANIM.get("prefab"), "scale": SCALE,
            "axes": "Blender armature space (faces -Y, up +Z, metres), x1.30",
            "bones": [{"name": n, "parent": PARENT[n], "head": list(map(lambda v: round(v, 5), arm.data.bones[n].head_local)),
                       "tail": list(map(lambda v: round(v, 5), arm.data.bones[n].tail_local)),
                       "rest_matrix": [list(map(lambda v: round(v, 6), r)) for r in REST_B[n]],
                       "deform": arm.data.bones[n].use_deform} for n in KEEPN]}
    (RIG / "harridan_skeleton.json").write_text(json.dumps(skel, indent=1))
    (RIG / "weights_report.json").write_text(json.dumps(report, indent=1))
    bpy.ops.wm.save_as_mainfile(filepath=str(H / "harridan_rigged.blend"))
    print("[rig] built", json.dumps(report)[:600], flush=True)

# ---------------------------------------------------------------- render


def setup_render(res):
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    ee = sc.eevee
    for attr, val in (("taa_render_samples", 32), ("use_shadows", True), ("use_raytracing", False),
                      ("shadow_ray_count", 2), ("shadow_step_count", 8)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    # world: bright neutral ambient for the model, dark grey backdrop for the camera (like the Workbench sheets)
    w = bpy.data.worlds.new("AnimStudio")
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    amb = nt.nodes.new("ShaderNodeBackground")
    amb.inputs["Color"].default_value = (.62, .64, .68, 1)
    amb.inputs["Strength"].default_value = .42
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (.045, .045, .048, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    def light(name, kind, rot, energy, **kw):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        for k, v in kw.items():
            setattr(ld, k, v)
        ob = bpy.data.objects.new(name, ld)
        ob.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(ob)
        return ob
    light("Key", "SUN", (40, 0, -35), 2.1, angle=math.radians(14), color=(1, .97, .93))
    light("Rim", "SUN", (-60, 0, 160), 1.1, angle=math.radians(10), color=(.85, .9, 1))
    fill = light("Fill", "SUN", (70, 0, 60), .45, angle=math.radians(30), color=(.9, .93, 1))
    fill.data.use_shadow = False
    # floor: neutral grey, catches the soft key shadow
    me = bpy.data.meshes.new("Floor")
    r = 40
    me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("Floor", me)
    sc.collection.objects.link(fl)
    m = bpy.data.materials.new("m_floor")
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (.11, .11, .115, 1)
    bs.inputs["Roughness"].default_value = .9
    me.materials.append(m)
    cd = bpy.data.cameras.new("AnimCam")
    cam = bpy.data.objects.new("AnimCam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.type = "ORTHO"
    cd.ortho_scale = 2.6
    cd.clip_end = 200
    return sc, cam


def aim_cam(cam, d, target):
    d = Vector(d).normalized()
    cam.location = target + d * 30
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def render():
    out = Path(argv[1])
    opts, seqs, it = {"--fps": "20", "--res": "640", "--ortho": "2.6", "--cz": ".98", "--dir": ".72,-.72,.30", "--frames": ""}, [], iter(argv[2:])
    for a in it:
        if a in opts:
            opts[a] = next(it)
        else:
            seqs.append(a)
    fps, res = float(opts["--fps"]), int(opts["--res"])
    seqs = seqs or list(SEQ)
    arm = bpy.data.objects["Harridan_Rig"]
    arm.animation_data.action = None
    E, O = offsets(arm)
    sc, cam = setup_render(res)
    cam.data.ortho_scale = float(opts["--ortho"])
    target = Vector((0, 0, float(opts["--cz"])))
    view = tuple(float(x) for x in opts["--dir"].split(","))
    only = {int(x) for x in opts["--frames"].split(",") if x}
    stats = {}
    for seq in seqs:
        turn = seq == "turntable"
        poses = seq_poses("idle", fps) * 2 if turn else seq_poses(seq, fps)
        d = out / seq
        d.mkdir(parents=True, exist_ok=True)
        feet = []
        for f, pose in enumerate(poses):
            if only and f not in only:
                continue
            if turn:
                a = math.radians(-90 + 360 * f / len(poses))
                aim_cam(cam, (math.cos(a), math.sin(a), .30), target)
            else:
                aim_cam(cam, view, target)
            wb = apply_pose(arm, pose, E, O)
            feet.append([round(wb["Bip001 " + s + " Foot"].translation.z, 4) for s in ("L", "R")])
            sc.render.filepath = str((d / f"f_{f:03d}.png").resolve())
            bpy.ops.render.render(write_still=True)
        stats[seq] = dict(frames=len(poses), fps=fps, foot_z_min=min(min(x) for x in feet), foot_z_max=max(max(x) for x in feet))
        print(f"[rig] rendered {seq}: {len(poses)} frames", flush=True)
    (out / "render_stats.json").write_text(json.dumps(stats, indent=1))


def analyze():
    """Per sequence: floor penetration per mesh, suit edge stretch/compression, planted-foot drift.
    -> rig/anim_report.json.  Usage: ... harridan_rigged.blend --python harridan_rig.py -- analyze"""
    import numpy as np
    arm = bpy.data.objects["Harridan_Rig"]
    arm.animation_data.action = None
    E, O = offsets(arm)
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Harridan_")]
    body = bpy.data.objects["Harridan_Body"]
    suit = set(piece_verts(body, "Flight suit"))
    edges = np.array([e.vertices[:] for e in body.data.edges if e.vertices[0] in suit and e.vertices[1] in suit])
    rest = np.array([v.co[:] for v in body.data.vertices])
    rlen = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    rep = {}
    for seq in SEQ:
        poses = seq_poses(seq, 20)
        minz = {o.name: 9.0 for o in meshes}
        st_hi, st_lo, worst = 0, 9, None
        foot0, drift = None, 0
        for f, pose in enumerate(poses):
            wb = apply_pose(arm, pose, E, O)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            for o in meshes:
                me = o.evaluated_get(dg).to_mesh()
                co = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                minz[o.name] = min(minz[o.name], float(co[:, 2].min()))
                if o is body:
                    ln = np.linalg.norm(co[edges[:, 0]] - co[edges[:, 1]], axis=1) / rlen
                    if ln.max() > st_hi:
                        st_hi = float(ln.max())
                        mid = (rest[edges[ln.argmax(), 0]] + rest[edges[ln.argmax(), 1]]) / 2
                        worst = dict(frame=f, rest_pos=[round(float(x), 3) for x in mid])
                    st_lo = min(st_lo, float(ln.min()))
                o.evaluated_get(dg).to_mesh_clear()
            ft = [wb["Bip001 " + s + " Foot"].translation.xy for s in ("L", "R")]
            if foot0 is None:
                foot0 = ft
            drift = max(drift, max((a - b).length for a, b in zip(ft, foot0)))
        rep[seq] = dict(frames=len(poses), min_z={k.removeprefix("Harridan_"): round(v, 3) for k, v in minz.items()},
                        suit_edge_stretch_max=round(st_hi, 3), suit_edge_compress_min=round(st_lo, 3),
                        worst_stretch=worst, foot_xy_drift_max_m=round(drift, 3))
        print("[rig] analyze", seq, json.dumps(rep[seq]), flush=True)
    (RIG / "anim_report.json").write_text(json.dumps(rep, indent=1))


if MODE == "build":
    build()
elif MODE == "render":
    render()
elif MODE == "analyze":
    analyze()
