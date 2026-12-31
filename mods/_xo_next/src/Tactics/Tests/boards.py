"""Real maps for the offline tests of the tactics: reads the ground combat saves of the test harness and writes one <map>.board each.

    python -B boards.py OUTDIR [SAVE...]   (the named saves instead of all of the harness)   then run TacticsTests.exe with XO_BOARDS=OUTDIR

Only reads the saves. Uses the save reader of ../../AiSpeed/Tests/run.py; here the third nature is Cover instead of what the pathing test needs.
"""
import base64, glob, gzip, json, os, struct, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AiSpeed/Tests"))
import run as r

r.NATURES = {"Sight": r.NATURES["Sight"], "Pathing": r.NATURES["Pathing"], "Cover": {"HalfCover": 1, "FullCover": 2, "Obstruction": 4}}


class Ints:  # run.py writes four natures, here there are three
    @staticmethod
    def pack(form, *values):
        return struct.pack(f"<{len(values)}i", *values)


r.struct = Ints
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)


def go(*command, env=None):
    p = subprocess.run([str(r.MONO / "bin/mono.exe"), *map(str, command)], cwd=out, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=500)
    if p.returncode:
        sys.exit(p.stdout[-2000:])


names = ("0Harmony", "log4net", "netstandard", "UnityEngine.CoreModule", "Assembly-CSharp", "Assembly-CSharp-firstpass", "Artitas", "Sirenix.Serialization", "Sirenix.Serialization.Config", "Sirenix.OdinInspector.Attributes")
go(r.MONO / "lib/mono/4.5/csc.exe", "-nologo", "-nowarn:1701,1702", "-out:t.exe", *[f"-r:{r.MANAGED / n}.dll" for n in names if (r.MANAGED / f"{n}.dll").exists()], r.HERE / "Program.cs")
maps = {}
for f in sys.argv[2:] or sorted(glob.glob(str(ROOT / "tools/harness/xo_*/Saves/*/*.json")), key=os.path.getmtime):
    save = json.loads(Path(f).read_text(encoding="utf-8-sig"))
    name = r.find(save, "map")
    if name:
        maps[str(name.get("&v") if isinstance(name, dict) else name).split("/")[-1]] = r.find(save, "worldData")
for name, data in maps.items():
    (out / f"{name}.bin").write_bytes(gzip.decompress(base64.b64decode(data)))
go("t.exe", "dump", *[f"{name}.bin" for name in maps], env=dict(os.environ, MONO_PATH=str(r.MANAGED)))
for name in maps:
    dump = out / f"{name}.json"
    print(name, r.board(json.loads(dump.read_text(encoding="utf-8-sig")), out / f"{name}.board"))
    dump.unlink()
    (out / f"{name}.bin").unlink()
(out / "t.exe").unlink()
