"""Is every id that a saved game may hold still there? Without the game, a few seconds.

  python tools/xo_ids.py [MOD] [-v]        MOD = folder under mods/ or a path, default _xo_next
  python tools/xo_ids.py --record MOD      adds the ids of a released mod to xo_shipped_ids.json (xo_release.py does it by itself)
  python tools/xo_ids.py --selftest        the fixtures only: a mod that lacks one id of each kind must fail (also run before every check)

A save names our things and does not copy them, so an id that shipped may never be renamed or deleted. Every id that ever shipped
stands in tools/xo_shipped_ids.json. Exit code 1: something is missing and not listed in REMOVED.
"""
import argparse, json, os, re, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VANILLA = ROOT / "reference" / "vanilla"
SHIPPED = Path(__file__).with_name("xo_shipped_ids.json")  # {kind: [ids]}

# Left out on purpose: (kind, id as this tool prints it) -> why no save can break. An entry that is not needed (any more) is an error too.
REMOVED = {}

GONE = re.compile(r"xo\.(track|skill)\b|xo\.pick\.\w+\.(high_ground|quickdraw|belt_fed|pack_mule|leap|old_hand|lone_wolf)$")  # tracks and skills, taken out on purpose with code 1.22.0: Upkeep.cs takes their points back and deletes the notes. Seven abilities of 2.4.0, out with 1.23.0: Upkeep.cs lets those soldiers choose again
NOT_SAVED = {"xo.autotest"}  # texts in the DLL that look like notes: the door for the test harness
KINDS = {"research": "research projects", "engineering": "engineering projects", "template": "other templates", "data": "data files", "enum": "values added to a list of the game",
         "text": "localisation keys", "picture": "pictures", "bundle": "models and pictures in bundles", "note": "saved notes of our code", "note id": "ids inside saved notes", "type": "saved types of our code"}
SAVED_TYPE = re.compile(r"\b(?:class|struct)\s+(\w+)(?:<[^>]*>)?\s*:\s*[^{]*\b\w*(?:Component|Link|Group|Tag|Effect|Prerequisite|Objective|Modifier|Producer|AbilityDefinition|ActParameters)\b")


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def files_of(mod, top):
    """(path below the mod in lower case with /, full path) of every file. Path.rglob and relative_to took 20 s for all slices."""
    n = len(str(mod)) + 1
    for folder, _, names in os.walk(mod / top):
        for name in names:
            full = os.path.join(folder, name)
            yield full[n:].replace("\\", "/").lower(), Path(full)


def ids(mod, vanilla):
    """{kind: set of ids} of one mod. Files that only replace a vanilla file do not count: without them the save finds the vanilla one."""
    got = {k: set() for k in KINDS}
    for top in ("template", "data", "texture"):
        for rel, full in files_of(mod, top):
            if rel.endswith(".csv"):
                got["text"] |= {l.split(",")[0].strip('"\ufeff ') for l in full.read_text(encoding="utf-8-sig").splitlines()[1:] if l.strip()}
            elif rel.endswith(".png") and top == "texture":
                got["picture"].add(rel)  # also our new look on a picture of the game: the vanilla reference holds no pictures to tell
            elif rel.endswith(".json") and not os.path.exists(f"{vanilla}/{rel}"):
                m = re.match(r"template/strategy/projects/(research|engineering)/(.+)\.json$", rel)
                got[m[1] if m else top].add(m[2] if m else rel[:-5])
    # lists of the game (ranks, aircraft types, ...): patches in patches/ name their target, others lie at its path
    for rel, full in [*files_of(mod, "patches"), *files_of(mod, "data")]:
        if not rel.endswith(".patch") or not rel.startswith("patches/") and "/enums/" not in rel:
            continue
        d = load(full)
        target = (d.get("target") if isinstance(d, dict) else None) or rel[:-6]
        if "/enums/" in str(target):
            ops = d.get("operations", []) if isinstance(d, dict) else d
            got["enum"] |= {f"{Path(target).stem}: {o['value']}" for o in ops if o.get("op") == "add" and isinstance(o.get("value"), (str, int))}
    for f in (mod / "assetbundle").rglob("*.manifest"):
        got["bundle"] |= {l[2:].strip().lower() for l in f.read_text(encoding="utf-8").split("\nAssets:")[-1].splitlines() if l.startswith("- Assets/")}
    code = mod / "assembly"
    for f in code.rglob("*.dll"):  # what ships, not the source: .NET keeps texts as UTF-16
        got["note"] |= {n for x in re.findall(rb"x\x00o\x00(?:[\w.\-]\x00)+", f.read_bytes()) if re.match(r"xo\w*\.[\w.]", n := x.decode("utf-16-le"))} - NOT_SAVED
    got["note id"] = note_ids(code / "common")
    for f in (mod / "src").rglob("*.cs"):
        if "obj" not in f.relative_to(mod).parts:
            got["type"] |= set(SAVED_TYPE.findall(f.read_text(encoding="utf-8-sig")))
    return got


