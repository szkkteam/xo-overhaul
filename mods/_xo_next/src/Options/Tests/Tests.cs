#if XO_TESTS // so that the mod's DLL leaves it out
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using XoOverhaul.Options;
using XoOverhaul.SpawnOrder;

// Run:  python mods/_xo_next/src/Options/Tests/run.py [fail]
internal static class Tests
{
    private static int _bad, _good;
    private static void Check(string what, bool ok) { if (ok) _good++; else { _bad++; Console.WriteLine("FAIL " + what); } }

    private static readonly string File_ = Path.Combine(Path.GetTempPath(), "xo_options_test_" + Guid.NewGuid().ToString("N") + ".json");
    private static readonly string[] Names = { "tactics", "fastturns", "squadmove", "combatlog", "opening", "drawbacks", "squadsize", "enemies" };

    private static Dictionary<string, int> Mod() => new Dictionary<string, int> { ["tactics"] = 2, ["fastturns"] = 0, ["squadmove"] = 1, ["combatlog"] = 1, ["opening"] = 1, ["drawbacks"] = 1, ["squadsize"] = 4, ["enemies"] = 3 };
    private static Dictionary<string, int> Read(string text, out string problem) { File.WriteAllText(File_, text); return OptionFile.Read(File_, Names, out problem); }

    private static int Main(string[] a)
    {
        try { Order(a.Contains("fail")); Broken(); RoundTrip(); Switches(); Flags(); Rows(); Enemies(a.Contains("fail")); Squads(); Sources(a[0], a[1]); }
        finally { File.Delete(File_); }
        Console.WriteLine($"{_good} checks passed, {_bad} failed");
        return _bad == 0 ? 0 : 1;
    }

    private static void Order(bool fail)
    {
        var player = Read("{\"tactics\": false, \"fastturns\": true}", out string problem);
        var now = OptionFile.Merge(Mod(), player);
        Check("the player's file comes first", problem == null && now["tactics"] == (fail ? 2 : 0) && now["fastturns"] == 1);
        Check("then the mod's", now["squadmove"] == 1 && now["squadsize"] == 4 && now.Count == 8);
        var mod = Mod(); mod["opening"] = 0;
        Check("what was never touched follows the mod", OptionFile.Merge(mod, player)["opening"] == 0);
        Check("a name nobody knows is no option", !Read("{\"catchup\": false, \"_doc\": \"x\"}", out problem).Any() && problem == null);
    }

    private static void Broken()
    {
        File.Delete(File_);
        Check("no file", OptionFile.Read(File_, Names, out string problem).Count == 0 && problem == null);
        foreach (string text in new[] { "", "{", "[1, 2]", "null", "no json at all", "{\"tactics\": false", "\0\0\0\0" })
            Check($"broken file '{text}': the mod's values, one sentence", OptionFile.Same(OptionFile.Merge(Mod(), Read(text, out problem)), Mod()) && problem != null);
        var half = Read("{\"tactics\": \"maybe\", \"opening\": false, \"drawbacks\": null}", out problem);
        Check("one bad value costs only itself", half.Count == 1 && half["opening"] == 0 && problem != null);
        Directory.CreateDirectory(File_ + ".d");
        Check("a folder with that name", OptionFile.Read(File_ + ".d", Names, out problem).Count == 0);
        Directory.Delete(File_ + ".d");
    }

    private static void RoundTrip()
    {
        var now = Mod(); now["tactics"] = 1; now["fastturns"] = 1; now["squadsize"] = 0; now["enemies"] = 5;
        OptionFile.Write(File_, Mod(), now);
        var back = OptionFile.Read(File_, Names, out string problem);
        Check("only what differs is written", back.Count == 4 && problem == null);
        Check("written and read", OptionFile.Same(OptionFile.Merge(Mod(), back), now));
        OptionFile.Write(File_, Mod(), Mod());
        Check("back to the mod's values: nothing is left", OptionFile.Read(File_, Names, out problem).Count == 0 && problem == null);
        Check("same and not same", OptionFile.Same(Mod(), Mod()) && !OptionFile.Same(Mod(), now));
    }

    private static void Switches()
    {
        string[] modules = { "tactics", "fastturns", "squadmove", "combatlog" };
        var off = new HashSet<string> { "fastturns", "medals" };
        var now = Mod(); now["fastturns"] = 1; now["tactics"] = 0; now["combatlog"] = 0;
        OptionFile.Switch(off, now, modules, "combatlog");
        Check("switched on and off against modules.json", off.SetEquals(new[] { "medals", "tactics" }));
        off = new HashSet<string> { "combatlog" };
        OptionFile.Switch(off, new Dictionary<string, int> { ["combatlog"] = 0 }, modules, "combatlog");
        Check("off in modules.json stays off", off.Contains("combatlog"));
        off = new HashSet<string> { "tactics" };
        OptionFile.Switch(off, new Dictionary<string, int>(), modules, "combatlog");
        Check("nothing known, nothing changed", off.SetEquals(new[] { "tactics" }));
    }

    private static void Flags()
    {
        File.WriteAllText(File_, "{\"other\": true, \"x\": 3}");
        Check("flag", OptionFile.Flag(File_, "other", false) && OptionFile.Flag(File_, "x", true) && !OptionFile.Flag(File_, "none", false) && OptionFile.Flag(File_ + "?", "other", true));
    }

