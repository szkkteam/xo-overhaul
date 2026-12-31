"""Where does a big machine arrive? The mod's own search (ArrivalModule.Better) on the maps of our mission saves, without starting the game.

  python -B mods/_xo_next/src/Machines/Tests/run.py         XO_DLL=<path>/XoOverhaul.dll for another build
  ... run.py --against <old XoOverhaul.dll>                  both builds in one table; also fails if a machine now stands more than 3 steps farther from the squad,
                                                            unless its old place was within 3 tiles of an enemy, behind a shut door or not to be reached on foot

Boards: the newest save of each map under tools/harness/xo_*/Saves. The squad stands on its start tiles, the enemies where the save has them. One line per map and
start tile (three machines one after the other, #2 #3): from, to, tiles from the squad, tiles to the nearest enemy, seen or not, door or wall beside him, milliseconds, steps on foot from the squad (D = only through a shut door, -1 = no way on this floor), what the log would say.
Exit code 1: a wall between his tiles; or on the station bridge a door beside him, the enemies' side of the big door, more than 12 tiles, or (hall empty) an enemy who sees him, or (as live) one within 3 tiles. Takes about 30 seconds.
"""
import base64, glob, gzip, json, os, struct, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "AiSpeed/Tests"))
import run as r  # noqa: E402

r.NATURES = {**r.NATURES, "GameLogic": {n: 1 << k for n, k in dict(EnvironmentEffect=0, DestroyOnInteract=1, Flammable=4, Crushable=5, OnlyRevealRoofOnLOS=6, Frill=7, IndividualExtraction=8, Fragile=9, Indestructible=10,
             UseMinimumAsDestroyed=11, AiNoCrush=12, Automatic=13, ExcludeFloorTileMaterialDestruction=14, OpenSpaceForHiding=15, SlopeDownPositiveZ=16).items()}}
NAMES = ("0Harmony", "log4net", "netstandard", "UnityEngine.CoreModule", "Assembly-CSharp", "Assembly-CSharp-firstpass", "Artitas", "Sirenix.Serialization", "Sirenix.Serialization.Config", "Sirenix.OdinInspector.Attributes")
# Enemies added to those of the save, and the start tile of the machine. "live" = the run of 2026-12-24 on _xo_slice10z (player_xo_bridge2.log, station_arrival.png).
SITUATIONS = {"wavedefence_uoo_bridge": {"live": ([(30, 41), (26, 42)], (29, 53)), "at the squad's door": ([(30, 46)], (29, 53)), "hall full": ([(30, 41), (26, 43), (35, 43), (22, 45), (38, 45), (31, 45)], (29, 53))}}
SOLID = 1 | 8 | 64  # Pathing.BlockingIfNotCrushable