def note_ids(folder):
    """The part behind a note's name comes from our own tables: xo.skill.<id>, xo.mut.<id>, ..."""
    out = set()

    def table(name):
        return load(folder / name) if (folder / name).exists() else {}
    for t in table("skills.json").get("tracks", []):
        out.add(f"xo.track = {t['id']} ({t['key']})")  # the save holds the number
        for rank in t["skills"].values():  # version 1 (slice 1): one skill per rank; since version 2 a choice {"a": ..., "b": ...}
            out |= {f"xo.skill.{s['id']}" for s in ([rank] if "id" in rank else rank.values())}
    out |= {f"xo.mut.{m['id']}" for m in table("mutations.json").get("mutations", [])}
    medals = table("medals.json")
    out |= {f"xo.medal.{m}" for m in medals.get("medals", {})} | {f"xo.award.{a}" for a in medals.get("awards", {})}
    out |= {f"xo.pick.{h}.{o}" for g in ("medals", "awards") for h, m in medals.get(g, {}).items() for o in m.get("options", [])}
    out |= {f"xo.caller.left.{k['species']}.{k['rank']}" for k in table("caller.json").get("from", [])}
    return out


def compare(mod, shipped, removed, vanilla, verbose=False):
    """[fault lines]; prints the counts if verbose."""
    new, old = ids(mod, vanilla), {(k, i) for k, l in shipped.items() for i in l}
    faults = [] if old else ["the list of shipped ids is empty"]
    for kind, i in sorted(old):
        if i not in new[kind] and (kind, i) not in removed and not (kind == "note id" and GONE.match(i)):
            faults.append(f"MISSING {kind}: {i}")
    for (kind, i), why in removed.items():
        if (kind, i) not in old or i in new[kind]:
            faults.append(f"REMOVED lists {kind}: {i}, but it " + ("is still in the mod" if (kind, i) in old else "never shipped") + ": take the entry out")
        elif not why.strip():
            faults.append(f"REMOVED lists {kind}: {i} without a reason")
    if verbose:
        print("   checked ids: " + ", ".join(f"{len(shipped.get(kind, []))} {t}" for kind, t in KINDS.items()))
    return faults


