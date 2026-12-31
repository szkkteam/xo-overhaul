using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// Where they stand when a mission begins (Plan/Opening.cs), on the real maps: the player's Soldier Extraction as it was, and random landings on all others.
//   XO_ONLY=opening XO_BOARDS=DIR [XO_GAMES=N] [XO_DRAW=1] TacticsTests tactics.json
internal static class Openings
{
    internal const int WALK = 66 - Opening.SHOT; // time units of a quick soldier

    public static int Run(bool fail)
    {
        int bad = 0, good = 0, games = int.TryParse(Environment.GetEnvironmentVariable("XO_GAMES"), out int n) ? n : 12; bool draw = Environment.GetEnvironmentVariable("XO_DRAW") != null;
        void Check(string what, bool ok) { if (ok) good++; else { bad++; Console.WriteLine("FAIL " + what); } }
        foreach (string file in Directory.GetFiles(Environment.GetEnvironmentVariable("XO_BOARDS"), "*.board"))
        {
            var b = new Board(file); bool real = b.Name.StartsWith("rescue"); var land = b.Land; int before = 0, after = 0, units = 0, moved = 0, behind = 0, flank = 0, none = 0, less = 0, runs = 0; int staged = 0, inView = 0, inScene = 0; double toGoal = 0, toMen = 0; double cover0 = 0, cover1 = 0, far0 = 0, far1 = 0, ms = 0, worst = 0, off = 0;
            for (int g = 0; g < games; g++)
            {
                var r = new Random(g * 7919 + b.Name.Length); var men = new List<Tile>(); var foes = new List<Starter>();
                Tile Near(Tile t, int by, Func<Tile, bool> ok) { for (int i = 0; ; i++) { int w = by + i / 40; var p = new Tile(t.X + r.Next(-w, w + 1), t.Y + r.Next(-w, w + 1)); if (b.Free(p) && ok(p)) return p; } }
                Tile start = real ? Hunt.Of(3118) : Near(new Tile(land.Width / 2, r.Next(2) == 0 ? 8 : land.Depth - 9), 12, p => true); var reach = land.Costs(new[] { start }, 900);
                for (int i = 0; !real && reach.Count < 1500 && i < 50; i++) { start = Near(new Tile(land.Width / 2, r.Next(2) == 0 ? 8 : land.Depth - 9), 12 + i, p => true); reach = land.Costs(new[] { start }, 900); }
                if (!real && reach.Count < 1500) break;
                bool Ground(Tile p) => reach.ContainsKey(p) && !men.Contains(p) && !foes.Any(f => f.At.Equals(p));
                for (int i = 0; i < 16; i++) men.Add(real ? Near(Hunt.Of(Hunt.MEN[i]), 0, Ground) : Near(start, 4, Ground));
                int count = real ? Hunt.FOES.Length : 8 + r.Next(17);
                for (int i = 0; i < count; i++) foes.Add(new Starter { Id = 100 + i, Fixed = !real && r.Next(8) == 0, At = real ? Near(Hunt.Of(Hunt.FOES[i]), 0, Ground) : Near(new Tile(r.Next(land.Width), r.Next(land.Depth)), 3, p => Ground(p) && p.To(start) > 8) });
                // A scene: what they came for lies at four places, some of them stand there when the squad arrives.
                var goals = Enumerable.Range(0, 4).Select(_ => Near(new Tile(r.Next(land.Width), r.Next(land.Depth)), 3, Ground)).ToList(); int size = 3 + r.Next(3); if (foes.Count(f => !f.Fixed) < 9) size = 2;
                bool Open(Tile t) => b.Free(t) && !foes.Any(f => f.At.Equals(t)); var old = foes.Select(f => f.At).ToList(); var scene = Opening.Stage(foes, goals, men, land, Open, b.Walls, new Random(g + 5000), size);
                staged += scene == null ? 0 : 1;
                if (scene != null)
                {
                    var at0 = scene.Posts.Values.Select(p => p.At).ToList(); inView += scene.Seen; inScene += size; toGoal += scene.At.To(scene.Goal); toMen += men.Min(m => m.To(scene.At));
                    Check($"{b.Name} {g}: a scene has its men, each a tile of his own, in reach, not near the squad", at0.Count == size && at0.Distinct().Count() == size && at0.All(t => b.Free(t) && reach.ContainsKey(t) && !men.Contains(t) && men.Min(m => m.To(t)) >= Opening.NEAR));
                    Check($"{b.Name} {g}: the squad sees at least half of it from where it stands", at0.Count(t => men.Any(m => m.To(t) <= Rules.SIGHT && land.Line(m, t))) * 2 >= size && !fail);
                    Check($"{b.Name} {g}: only free ones play in it", scene.Posts.Keys.All(id => !foes.First(f => f.Id == id).Fixed));
                    foreach (var p in scene.Posts) { var f = foes.First(o => o.Id == p.Key); f.At = p.Value.At; f.Fixed = true; }
                }
                var clock = Stopwatch.StartNew(); var x = Opening.Arrange(foes, men, fail ? 0 : WALK, land, t => Open(t) && !old.Contains(t), b.Walls, new Random(g), g % 2 == 0 ? goals : null); double took = clock.Elapsed.TotalMilliseconds; ms += took; worst = Math.Max(worst, took);
                runs++; units += foes.Count(f => !f.Fixed); before += x.Exposed; after += x.Still; moved += x.Posts.Count; if (x.Posts.Count == 0) { none++; if (none == 1) Console.WriteLine($"   {b.Name} {g}: {x.Text}"); } if (x.Reach < WALK) less++;
                var at = foes.ToDictionary(f => f.Id, f => x.Posts.TryGetValue(f.Id, out var p) ? p.At : f.At);
                Check($"{b.Name} {g}: everybody has a tile of his own", at.Values.Distinct().Count() == at.Count && !at.Values.Any(men.Contains));
                Check($"{b.Name} {g}: they can stand there and get to the squad", x.Posts.Values.All(p => b.Free(p.At) && reach.ContainsKey(p.At)));
                Check($"{b.Name} {g}: who has a post stays", foes.Where(f => f.Fixed).All(f => !x.Posts.ContainsKey(f.Id)));
                var danger = Opening.Reached(men, fail ? WALK : x.Reach, land, b.Free); if (x.Posts.Count > 0) Check($"{b.Name} {g}: nobody who moved can be shot at in round 1", !x.Posts.Values.Any(p => danger.Contains(p.At)));
                foreach (var party in x.Posts.Values.GroupBy(p => p.Party)) { if (party.First().Side == "side") flank++; if (party.First().Side == "behind") behind++; Check($"{b.Name} {g}: a group stays together", party.All(p => party.Max(o => o.At.To(p.At)) <= 11) && party.Count() <= 6); }
                float Safe(Tile t) { var m = men.OrderBy(o => o.To(t)).First(); double dx = m.X - t.X, dy = m.Y - t.Y, d = Math.Max(1, Math.Sqrt(dx * dx + dy * dy)); return Opening.Cover(t, new Tile((int)Math.Round(t.X + dx / d * 8), (int)Math.Round(t.Y + dy / d * 8)), b.Walls); }
                foreach (var f in foes.Where(f => !f.Fixed)) { cover0 += Safe(f.At); cover1 += Safe(at[f.Id]); far0 += men.Min(m => m.To(f.At)); far1 += men.Min(m => m.To(at[f.Id])); off += f.At.To(at[f.Id]); }
                if (draw && g == 0) Draw(b, men, foes, x);
            }
            if (runs > 0) Console.WriteLine($"{b.Name,-44} {land.Width}x{land.Depth}, {runs} starts: in reach {before} -> {after} of {units}; cover {cover0 / units:0.00} -> {cover1 / units:0.00}; nearest man {far0 / units:0} -> {far1 / units:0} tiles; moved {off / units:0} tiles; groups at the side {flank}, behind {behind}; shorter reach {less}, nobody moved {none}; {ms / runs:0} ms, worst {worst:0}; scene in {staged}, {inView} of {inScene} in view, {toGoal / Math.Max(1, staged):0} from the goal, {toMen / Math.Max(1, staged):0} from the squad");
        }
        Console.WriteLine($"{good} checks passed, {bad} failed"); return bad == 0 ? 0 : 1;
    }

    private static void Draw(Board b, List<Tile> men, List<Starter> foes, Opening.Result x)
    {
        for (int y = b.Land.Depth - 1; y >= 0; y--)
            Console.WriteLine(string.Concat(Enumerable.Range(0, b.Land.Width).Select(i =>
            {
                var t = new Tile(i, y); if (men.Contains(t)) return "M"; var p = x.Posts.Values.FirstOrDefault(o => o.At.Equals(t)); if (p != null) return ((char)('0' + p.Party % 10)).ToString(); if (foes.Any(f => f.At.Equals(t))) return foes.Any(f => f.At.Equals(t) && f.Fixed) ? "F" : "o";
                return !b.Free(t) ? "#" : x.Danger != null && x.Danger.Contains(t) ? "." : " ";
            })));
    }
}
