"""Does the module `aispeed` give the same values as the game? Without starting the game, on boards from real missions.

  python mods/_xo_next/src/AiSpeed/Tests/run.py [sight | steps]        spoils one value of that part on purpose: the run must then report it

Boards: walls, floors and units of the mission saves our harness has left (tools/harness/xo_*/Saves), one save per map. For each board the game's own
VisibilityLayer.UpdateVisibility runs with and without the module's hook, again after every change: a wall or door gone or back, a tile blocked, a floor
gone. On the same boards the steps from random units are compared with the game's own search, and the lookup of the hazard ways with a list kept by hand. Every value is compared. Exit code 1 = a difference. Takes about a minute. Needs the Mono of our Unity version, as tools/xo_hookcheck.py.
"""
import base64, glob, gzip, json, os, random, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import x2  # noqa: E402

MONO = Path(os.environ.get("UNITY_EDITOR", "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor")) / "Data/MonoBleedingEdge"
MANAGED = x2.game_dir() / "Xenonauts2_Data" / "Managed"
VANILLA = ROOT / "reference/vanilla/template"
NATURES = {
    "Sight": {"WallOpaque": 1, "FloorOpaque": 2},
    "Layer": {"Floor": 1, "Prop": 2, "DividerA": 4, "DividerB": 8, "Divider": 12, "DividerDiagonalA": 16, "DividerDiagonalB": 32, "DividerDiagonal": 48, "Actor": 64, "Meta": 128,
              "Ceiling": 256, "Decorative": 512, "EditorOnly": 1024, "Container": 2048},
    "Pathing": {"Impassable": 1, "Walkable": 2, "Flyable": 4, "Vaultable": 8, "Climbable": 16, "Interactable": 32, "Occupied": 64, "Teleporter": 128, "Staircase": 256,
                "FloorTransition": 1024, "DontStop": 2048, "AllowOffsetTransition": 4096},
}


def find(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r is not None:
                return r


def value(nature, text):
    names = [n.strip() for n in str(text).split(",") if n.strip() not in ("", "None")]
    return sum({n: NATURES[nature][n] for n in names}.values()) if len(names) < 2 else __import__("functools").reduce(lambda a, n: a | NATURES[nature][n], names, 0)


def template(path, seen={}):
    """Natures of a template of the game, with those of its parents."""
    path = path.split("GC-::-")[-1]
    if path not in seen:
        file, own = VANILLA / "groundcombat" / path, {}
        if not file.exists():
            seen[path] = {}  # ours or gone: no walls among them
            return {}
        asset = json.loads(file.read_text(encoding="utf-8-sig"))["asset"]
        parent = (asset.get("Parent") or {}).get("$content", "")
        if "GC-::-" in parent:
            own.update(template(parent))
        for c in asset.get("_components", []):
            if c.get("$t") in NATURES:
                own[c["$t"]] = value(c["$t"], c.get("$content"))
        for x in (asset.get("_excluded") or {}).get("$content", []):
            for n in NATURES:
                if str(x.get("type", "")).endswith(n + "Component"):
                    own.pop(n, None)
        seen[path] = own
    return seen[path]


def column(state, component):
    """Entity id -> saved value. The ids are stored as distances."""
    i, out = state["ComponentIDs"].get(component), {}
    if i is None:
        return out
    m = state["ComponentMatrix"][i]
    for ids, v in zip(m["ComponentIndicesV2"], m["ComponentAliases"]):
        at = 0
        for d in ids:
            at += d
            out[at] = v
    return out


def bit(text, k):
    b = base64.b64decode(text) if text else b""
    return k // 8 < len(b) and b[k // 8] >> k % 8 & 1


def board(state, out):
    foot, ref = column(state, "Common.Components.FootprintComponent"), column(state, "Artitas.Components.TemplateReferenceComponent")
    # Things in a bag have a board of their own; the map is the largest one. The first mention holds the size, the others point to it.
    sizes = {x.get("$id") or x["$valueid"]: x["$content"] for x in iter_dicts(state) if ("$id" in x or "$valueid" in x) and isinstance(x.get("$content"), list) and len(x["$content"]) == 5 and x["$content"][3] == 0.5}
    mine, size = max(sizes.items(), key=lambda s: s[1][0] * s[1][1] * s[1][2])
    floors, width, depth = size[:3]
    saved = {n: column(state, f"Xenonauts.GroundCombat.Boards.Natures.{n}Component") for n in NATURES}
    index = {n: state["ComponentTypes"].index(f"Xenonauts.GroundCombat.Boards.Natures.{n}Component") for n in NATURES}
    things = []
    for e, f in foot.items():
        param = f.get("boardParam") if isinstance(f.get("boardParam"), dict) else {}  # written without a number: not the map
        if mine not in (param.get("$ref"), param.get("$id")):
            continue
        t = template(ref[e]["$content"]) if e in ref else {}
        natures = []
        for n in NATURES:
            own = e in saved[n]
            replaced, gone = bit(state["TemplatedComponents"][e], index[n]), bit(state["StrippedTemplatedComponents"][e], index[n])
            if own and (n not in t or replaced):
                v = saved[n][e]
                natures.append(value(n, v["$content"] if isinstance(v, dict) else v))
            else:
                natures.append(t.get(n, 0) if own or gone or not replaced else 0)
        slots = [s for s in f.get("addresses", []) if 0 <= s < floors * width * depth]
        if slots and any(natures):
            things.append((natures, slots))
    with open(out, "wb") as w:
        w.write(struct.pack("<4i", floors, width, depth, len(things)))
        for natures, slots in things:
            w.write(struct.pack(f"<4i{len(slots)}i", *natures, len(slots), *slots))
    return floors, width, depth, len(things), sum(1 for n, _ in things if n[0] & 1)


def iter_dicts(o):
    stack = [o]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            yield x
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)


