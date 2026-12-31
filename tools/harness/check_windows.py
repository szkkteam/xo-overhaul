"""Do the window names and button names in a test script exist in the game? Without starting the game, in about 5 seconds.

  python tools/harness/check_windows.py n1_base_defence ["n*"] ...        <script> = name or pattern under tools/harness/scripts, or a path

Asks the game's own Assembly-CSharp: the lists of windows (StrategyUIStates, GameOverUIState, GroundCombatUIState), which class shows a window, and whether that class
has the button or text that the next steps name (mm.press, mm.field?, mm.filled?). `run.py --dry` knows only commands, not their arguments.
Exit code 1 = a wrong name. A step after a click, before the next `mm.see?`, is listed as "not checked": nobody can say offline which window is open then.
Not covered: whether the game really opens this window at this point, whether the button can be clicked there.
"""
import fnmatch, os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import x2  # noqa: E402

MONO = Path(os.environ.get("UNITY_EDITOR", "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor")) / "Data/MonoBleedingEdge"
CS = r"""
using System; using System.Collections; using System.IO; using System.Linq; using System.Reflection;
static class P {
  const BindingFlags All = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;
  static void Fields(string state, Type t) {
    Console.WriteLine("W " + state + " " + t.Name);
    for (var b = t; b != null; b = b.BaseType) foreach (var f in b.GetFields(All)) {
      string kind = "other"; try { for (var x = f.FieldType; x != null; x = x.BaseType) { if (x.Name == "Button") kind = "button"; if (x.Name == "TMP_Text") kind = "text"; } } catch { }
      Console.WriteLine("F " + state + " " + f.Name + " " + kind);
    }
  }
  static void Main(string[] a) {
    AppDomain.CurrentDomain.AssemblyResolve += (o, e) => { var p = Path.Combine(a[0], new AssemblyName(e.Name).Name + ".dll"); return File.Exists(p) ? Assembly.LoadFrom(p) : null; };
    var asm = Assembly.LoadFrom(Path.Combine(a[0], "Assembly-CSharp.dll")); Type[] all; try { all = asm.GetTypes(); } catch (ReflectionTypeLoadException e) { all = e.Types.Where(t => t != null).ToArray(); }
    foreach (var n in new[] { "StrategyUIStates", "GameOverUIState", "GroundCombatUIState" }) foreach (var s in Enum.GetNames(all.First(t => t.IsEnum && t.Name == n))) Console.WriteLine("S " + n + " " + s);
    // the tables "window -> class" are built when the game starts and cannot be run here, so they are read from the code: number, then typeof(class)
    foreach (var x in new[] { "StrategyUISystem StrategyUIStates", "GameOverSystem GameOverUIState" }) {
      var n = x.Split(' '); var e = all.First(t => t.IsEnum && t.Name == n[1]);
      foreach (var t in all.Where(t => t.Name.EndsWith(n[0])).OrderBy(t => t.Name.Length)) {
        var m = t.TypeInitializer; var body = m == null ? null : m.GetMethodBody(); if (body == null) continue; var c = body.GetILAsByteArray();
        for (int i = 6; i + 4 < c.Length; i++) {
          if (c[i] != 0xD0) continue; int v = c[i - 5] == 0x20 ? BitConverter.ToInt32(c, i - 4) : c[i - 2] == 0x1F ? (sbyte)c[i - 1] : c[i - 1] >= 0x16 && c[i - 1] <= 0x1E ? c[i - 1] - 0x16 : -1;
          Type u = null; try { u = m.Module.ResolveType(BitConverter.ToInt32(c, i + 1)); } catch { } var s = v < 0 ? null : Enum.GetName(e, Enum.ToObject(e, v)); if (u != null && s != null && u.Name.EndsWith("Element")) Fields(s, u);
        }
      }
    }
  }
}"""


def ask_game():
    managed = x2.game_dir() / "Xenonauts2_Data" / "Managed"
    with tempfile.TemporaryDirectory(prefix="xo_windows_", ignore_cleanup_errors=True) as tmp:
        Path(tmp, "p.cs").write_text(CS, encoding="utf-8")
        for cmd, env in (([MONO / "lib/mono/4.5/csc.exe", "-nologo", "-out:p.exe", "p.cs"], None), (["p.exe", managed], dict(os.environ, MONO_PATH=str(managed)))):
            p = subprocess.run([str(MONO / "bin/mono.exe"), *map(str, cmd)], cwd=tmp, capture_output=True, encoding="utf-8", errors="replace", timeout=120, env=env)
            if p.returncode:
                sys.exit("the game's names cannot be read: " + (p.stdout + p.stderr)[-800:])
    states, fields, cls = {}, {}, {}
    for line in p.stdout.splitlines():
        k, *v = line.split(" ")
        if k == "S":
            states.setdefault(v[0], set()).add(v[1])
        elif k == "W":
            cls[v[0]] = v[1]
        elif k == "F":
            fields.setdefault(v[0], {}).setdefault(v[1], v[2])
    return states, fields, cls


def check(path, states, fields, cls):
    names = {s.lower(): s for s in states["StrategyUIStates"] | states["GameOverUIState"]} | {"gc:" + s.lower(): "gc:" + s for s in states["GroundCombatUIState"]}
    bad, open_checks, seen, now = [], [], 0, None
    for no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        w = re.findall(r'"[^"]*"|\S+', raw.split("#")[0])
        k = next((i for i, x in enumerate(w) if x.lstrip("!") in ("mm.see?", "air.ui?", "mm.press", "mm.field?", "mm.filled?", "mm.answer", "air.done", "air.fight", "mission", "win", "load", "section")), None)
        if k is None:
            continue
        what, args = w[k].lstrip("!"), w[k + 1:]
        if what in ("mm.see?", "air.ui?"):
            seen += 1
            now = names.get(args[0].lower())
            if now is None:
                bad.append(f"{no}: the game has no window {args[0]}")
            elif now == "Armory" and what == "mm.see?":
                bad.append(f"{no}: the armoury opens the page of a man at once, on the screen is SoldierEditor")
        elif what in ("mm.press", "mm.field?", "mm.filled?"):
            wanted, kind = (args if what == "mm.filled?" else args[:1]), "button" if what == "mm.press" else "text"
            if now is None or now not in fields:
                open_checks.append(f"{no}: {' '.join(wanted)}" + (f" ({now} has no known class)" if now else ""))
            else:
                for f in wanted:
                    have = fields[now].get(f) or (fields.get("Armory", {}).get(f) if now == "SoldierEditor" and what == "mm.press" else None)
                    seen += 1
                    if have != kind:
                        like = ", ".join(sorted(n for n, t in fields[now].items() if t == kind))
                        bad.append(f"{no}: {now} ({cls[now]}) has no {kind} {f}" + (f", it is a {have} field" if have else "") + f"; it has: {like}")
            if what == "mm.press":
                now = None
        else:
            now = None
    print(f"{'WRONG' if bad else 'ok   '} {path.stem}: {seen} names checked" + (f", not checked: {'; '.join(open_checks)}" if open_checks else ""))
    for b in bad:
        print("   line " + b)
    return not bad


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    files = []
    for a in sys.argv[1:]:
        hit = [Path(a)] if Path(a).is_file() else sorted(f for f in (HERE / "scripts").glob("*.txt") if fnmatch.fnmatch(f.stem, a.removesuffix(".txt")))
        files += hit or sys.exit(f"no script {a}")
    game = ask_game()
    sys.exit(0 if all([check(f, *game) for f in files]) else 1)
