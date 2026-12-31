"""Builds and runs the offline tests of the squad move: python mods/_xo_next/src/SquadMove/Tests/run.py [fail]"""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(tempfile.gettempdir(), "xo_squadmove_tests").replace("\\", "/")
dotnet = "C:/Program Files/dotnet/dotnet.exe"
# obj outside the source tree: the DLL of the mod compiles every .cs below src.
paths = ["-p:BaseIntermediateOutputPath=" + out + "/obj/", "-p:Out=" + out]
project = os.path.join(here, "SquadMoveTests.csproj")
for step in (["restore", "--source", "https://api.nuget.org/v3/index.json"], ["build", "-c", "Release", "--no-restore"]):
    r = subprocess.run([dotnet, step[0], project] + step[1:] + paths + ["-v", "q", "-nologo"], capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
sys.exit(subprocess.run([out + "/bin/SquadMoveTests.exe"] + sys.argv[1:]).returncode)
