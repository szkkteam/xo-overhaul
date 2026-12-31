"""Parse a `unity_extract.py prefab` dump, compute world positions of the Bip001 bones, and write them in
Blender axes (Unity (x,y,z) -> Blender (-x,-z,y): faces -Y, up +Z, metres).

python art/xo_enemies/harridan/src/psyon_joints.py art/xo_enemies/harridan/ref/psyon_prefab_dump.txt art/xo_enemies/harridan/ref/psyon_joints.json
"""
import json
import re
import sys

LINE = re.compile(r"^(\s*)■ (.+?)  layer=")
TR = re.compile(r"Transform pos=\(([^)]*)\) rot=\(([^)]*)\)")


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qrot(q, v):
    x, y, z, w = q
    p = (v[0], v[1], v[2], 0.0)
    qc = (-x, -y, -z, w)
    r = qmul(qmul(q, p), qc)
    return r[:3]


def main(dump, out):
    lines = open(dump, encoding="utf-8").read().splitlines()
    stack = []  # (indent, name, wpos, wrot)
    joints = {}
    i = 0
    while i < len(lines):
        m = LINE.match(lines[i])
        if m:
            ind = len(m.group(1))
            name = m.group(2)
            t = TR.search(lines[i + 1]) if i + 1 < len(lines) else None
            pos = tuple(float(v) for v in t.group(1).split(",")) if t else (0, 0, 0)
            rot = tuple(float(v) for v in t.group(2).split(",")) if t else (0, 0, 0, 1)
            while stack and stack[-1][0] >= ind:
                stack.pop()
            if stack:
                _, _, pp, pr = stack[-1]
                rp = qrot(pr, pos)
                wp = (pp[0] + rp[0], pp[1] + rp[1], pp[2] + rp[2])
                wr = qmul(pr, rot)
            else:
                wp, wr = pos, rot
            stack.append((ind, name, wp, wr))
            if name.startswith("Bip001") or name in ("LeftPalm", "RightPalm"):
                joints[name] = [round(-wp[0], 4), round(-wp[2], 4), round(wp[1], 4)]
        i += 1
    json.dump({"axes": "Blender (faces -Y, up +Z, metres); from prefab Skeleton default pose",
               "joints": joints}, open(out, "w"), indent=1)
    for k in ("Bip001 Pelvis", "Bip001 L Thigh", "Bip001 L Calf", "Bip001 L Foot", "Bip001 L Toe0", "Bip001 Spine",
              "Bip001 Spine1", "Bip001 Neck", "Bip001 Head", "Bip001 L Clavicle", "Bip001 L UpperArm",
              "Bip001 L Forearm", "Bip001 L Hand", "Bip001 L Finger11"):
        print(f"{k:22s} {joints.get(k)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