def export(state, out):
    foot, ref, life = (r.column(state, c) for c in ("Common.Components.FootprintComponent", "Artitas.Components.TemplateReferenceComponent", "Xenonauts.GroundCombat.Components.LifeStatusComponent"))
    sides = r.column(state, "Common.Mechanics.Factions.ControllerLink")
    sizes = {x.get("$id") or x["$valueid"]: x["$content"] for x in r.iter_dicts(state) if ("$id" in x or "$valueid" in x) and isinstance(x.get("$content"), list) and len(x["$content"]) == 5 and x["$content"][3] == 0.5}
    mine, (floors, width, depth, *_) = max(sizes.items(), key=lambda s: s[1][0] * s[1][1] * s[1][2])
    saved = {n: r.column(state, f"Xenonauts.GroundCombat.Boards.Natures.{n}Component") for n in r.NATURES}
    index = {n: state["ComponentTypes"].index(f"Xenonauts.GroundCombat.Boards.Natures.{n}Component") for n in r.NATURES}
    total, at, groups, ship, start = floors * width * depth, {}, {}, set(), set()
    for e, f in foot.items():
        param = f.get("boardParam") if isinstance(f.get("boardParam"), dict) else {}
        if mine not in (param.get("$ref"), param.get("$id")):
            continue
        path, nature = ref[e]["$content"] if e in ref else "", {}
        t = r.template(path) if path else {}
        for n in r.NATURES:
            own, replaced, gone = e in saved[n], r.bit(state["TemplatedComponents"][e], index[n]), r.bit(state["StrippedTemplatedComponents"][e], index[n])
            if own and (n not in t or replaced):
                v = saved[n][e]
                nature[n] = r.value(n, v["$content"] if isinstance(v, dict) else v)
            else:
                nature[n] = t.get(n, 0) if own or gone or not replaced else 0
        slots = [s for s in f.get("addresses", []) if 0 <= s < total]
        for s in slots:
            at.setdefault(s, []).append((nature, path))
        if path.endswith("extraction/extraction.json"):
            ship |= set(slots)
        if path.endswith("spawn/xenonauts/dropship.json"):
            start |= set(slots)
        if e in sides and slots:
            groups.setdefault(str(sides[e]["_value"]), []).append((slots[len(slots) // 2], path, "Conscious" == (life.get(e, {}).get("$content") if isinstance(life.get(e), dict) else life.get(e))))
    layers = {n: [0] * total for n in r.NATURES}
    for s, l in at.items():
        for nature, _ in l:
            for n in r.NATURES:
                layers[n][s] |= nature[n]
        solid = [(n, p) for n, p in l if n["Pathing"] & SOLID]
        if layers["Pathing"][s] & 33 == 33 and not all("door" in p.split("/")[-1] and "doorway" not in p for n, p in solid):
            layers["Pathing"][s] &= ~32  # the test board has no things on it, so only real doors may look like one
        if not all(n["GameLogic"] & 32 for n, p in solid):
            layers["GameLogic"][s] &= ~32
    ours = max(groups, key=lambda g: sum("/xenonaut/" in p for _, p, _ in groups[g]), default=None)
    people = ("human/civilian", "human/local", "human/soldier")
    foes = max((g for g in groups if g != ours), key=lambda g: sum(not any(x in p for x in people) and "/human/" not in p for _, p, _ in groups[g]), default=None)
    centre = lambda s: s % (width * depth) % width % 2 and s % (width * depth) // width % 2  # noqa: E731
    lists = [[s for s, _, _ in groups.get(ours, [])], [s for s, _, ok in groups.get(foes, []) if ok], sorted(filter(centre, ship)), sorted(filter(centre, start))]
    if not lists[3]:
        return []
    slot = lambda x, y: (2 * y + 1) * width + 2 * x + 1  # noqa: E731  ground floor
    made = [("", lists[1], [s for i, s in enumerate(lists[3]) if i % max(1, len(lists[3]) // 3) == 1])]
    for tag, (add, start) in SITUATIONS.get(out.stem, {}).items():
        made.append((f"+{tag}", lists[1] + [slot(*t) for t in add], [slot(*start)]))
    for tag, foes, tries in made:
        with open(out.with_name(out.stem + tag + ".board"), "wb") as w:
            w.write(struct.pack("<3i", floors, width, depth))
            for n in ("Pathing", "GameLogic", "Sight"):
                w.write(struct.pack(f"<{total}i", *layers[n]))
            for l in (*lists[:1], foes, *lists[2:], tries):
                w.write(struct.pack(f"<{len(l) + 1}i", len(l), *l))
    return [out.stem + tag + ".board" for tag, _, _ in made]


def main():
    dll = Path(os.environ.get("XO_DLL") or HERE.parents[2] / "assembly/common/XoOverhaul.dll").resolve()
    with tempfile.TemporaryDirectory(prefix="xo_arrival_", ignore_cleanup_errors=True) as tmp:
        def run(*cmd, env=dict(os.environ, MONO_PATH=str(r.MANAGED))):
            p = subprocess.run([str(r.MONO / "bin/mono.exe"), *map(str, cmd)], cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=300)
            return p.returncode, p.stdout
        for source, exe in ((r.HERE / "Program.cs", "dump.exe"), (HERE / "Arrival.cs", "arrival.exe")):
            code, text = run(r.MONO / "lib/mono/4.5/csc.exe", "-nologo", "-nowarn:1701,1702", f"-out:{exe}", *[f"-r:{r.MANAGED / n}.dll" for n in NAMES if (r.MANAGED / f"{n}.dll").exists()], source, env=None)
            if code:
                sys.exit(text)
        maps = {}
        for f in sorted(glob.glob(str(r.ROOT / "tools/harness/xo_*/Saves/*/*.json")), key=os.path.getmtime):
            save = json.loads(Path(f).read_text(encoding="utf-8-sig"))
            name = r.find(save, "map")
            if name:
                maps[str(name.get("&v") if isinstance(name, dict) else name).split("/")[-1]] = r.find(save, "worldData")
        for n, d in maps.items():
            Path(tmp, n + ".bin").write_bytes(gzip.decompress(base64.b64decode(d)))
        code, text = run("dump.exe", "dump", *[n + ".bin" for n in maps])
        boards = []
        for n in maps:
            if not Path(tmp, n + ".json").exists():
                sys.exit(f"{n} cannot be read:\n{text[-2000:]}")
            made = export(json.loads(Path(tmp, n + ".json").read_text(encoding="utf-8-sig")), Path(tmp, n + ".board"))
            boards += made
            if not made:
                print(f"{n}: left out, no start place")
        def arrivals(build):
            return run("-O=-inline", "arrival.exe", r.MANAGED, build, *boards)[1]  # -inline: the stubs must be called
        text = arrivals(dll)
        if "--against" not in sys.argv:
            print("\n".join(l for l in text.splitlines() if "|" in l or l.startswith(("RESULT", "BROKEN", "ERROR", "  at XoOverhaul"))))
            sys.exit(0 if "RESULT ok" in text else 1)
        old, new = ({(f[0].replace("WRONG ", ""), f[1], f[8]): f for f in (l.split("|") for l in t.splitlines() if l.count("|") > 8)}
                    for t in (arrivals(Path(sys.argv[sys.argv.index("--against") + 1]).resolve()), text))
        far = 0
        print(f"{'map':32}{'from':9}{'':4}| {'old place':9}{'steps':>6}{'enemy':>6} {'':12}| {'new place':9}{'steps':>6}{'enemy':>6}")
        for k, n in new.items():
            show = lambda f: f"{f[2]:9}{f[9]:>6}{f[4]:>6} {f[5]:5}{f[6]:7}"  # noqa: E731
            o = old.get(k)
            steps, before = int(n[9].rstrip("D")), int(o[9].rstrip("D")) if o else -1
            worse = o and steps > before + 3
            fine = worse and (0 <= float(o[4]) <= 3 or "D" in o[9] or before < 0)
            far += bool(worse and not fine)
            print(f"{k[0][:31]:32}{k[1]:9}{k[2]:4}| {show(o) if o else '-':38}| {show(n)}{' TOO FAR' if worse and not fine else ' farther, the old place was bad' if worse else ''}{' WRONG' if n[0].startswith('WRONG') else ''}")
        print("\n".join(l for l in text.splitlines() if l.startswith(("RESULT", "BROKEN", "ERROR"))), f"\n{far} of {len(new)} too far")
        sys.exit(0 if "RESULT ok" in text and not far else 1)


if __name__ == "__main__":
    main()
