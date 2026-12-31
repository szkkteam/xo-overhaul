#!/usr/bin/env python3
"""Inspect/extract vanilla Xenonauts 2 art from the core AssetBundles (needs: pip install UnityPy; tested 1.25.4).
Output goes to art/_reference/extracted/ (git-ignored; game-owned — reference only, never ship as-is) or to --out.
Writing into reference/ or the game install is refused.

  python tools/art/unity_extract.py textures <regex> [--out art/<mod>/tmp]   export matching Texture2D/Sprite as PNG
  python tools/art/unity_extract.py mesh <regex> [--out art/<mod>/tmp]       export Mesh(es) whose name matches as OBJ
        + stats (tris per submesh, verts, AABB min/max in mesh units)
  python tools/art/unity_extract.py prefab <asset-path-regex> [--all] [--props] GameObject tree: transforms, components,
        scripts (class/assembly), meshes (tris/verts/AABB), skinned renderers (bones/root), materials + shader +
        texture slots (name, size, format); --props also prints material floats/colours

Asset paths are those of `python tools/x2.py asset <regex>` (e.g. prefab/groundcombat/item/weapon/human_ballistic_rifle.prefab).
Prefab dumps auto-load the model/material/shader/texture bundles (UnityPy loads lazily, ~20 s) so external refs resolve.
Mesh export note: UnityPy's OBJ flips X (Unity left-handed → OBJ right-handed); Blender's OBJ importer then maps
OBJ Y-up → Blender Z-up. Unity +Z (vanilla barrel axis) ends up as Blender -Y.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import x2  # noqa: E402

PROTECTED = [ROOT / "reference", "C:/Steam/steamapps/common/Xenonauts2"]

try:
    import UnityPy
    from UnityPy.enums import TextureFormat
except ImportError:
    sys.exit("UnityPy missing — ask the user, then: python -m pip install UnityPy")

DEP_RX = re.compile(r"generated_(model|material|shader|texture)_")


def bundles_for(rx):
    idx = x2.core_assets()
    hits = {p: b for p, b in idx.items() if re.search(rx, p, re.I)}
    if not hits:
        sys.exit("no asset matches in the core index")
    return hits


def load_env(bundle_names, deps=False):
    names = set(bundle_names)
    if deps:
        names |= {p.name for p in x2.bundle_dir().glob("generated_*") if p.suffix != ".manifest" and DEP_RX.match(p.name)}
    return UnityPy.load(*[str(x2.bundle_dir() / b) for b in sorted(names)])


def container_items(env, rx):
    for path, ref in env.container.items():
        rel = path.lower().removeprefix("assets/assets/xenonauts/")
        if re.search(rx, rel, re.I):
            yield rel, ref


def deref(pptr):
    """PPtr → (ObjectReader, parsed object) or (None, None); resolves across loaded bundles."""
    try:
        if pptr is None or pptr.m_PathID == 0:
            return None, None
        o = pptr.deref()
        return o, o.read()
    except Exception:  # noqa: BLE001 — missing dependency bundle / stripped type
        return None, None


def mesh_stats(m):
    tris = [s.indexCount // 3 for s in m.m_SubMeshes]
    c, e = m.m_LocalAABB.m_Center, m.m_LocalAABB.m_Extent
    lo = tuple(round(a - b, 3) for a, b in ((c.x, e.x), (c.y, e.y), (c.z, e.z)))
    hi = tuple(round(a + b, 3) for a, b in ((c.x, e.x), (c.y, e.y), (c.z, e.z)))
    size = tuple(round(2 * v, 3) for v in (e.x, e.y, e.z))
    return f"tris={sum(tris)} {tris if len(tris) > 1 else ''} verts={m.m_VertexData.m_VertexCount} aabb={lo}..{hi} size={size}"


def tex_desc(tx):
    try:
        fmt = TextureFormat(tx.m_TextureFormat).name
    except ValueError:
        fmt = tx.m_TextureFormat
    return f"{tx.m_Name} {tx.m_Width}x{tx.m_Height} {fmt}"


def cmd_textures(a):
    env = load_env(bundles_for(a.regex).values())
    out = Path(a.out)
    n = 0
    # each UI png is a Texture2D + a Sprite under the same container path (Sprite = cropped rect): keep the texture
    found = {}
    for rel, ref in container_items(env, a.regex):
        obj = ref.deref() if hasattr(ref, "deref") else ref
        if obj.type.name in ("Texture2D", "Sprite") and (obj.type.name == "Texture2D" or rel not in found):
            found[rel] = obj
    for rel, obj in found.items():
        data = obj.read()
        dst = out / Path(rel).with_suffix(".png")
        dst.parent.mkdir(parents=True, exist_ok=True)
        data.image.save(dst)
        print(f"{dst}  {data.image.width}x{data.image.height} {obj.type.name}")
        n += 1
    print(f"{n} textures")


def cmd_mesh(a):
    names = [b for b in (p.name for p in x2.bundle_dir().glob("generated_model_*")) if not b.endswith(".manifest")]
    env = load_env(names)
    out = Path(a.out)
    n = 0
    seen = {}
    for obj in env.objects:
        if obj.type.name == "Mesh":
            m = obj.read()
            if re.search(a.regex, m.m_Name, re.I):
                k = seen[m.m_Name] = seen.get(m.m_Name, 0) + 1  # same name can exist in several bundles/variants
                dst = out / "mesh" / f"{m.m_Name}{'' if k == 1 else f'__{k}'}.obj"
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(m.export(), encoding="utf-8")
                print(f"{dst}  {mesh_stats(m)}")
                n += 1
    print(f"{n} meshes")


def cmd_prefab(a):
    hits = bundles_for(a.regex)
    env = load_env(list(hits.values()), deps=True)
    ind = lambda d: "  " * d  # noqa: E731

    def material(mp, d):
        _, mat = deref(mp)
        if mat is None:
            return f"{ind(d)}     material <unresolved>"
        _, sh = deref(mat.m_Shader)
        shn = (sh.m_ParsedForm.m_Name if getattr(sh, "m_ParsedForm", None) else getattr(sh, "m_Name", "?")) if sh else "?"
        lines = [f"{ind(d)}     material {mat.m_Name} <{shn}>"]
        props = mat.m_SavedProperties
        for slot, env_ in props.m_TexEnvs:
            _, tx = deref(env_.m_Texture)
            if tx is not None:
                lines.append(f"{ind(d)}       {slot} = {tex_desc(tx)}")
        if a.props:
            lines.append(f"{ind(d)}       floats {[(k, round(v, 3)) for k, v in props.m_Floats]}")
            lines.append(f"{ind(d)}       colors {[(k, tuple(round(x, 2) for x in (v.r, v.g, v.b, v.a))) for k, v in props.m_Colors]}")
        return "\n".join(lines)

    def describe(go, d=0):
        print(f"{ind(d)}■ {go.m_Name}  layer={go.m_Layer} tag={getattr(go, 'm_TagString', '')}{'' if getattr(go, 'm_IsActive', True) else '  [INACTIVE]'}")
        children = []
        for c in go.m_Component:
            o, t = deref(c.component)
            if o is None:
                print(f"{ind(d)}   - <unresolved component>")
                continue
            kind = o.type.name
            extra = ""
            if kind in ("Transform", "RectTransform"):
                extra = f" pos={_v(t.m_LocalPosition)} rot={_v(t.m_LocalRotation)} scale={_v(t.m_LocalScale)}"
                children = t.m_Children
            elif kind == "MonoBehaviour":
                _, st = deref(t.m_Script)
                extra = f" script={st.m_Namespace}.{st.m_ClassName} [{st.m_AssemblyName}]" if st else " script=<unresolved>"
            elif kind == "MeshFilter":
                _, m = deref(t.m_Mesh)
                extra = f" mesh={m.m_Name} {mesh_stats(m)}" if m else " mesh=<unresolved>"
            elif kind in ("BoxCollider", "SphereCollider", "CapsuleCollider"):
                extra = " " + " ".join(f"{k}={_v(getattr(t, k))}" for k in ("m_Center", "m_Size", "m_Radius", "m_Height") if hasattr(t, k))
            print(f"{ind(d)}   - {kind}{extra}")
            if kind == "SkinnedMeshRenderer":
                _, m = deref(t.m_Mesh)
                _, rb = deref(t.m_RootBone)
                rbn = deref(rb.m_GameObject)[1].m_Name if rb else "?"
                print(f"{ind(d)}     bones={len(t.m_Bones)} root={rbn} mesh={m.m_Name + ' ' + mesh_stats(m) if m else '<unresolved>'}")
            if kind in ("MeshRenderer", "SkinnedMeshRenderer"):
                for mp in t.m_Materials:
                    print(material(mp, d))
        for ch in children:
            _, t = deref(ch)
            if t is not None:
                _, go_c = deref(t.m_GameObject)
                if go_c is not None:
                    describe(go_c, d + 1)

    for rel, ref in container_items(env, a.regex):
        if not rel.endswith(".prefab"):
            continue
        print(f"=== {rel}  [{hits.get(rel, '?')}]")
        obj = ref.deref() if hasattr(ref, "deref") else ref
        if obj.type.name == "GameObject":
            describe(obj.read())
        else:
            print(f"(container entry is {obj.type.name})")
        if not a.all:
            break


def _v(v):
    if isinstance(v, (int, float)):
        return f"{v:.3g}"
    ks = [k for k in ("x", "y", "z", "w") if hasattr(v, k)]
    return "(" + ",".join(f"{getattr(v, k):.3g}" for k in ks) + ")" if ks else str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("textures", cmd_textures), ("mesh", cmd_mesh)):
        p = sp.add_parser(name); p.add_argument("regex"); p.add_argument("--out", default=str(ROOT / "art" / "_reference" / "extracted"))
        p.set_defaults(fn=fn)
    p = sp.add_parser("prefab"); p.add_argument("regex"); p.add_argument("--all", action="store_true")
    p.add_argument("--props", action="store_true"); p.set_defaults(fn=cmd_prefab)
    a = ap.parse_args()
    if hasattr(a, "out"):
        out = Path(a.out).resolve()
        game = [Path(x).resolve() for x in PROTECTED]
        if any(out == g or g in out.parents for g in game):
            ap.error(f"--out {out} is read-only ground truth (reference/ or the game); use art/<mod>/tmp")
    a.fn(a)


if __name__ == "__main__":
    main()
