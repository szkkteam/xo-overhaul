"""The option file without the game: python mods/_xo_next/src/Options/Tests/run.py [fail]      Exit code 1 = a test failed; `fail` must fail.

Compiles ../OptionFile.cs, ../Option.cs and ../../SpawnOrder/Numbers.cs (no game types in them) and Tests.cs. Also looks into Overhaul.cs and the files of the mod: is every row a switch
that may be switched off?
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE.parents[1] / "CombatLog/Tests"), str(ROOT / "tools")]
import run as r  # noqa: E402
import x2  # noqa: E402

if __name__ == "__main__":
    sys.exit(r.main([HERE / "../OptionFile.cs", HERE / "../Option.cs", HERE / "../../SpawnOrder/Numbers.cs", HERE / "Tests.cs"], [x2.game_dir() / "Xenonauts2_Data/Managed/Newtonsoft.Json.dll", r.MONO / "lib/mono/4.5/Facades/netstandard.dll"], [HERE.parents[1], HERE.parents[2] / "assembly/common", *sys.argv[1:]]))