def record(mod):
    """Adds what this mod ships to the list; nothing ever leaves it."""
    old, new = load(SHIPPED), ids(mod, VANILLA)
    both = {k: sorted(set(old.get(k, [])) | new[k]) for k in KINDS}
    SHIPPED.write_text(json.dumps(both, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print(f"{SHIPPED.name}: {sum(map(len, both.values())) - sum(map(len, old.values()))} new ids from {mod.name}")


def selftest():
    """A small slice with one id of each kind, and mods that lack them. Returns the faults of this tool."""
    def write(root, files):
        for rel, body in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode())
    files = {
        "template/strategy/projects/research/xo_a.json": {}, "template/strategy/projects/engineering/xo_a.json": {}, "template/strategy/item/xo_gun.json": {}, "data/strategy/xo_wave.json": {},
        "patches/xo_ranks.patch": {"target": "data/common/enums/ranks.json", "operations": [{"op": "add", "path": "/$content/-", "value": "xo_tank"}]},
        "data/common/localization/locales/en.csv": "key,en\nxo-key,Hello\n", "texture/strategy/ui/xo_a.png": b"", "assetbundle/windows/xo.manifest": "ClassTypes:\n- Class: 1\nAssets:\n- Assets/xo_a.prefab\nDependencies: []\n",
        "assembly/common/Xo.dll": b"\x11" + "xo.note.".encode("utf-16-le") + b"\x00" + "xo.autotest".encode("utf-16-le"),
        "assembly/common/mutations.json": {"mutations": [{"id": "claws"}]}, "src/A.cs": "public sealed class XoWoundComponent : ValueComponent<int> { }",
    }
    kinds = ["research", "engineering", "template", "data", "enum", "text", "picture", "bundle", "note", "note id", "type"]
    bad = []
    with tempfile.TemporaryDirectory(prefix="xo_ids_") as tmp:
        mods, vanilla = Path(tmp) / "mods", Path(tmp) / "vanilla"
        write(vanilla, {"template/strategy/item/rifle.json": {}})
        write(mods / "shipped", {**files, "template/strategy/item/rifle.json": {}})  # rifle: a replaced vanilla file, may go
        write(mods / "good", files)
        write(mods / "empty", {"manifest.json": {}})
        shipped = ids(mods / "shipped", vanilla)

        def run(what, mod, removed, want):
            got = compare(mods / mod, shipped, removed, vanilla)
            if len(got) != len(want) or not all(any(w in g for g in got) for w in want):
                bad.append(f"fixture '{what}': expected {want}, got {got}")
        run("nothing missing", "good", {}, [])
        run("one of each kind missing", "empty", {}, [f"MISSING {k}:" for k in kinds])
        for rel, kind in zip(files, kinds):  # each alone: no kind may hide behind another
            write(mods / f"no_{kind}", {r: b for r, b in files.items() if r != rel})
            run(f"only {kind} missing", f"no_{kind}", {}, [f"MISSING {kind}:"])
        gone = ("research", "xo_a")
        run("removed on purpose", "no_research", {gone: "reason"}, [])
        run("removed without a reason", "no_research", {gone: " "}, ["without a reason"])
        run("listed, but still there", "good", {gone: "reason"}, ["still in the mod"])
        run("listed, but never shipped", "good", {("research", "xo_b"): "reason"}, ["never shipped"])
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod", nargs="?", default="_xo_next")
    ap.add_argument("-v", "--verbose", action="store_true", help="counts per kind")
    ap.add_argument("--record", action="store_true", help="add the ids of MOD to the list")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    bad = selftest()
    for b in bad:
        print("TOOL FAULT", b)
    if a.selftest or bad:
        print(f"== fixtures: {'FAULT' if bad else 'ok'} ({time.time() - t0:.1f} s)")
        sys.exit(1 if bad else 0)
    mod = ROOT / "mods" / a.mod if (ROOT / "mods" / a.mod).is_dir() else Path(a.mod).resolve()
    if not mod.is_dir() or not (VANILLA / "template").is_dir():
        sys.exit(f"not found: {mod if not mod.is_dir() else str(VANILLA) + ' (python tools/x2.py vanilla)'}")
    if a.record:
        return record(mod)
    faults = compare(mod, load(SHIPPED), REMOVED, VANILLA, a.verbose)
    print("\n".join(faults) + "\n" * bool(faults) + f"== ids of {mod.name} against {SHIPPED.name}: "
          + (f"{len(faults)} FAULT(S)" if faults else "none missing") + f", {len(REMOVED)} removed on purpose ({time.time() - t0:.1f} s)")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
