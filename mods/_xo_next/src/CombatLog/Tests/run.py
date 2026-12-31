"""The combat log without the game: python mods/_xo_next/src/CombatLog/Tests/run.py [fail]      Exit code 1 = a test failed; `fail` must fail.

Compiles ../Book.cs (no game types in it) and Tests.cs with the compiler of our Unity version.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MONO = Path(os.environ.get("UNITY_EDITOR", "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor")) / "Data/MonoBleedingEdge"


def main(sources, refs=(), args=()):
    with tempfile.TemporaryDirectory(prefix="xo_tests_", ignore_cleanup_errors=True) as tmp:
        for r in refs:
            shutil.copy(r, tmp)

        def run(*cmd):
            p = subprocess.run([str(MONO / "bin/mono.exe"), *map(str, cmd)], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=120)
            print(p.stdout.strip())
            return p.returncode
        return run(MONO / "lib/mono/4.5/csc.exe", "-nologo", "-langversion:latest", "-define:XO_TESTS", "-nowarn:1701,1702", "-out:t.exe", *(f"-r:{r}" for r in refs), *sources) or run("t.exe", *args)


if __name__ == "__main__":
    sys.exit(main([HERE / "../Book.cs", HERE / "Tests.cs"], args=sys.argv[1:]))