    private static void Rows()
    {
        Check("every key once", Option.All.Select(o => o.Key).Distinct().Count() == Option.All.Length);
        Check("the standard is a value of the row", Option.All.All(o => o.Standard >= 0 && o.Standard <= o.Most));
        Check("groups are not torn apart", Option.All.Select(o => o.Group).Where((g, i) => i == 0 || Option.All[i - 1].Group != g).GroupBy(g => g).All(g => g.Count() == 1));
        Check("labels fit beside their box", Option.All.All(o => o.Label.Length <= "Faster alien turns (next mission)".Length));
        Check("a number for every name", Option.Of("squadsize").Most + 1 == Option.Squads.Length && Option.Of("enemies").Most + 1 == Option.Crews.Length && Option.Of("extra").Most + 1 == Option.Dice.Length);
        string Said(float x) => x.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture) + "x";
        Check("and the right one", Option.Of("squadsize").Names.SequenceEqual(Option.Squads.Select(Said)) && Option.Of("enemies").Names.SequenceEqual(Option.Crews.Select(Said)));
        Check("the standard is the mod as it is built", Option.Squads[Option.Of("squadsize").Standard] == Option.SEATS && Option.Crews[Option.Of("enemies").Standard] == Option.CREW && Option.Dice[Option.Of("extra").Standard] == 0.4f);
        foreach (var o in Option.All) for (int i = 0; i <= o.Most; i++)
        {
            var mod = new Dictionary<string, int> { [o.Key] = i == 0 ? 1 : 0 };
            OptionFile.Write(File_, mod, new Dictionary<string, int> { [o.Key] = i });
            var back = OptionFile.Read(File_, new[] { o.Key }, out string problem);
            Check($"{o.Key} {o.Name(i)} is written and read", problem == null && back.Count == 1 && back[o.Key] == i);
        }
        Check("files of 2.5: true is the most", Read("{\"tactics\": true}", out _)["tactics"] == 2);
        Check("an unknown name costs only itself", Read("{\"squadsize\": \"9x\", \"enemies\": \"2x\"}", out string bad).Count == 1 && bad != null);
    }

    private static void Enemies(bool fail)
    {
        var all = Enumerable.Range(1, 60).ToList();
        Check("1.75x and no chance: the crew of the files", all.All(n => Numbers.Crew(n, fail ? 2 : 1.75f) == n && Numbers.Extra(n, 0, 0.99) == 0));
        Check("1.75x: the waves of the files", all.All(n => Numbers.Wave(n, 1.75f, 0) == n && Numbers.Wave(n, 1.75f, 0.999) == n));
        Check("21 at 1x is the 12 of the plain game, at 2x 24, at 2.5x 30", Numbers.Crew(21, 1) == 12 && Numbers.Crew(21, 2) == 24 && Numbers.Crew(21, 2.5f) == 30);
        Check("more is never less, nobody is never somebody", all.All(n => Option.Crews.Zip(Option.Crews.Skip(1), (a, b) => Numbers.Crew(n, a) <= Numbers.Crew(n, b)).All(x => x)) && Numbers.Crew(0, 2) == 0 && Numbers.Wave(0, 2, 0.5) == 0 && Numbers.Crew(1, 1) == 1);
        var dice = new Random(5); var seen = new HashSet<int>(); for (int i = 0; i < 5000; i++) seen.Add(Numbers.Extra(21, 0.4f, dice.NextDouble()));
        Check("21 and up to 40 %: 0 to 8 more, every number", seen.SetEquals(Enumerable.Range(0, 9)));
        double sum = 0; for (int i = 0; i < 20000; i++) sum += Numbers.Wave(4, 1, dice.NextDouble());
        Check($"waves of 4 at 1x are 2.67 on average ({sum / 20000:0.00})", Math.Abs(sum / 20000 - 4 / 1.5) < 0.03);
        Check("a wave is never empty", all.All(n => Numbers.Wave(n, 1, 0.999) >= 1));
    }

    private static void Squads()
    {
        string At(int choice) => string.Join(" ", new[] { 16, 20, 24 }.Select(s => Seats.Most(s, choice)));
        Check("1x: the plain game's seats", At(0) == "8 10 12");
        Check("1.25x, 1.5x, 1.75x", At(1) == "10 13 15" && At(2) == "12 15 18" && At(3) == "14 18 21");
        Check("2x: every seat", At(4) == "16 20 24");
        Check("no limit for other dropships", new[] { 0, 1, 8, 10, 12 }.All(s => Seats.Most(s, 0) == null));
    }

    // The rows against the shell and the files of the mod.
    private static void Sources(string src, string common)
    {
        string shell = File.ReadAllText(Path.Combine(src, "Overhaul.cs"));
        var names = Option.All.Where(o => o.Module).Select(o => o.Key).ToList();
        Check("six rows are modules", names.Count == 6);
        foreach (string n in Option.All.Select(o => o.Needs).Distinct()) Check(n + " is a module", shell.Contains($"(\"{n}\", () => new "));
        string switches = File.ReadAllText(Path.Combine(common, "modules.json"));
        foreach (string n in names.Concat(new[] { "options" }))
        {
            Check(n + " is a module that may be switched off", Regex.IsMatch(shell, "\\(\"" + n + "\", \\(\\) => new [\\w.]+\\(\\), null\\)"));
            Check(n + " is in modules.json", Regex.IsMatch(switches, "\"" + n + "\": (true|false)"));
        }
        int begin = shell.IndexOf("Options.Choices.Begin(", StringComparison.Ordinal), slots = shell.IndexOf("foreach (var f in Factories)", StringComparison.Ordinal);
        Check("the file is read before the switches count", begin > 0 && begin < slots);
        int world = shell.IndexOf("Options.Choices.World(", StringComparison.Ordinal);
        Check("changes count before the modules are asked again", world > 0 && world < shell.IndexOf("Reconsider(); // mods can be", StringComparison.Ordinal));
        Check("drawbacks in mutations.json", Regex.IsMatch(File.ReadAllText(Path.Combine(common, "mutations.json")), "\"drawbacks\": (true|false)"));
    }
}
#endif
