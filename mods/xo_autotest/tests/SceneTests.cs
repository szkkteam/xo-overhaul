using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using XoAutoTest;
using XoOverhaul.Tactics.Plan;

internal static class SceneTests
{
    private static int Main(string[] a)
    {
        var s = Reader.Load(a[1]); int bad = 0; double seconds = a.Length > 2 ? double.Parse(a[2]) : 12; string only = a.Length > 3 ? a[3] : ""; int seed = a.Length > 4 ? int.Parse(a[4]) : 1;
        foreach (string file in Directory.GetFiles(a[0], "*.board").OrderBy(x => x))
        {
            string name = Path.GetFileNameWithoutExtension(file); if (!name.Contains("terror")) continue;
            foreach (string kind in new[] { "rear", "rush", "bait" }.Where(k => only == "" || k == only)) for (int ship = 0; ship < 5; ship++)
            {
                var g = Load(file, ship); string kin = "sebillian";
                var group = new List<Man> { M(1, kin, kind == "rush" ? "warrior" : "leader", 60), M(2, kin, "soldier", 56), M(3, kin, "soldier", 56), M(4, kin, kind == "rush" ? "soldier" : "warrior", 60) };
                var clock = Stopwatch.StartNew(); string line = "";
                var p = SceneSearch.Find(kind, g, s, kind == "rush" ? 2 : 1, group, new Man { Id = 9, Species = "reaper", Rank = "reaper", Melee = true }, seed, seconds, x => line = x).FirstOrDefault();
                if (p == null || p.Good < p.Of) bad++;
                Console.WriteLine($"{(p == null ? "NONE" : p.Good + "/" + p.Of)} {kind} {name} ship {(g.Land.Ship?.ToString() ?? "none")} {clock.Elapsed.TotalSeconds:0.0}s {(p == null ? line : $"men {string.Join(" ", p.Men)} group {string.Join(" ", p.Group)} scout {p.Scout} look {p.Look}: {p.Says} | {line}")}");
            }
        }
        Console.WriteLine(bad == 0 ? "every map has every scene" : bad + " searches without a sure place"); return bad == 0 ? 0 : 1;
    }

    private static Man M(int id, string species, string rank, float tu) => new Man { Id = id, Species = species, Rank = rank, TimeUnits = tu };

    // The dropship is not in the exported maps: none, or at each of the four edges.
    private static Ground Load(string file, int ship)
    {
        using (var r = new BinaryReader(File.OpenRead(file)))
        {
            int floors = r.ReadInt32(), w = r.ReadInt32(), d = r.ReadInt32(), things = r.ReadInt32(), slots = floors * w * d;
            int[] sight = new int[slots], path = new int[slots], cover = new int[slots];
            for (; things > 0; things--) { int a = r.ReadInt32(), b = r.ReadInt32(), c = r.ReadInt32(); for (int n = r.ReadInt32(); n > 0; n--) { int x = r.ReadInt32(); sight[x] |= a; path[x] |= b; cover[x] |= c; } }
            Tile? at = ship == 0 ? (Tile?)null : ship == 1 ? new Tile(w / 4, 6) : ship == 2 ? new Tile(w / 4, d / 2 - 7) : ship == 3 ? new Tile(6, d / 4) : new Tile(w / 2 - 7, d / 4);
            return new Ground(floors, w, d, sight, path, cover, at, null);
        }
    }
}
