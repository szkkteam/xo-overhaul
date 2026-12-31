"""Do the hooks of a code mod still fit the game? Without starting the game, in about 10 seconds.

  python tools/xo_hookcheck.py <mod> [--dll test_build.dll] [-v]      <mod> = folder under mods/, or a path

Faults (exit code 1): a method that does not compile against the game, an EventSystem the game would refuse (two [Subscriber] methods for one
event type, one that is not public), a hook whose target or parameters do not exist, a transpiler that fails, an exception while the mod starts.
Exit 0 = none, also for a mod without a DLL. The work is done by xo_hookcheck.cs, compiled for each call with the Mono of our Unity version.
"""
import argparse, os, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import x2  # noqa: E402

MONO = Path(os.environ.get("UNITY_EDITOR", "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor")) / "Data/MonoBleedingEdge"
LIMIT = 180  # seconds, for everything; normally 5 to 20, but up to 60 on a fully loaded machine (2026-12-23)


def check(mod: Path, dlls, verbose=False):
    """Prints the faults of one mod and returns True if there are none."""
    if not dlls:
        print(f"== hooks of {mod.name}: no DLL")
        return True
    t0, managed = time.time(), x2.game_dir() / "Xenonauts2_Data" / "Managed"
    refs = [f"-r:{managed / d}.dll" for d in ("0Harmony", "log4net", "UnityEngine.CoreModule", "netstandard")]
    env = dict(os.environ, MONO_PATH=str(managed), XO_AUTOTEST="hookcheck")  # xo_autotest sets its hooks only with this variable

    def run(*cmd, **kw):
        return subprocess.run([str(MONO / "bin/mono.exe"), *map(str, cmd)], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf-8", errors="replace", timeout=max(1, LIMIT - (time.time() - t0)), **kw)
    with tempfile.TemporaryDirectory(prefix="xo_hookcheck_", ignore_cleanup_errors=True) as tmp:
        try:
            p = run(MONO / "lib/mono/4.5/csc.exe", "-nologo", "-nowarn:1701,1702", "-out:check.exe", *refs, ROOT / "tools/xo_hookcheck.cs")
            if p.returncode == 0:
                p = run("check.exe", managed, mod, *dlls, env=env)
            out, ok = p.stdout.splitlines(), p.returncode == 0 and "RESULT 0 fault(s)" in p.stdout
        except subprocess.TimeoutExpired as e:
            out, ok = [str(e.stdout or ""), f"FAIL no answer within {LIMIT} s"], False
        except OSError as e:
            out, ok = [f"FAIL {MONO} cannot be started: {e}"], False
    fails = [s for s in out if s.startswith("FAIL")]
    print("\n".join(out if verbose or not ok and not fails else fails) + "\n" * bool(verbose or not ok) +
          f"== hooks of {mod.name}: " + (", ".join(s for s in out if s.endswith(("methods compile", "hooks compared"))) if ok else "FAULT") +
          f" ({time.time() - t0:.0f} s)", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod")
    ap.add_argument("--dll", help="test build to check instead of the DLLs in the mod folder")
    ap.add_argument("-v", "--verbose", action="store_true", help="every system, hook and log line, and hooks that were not checked")
    a = ap.parse_args()
    mod = next((p.resolve() for p in (ROOT / "mods" / a.mod, Path(a.mod)) if p.is_dir()), None)
    if not mod:
        sys.exit(f"no mod folder {a.mod}")
    sys.exit(0 if check(mod, [Path(a.dll).resolve()] if a.dll else sorted((mod / "assembly").rglob("*.dll")), a.verbose) else 1)


if __name__ == "__main__":
    main()