def main():
    env = dict(os.environ, MONO_PATH=str(MANAGED))
    refs = [f"-r:{MANAGED / d}.dll" for d in ("0Harmony", "log4net", "netstandard", "UnityEngine.CoreModule", "Assembly-CSharp", "Assembly-CSharp-firstpass", "Artitas", "Sirenix.Serialization", "Sirenix.Serialization.Config", "Sirenix.OdinInspector.Attributes")
            if (MANAGED / f"{d}.dll").exists()]
    dll = Path(os.environ.get("XO_DLL") or HERE.parents[2] / "assembly/common/XoOverhaul.dll")  # another build, with its assembly/common/aispeed.json beside it
    with tempfile.TemporaryDirectory(prefix="xo_aispeed_", ignore_cleanup_errors=True) as tmp:
        def run(*cmd, env=env):
            p = subprocess.run([str(MONO / "bin/mono.exe"), *map(str, cmd)], cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=300)
            return p.returncode, p.stdout
        code, text = run(MONO / "lib/mono/4.5/csc.exe", "-nologo", "-nowarn:1701,1702", "-out:t.exe", *refs, HERE / "Program.cs", env=None)
        if code:
            sys.exit(text)
        maps = {}
        for f in sorted(glob.glob(str(ROOT / "tools/harness/xo_*/Saves/*/*.json")), key=os.path.getmtime):
            save = json.loads(Path(f).read_text(encoding="utf-8-sig"))
            name = find(save, "map")
            if name:
                maps[str(name.get("&v") if isinstance(name, dict) else name).split("/")[-1]] = find(save, "worldData")
        if not maps:  # cleared up: the checks that need no map still count
            code, text = run("t.exe", "test", MANAGED, dll, "ok")
            print(text)
            sys.exit(code)
        for name, data in maps.items():
            Path(tmp, name + ".bin").write_bytes(gzip.decompress(base64.b64decode(data)))
        code, text = run("t.exe", "dump", *[n + ".bin" for n in maps])
        for name in maps:
            j = Path(tmp, name + ".json")
            if not j.exists():
                sys.exit(f"{name} cannot be read:\n{text[-2000:]}")
            try:
                print("%-28s floors %d, %d x %d slots, %d things, %d of them block sight" % (name, *board(json.loads(j.read_text(encoding="utf-8-sig")), Path(tmp, name + ".board"))), flush=True)
            except ValueError as e:  # a save without a board of its own: said, not hidden
                print(f"{name}: left out, no board in its newest save ({e})", flush=True)
        code, text = run("t.exe", "test", MANAGED, dll, (sys.argv[1:] or ["ok"])[0], *[n + ".board" for n in maps if Path(tmp, n + ".board").exists()])
        print(text.strip())
        sys.exit(0 if "RESULT ok" in text else 1)


if __name__ == "__main__":
    main()
