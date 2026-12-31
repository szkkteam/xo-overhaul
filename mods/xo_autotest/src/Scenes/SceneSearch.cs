using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using XoOverhaul.Tactics.Plan;

namespace XoAutoTest
{
    /// <summary>The map as the overhaul's planner reads it (Tactics/Terrain.cs, Tactics/Tests/Boards.cs), without any type of the game, so that tests/ can try the search on exported maps.</summary>
    internal sealed class Ground
    {
        private readonly int _w, _d; private readonly int[] _sight, _path, _cover; private readonly HashSet<Tile> _danger;
        public readonly Land Land; public readonly int Floors;

        /// <summary>Slots per floor: width x depth, two per tile and one for the edge. danger = tiles beside which nobody of ours may stand.</summary>
        public Ground(int floors, int width, int depth, int[] sight, int[] path, int[] cover, Tile? ship, HashSet<Tile> danger)
        {
            Floors = floors; _w = width; _d = depth; _sight = sight; _path = path; _cover = cover; _danger = danger ?? new HashSet<Tile>();
            Land = new Land { Width = width / 2, Depth = depth / 2, Ship = ship, Line = Line, Open = Open, Steps = Steps };
        }

        private int Slot(Tile t) => t.Floor * _w * _d + (2 * t.Y + 1) * _w + 2 * t.X + 1;
        public bool Free(Tile t) => Land.Has(t) && (_path[Slot(t)] & 1) == 0 && (_path[Slot(t)] & 2) != 0;
        public bool Safe(Tile t) => !_danger.Any(x => x.Floor == t.Floor && x.To(t) <= 5);

        private bool Line(Tile a, Tile b)
        {
            if (Math.Abs(a.Floor - b.Floor) > 1) return false;
            if (b.X < a.X || b.X == a.X && b.Y < a.Y) { var c = a; a = b; b = c; }
            int start = Math.Max(a.Floor, b.Floor) * _w * _d, x = 2 * a.X + 1, y = 2 * a.Y + 1, dx = 2 * (b.X - a.X), dy = 2 * (b.Y - a.Y), n = Math.Max(Math.Abs(dx), Math.Abs(dy));
            for (int i = 1; i < n; i++) if ((_sight[start + (int)Math.Round(y + (double)dy * i / n) * _w + (int)Math.Round(x + (double)dx * i / n)] & 1) != 0) return false;
            return true;
        }

        private bool Open(Tile a, Tile b)
        {
            if (b.Floor < 0 || b.Floor >= Floors || a.Floor < 0 || a.Floor >= Floors) return false;
            int from = Slot(a), to = Slot(b);
            if (a.Floor != b.Floor) return ((_path[from] | _path[to]) & 1) == 0 || (_path[Math.Max(from, to)] & 2) != 0;
            int over = _path[(from + to) / 2];
            return ((over & 1) == 0 || (over & 32) != 0) && (_path[to] & 1) == 0;
        }

        private Func<Tile, int> Steps(Tile from)
        {
            var steps = new Dictionary<Tile, int> { [from] = 0 }; var q = new Queue<Tile>(); q.Enqueue(from);
            while (q.Count > 0)
            {
                var t = q.Dequeue(); if (steps[t] >= 30) continue;
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) { var n = new Tile(t.X + dx, t.Y + dy, t.Floor); if (Land.Has(n) && !steps.ContainsKey(n) && Open(t, n)) { steps[n] = steps[t] + 1; q.Enqueue(n); } }
            }
            return t => steps.TryGetValue(t, out int x) ? x : -1;
        }

        private static readonly (int X, int Y)[] Compass = { (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1) };

        /// <summary>The game's CoverLayer, as in Tactics/Tests/Boards.cs.</summary>
        public float Cover(Tile t, List<Tile> men)
        {
            var walls = new double[8]; bool any = false;
            for (int i = 0; i < 8; i++) { int c = _cover[Slot(t) + Compass[i].Y * _w + Compass[i].X]; walls[i] = c == 4 ? 0 : c / 2.0; any |= walls[i] != 0; }
            if (!any) return 0;
            double sum = 0;
            foreach (var m in men)
            {
                double far = t.To(m); if (far <= 2) return 0; if (far > 22) continue;
                double near = Clamp((far - 2) / 3), wide = 1 - 0.75 * Clamp((far - 14) / 4), zone = Math.Min(near, wide), open = 1 - Math.Pow(far / 22, 6);
                int k = ((int)Math.Round(Math.Atan2(m.X - t.X, m.Y - t.Y) / (Math.PI / 4)) % 8 + 8) % 8;
                double a = walls[k], b = walls[(k + 7) % 8], c = walls[(k + 1) % 8];
                sum += a * zone + b * zone * 0.125 + c * zone * 0.125 - (a == 0 ? open : 0) - (b == 0 ? 0.5 * open : 0) - (c == 0 ? 0.5 * open : 0);
            }
            return (float)Math.Max(0, Math.Min(1, sum / 4.375));
        }
        private static double Clamp(double x) => Math.Max(0, Math.Min(1, x));
    }

    internal sealed class Man { public int Id; public string Species, Rank; public float Health = 100, TimeUnits = 60; public bool Melee; }

    /// <summary>Where everybody stands, where our men look, and what the rehearsal said.</summary>
    internal sealed class Place { public List<Tile> Men = new List<Tile>(), Group = new List<Tile>(); public Tile Scout, Look; public Tile? Mouth; public int Good, Of; public string Says = ""; }

    /// <summary>Looks for places where a plan can be seen, by playing it through with the overhaul's own planner and the game's points for a tile (as Tactics/Tests does). The scout does not move and belongs to no group.</summary>
    internal static class SceneSearch
    {
        private const int DICE = 5;   // how often a place is played through, each time with other small differences in the game's points

        /// <summary>First every place that works five times of five; when the time is over, what worked at least once.</summary>
        public static IEnumerable<Place> Find(string kind, Ground g, Settings s, int men, List<Man> group, Man scout, int seed, double seconds, Action<string> say = null)
        {
            var clock = Stopwatch.StartNew(); var r = new Random(seed); var second = new List<Place>(); int tried = 0, played = 0, whole = 0;
            var active = s.Active;
            while (clock.Elapsed.TotalSeconds < seconds)
            {
                var p = Draw(kind, g, r, men, group.Count); if (p == null) continue;
                tried++; p.Of = DICE;
                try
                {
                    s.Active = new HashSet<PlanKind> { kind == "rear" ? PlanKind.StrikeRear : kind == "rush" ? PlanKind.GatherAndRush : PlanKind.BaitAndAmbush };
                    if (kind == "bait" && !Stage(g, s, p, group)) continue;
                    played++;
                    for (int dice = 0; dice < DICE && dice - p.Good <= 1; dice++)   // two failures: not good enough to go on
                    {
                        string says = Play(kind, g, s, p, group, scout, dice);
                        if (says != null) { p.Good++; p.Says = says; } else if (dice == 0) break;
                    }
                }
                finally { s.Active = active; }
                if (p.Good == DICE) { whole++; say?.Invoke(tried + " places, " + played + " played through, " + clock.Elapsed.TotalSeconds.ToString("0.0") + " s"); yield return p; }
                else if (p.Good > 0) second.Add(p);
            }
            say?.Invoke(tried + " places, " + played + " played through, " + whole + " good five times, " + second.Count + " sometimes, " + clock.Elapsed.TotalSeconds.ToString("0.0") + " s");
            foreach (var p in second.OrderByDescending(p => p.Good)) yield return p;
        }

        private static Place Draw(string kind, Ground g, Random r, int men, int size)
        {
            var land = g.Land; Tile Near(Tile t, int far) => new Tile(t.X + r.Next(-far, far + 1), t.Y + r.Next(-far, far + 1), t.Floor);
            var man = new Tile(r.Next(2, land.Width - 2), r.Next(2, land.Depth - 2)); if (!g.Free(man)) return null;
            int least = kind == "rush" ? 22 : kind == "rear" ? 15 : 9, most = kind == "rush" ? 28 : kind == "rear" ? 24 : 18;
            var lead = Near(man, most); float far = man.To(lead);
            if (!g.Free(lead) || far < least || far > most || land.Line(man, lead) || !g.Safe(man)) return null;
            var p = new Place(); p.Men.Add(man);
            for (int k = 0; k < 40 && p.Men.Count < men; k++) { var t = Near(man, 3); if (g.Free(t) && g.Safe(t) && p.Men.All(m => m.To(t) >= 1.9f) && land.Line(man, t)) p.Men.Add(t); }
            if (p.Men.Count < men) return null;
            p.Group.Add(lead);
            for (int k = 0; k < 80 && p.Group.Count < size; k++)
            {
                var t = Near(lead, 4);
                if (g.Free(t) && p.Group.All(x => x.To(t) >= 1.9f) && land.Line(lead, t) && p.Men.All(m => m.To(t) >= least && !land.Line(m, t))) p.Group.Add(t);
            }
            if (p.Group.Count < size || p.Men.Any(m => land.Line(m, lead))) return null;
            for (int k = 0; k < 60; k++)
            {
                var t = Near(man, 12);
                if (g.Free(t) && man.To(t) >= 6 && man.To(t) <= 12 && land.Line(man, t) && p.Men.All(m => !m.Equals(t)) && p.Group.All(x => x.To(t) > 14)) { p.Scout = p.Look = t; return p; }
            }
            return null;
        }

        // A corner round which our man would come, and a place where the bait can show himself while he looks there.
        private static bool Stage(Ground g, Settings s, Place p, List<Man> group)
        {
            var units = Units(p, group);
            var way = Planner.Corner(new Group { Leader = units[0], Members = units }, Foes(g, p), g.Land);
            if (way == null || way.Mouth.Floor != 0 || way.Mouth.To(p.Men[0]) < 2) return false;
            p.Mouth = p.Look = way.Mouth;
            return Planner.Lure(units.Where(u => Planner.CanBait(u, s)), Foes(g, p), g.Land, s).Stage != null;
        }

        private static List<Unit> Units(Place p, List<Man> group) => group.Select((m, i) => new Unit { Id = m.Id, Species = m.Species, Rank = m.Rank, At = p.Group[i], Health = m.Health, HealthMax = m.Health, TimeUnits = m.TimeUnits, TimeUnitsMax = m.TimeUnits, Melee = m.Melee }).ToList();

        // The game knows eight directions only: who turns to a tile may look 22 degrees past it.
        private static Tile Front(Tile man, Tile at)
        {
            double a = Math.Round(Math.Atan2(at.X - man.X, at.Y - man.Y) / (Math.PI / 4)) * (Math.PI / 4);
            return new Tile(man.X + 20 * Math.Sign(Math.Round(Math.Sin(a), 3)), man.Y + 20 * Math.Sign(Math.Round(Math.Cos(a), 3)), man.Floor);
        }

        private static List<Enemy> Foes(Ground g, Place p) =>
            p.Men.Select((m, i) => new Enemy { Id = 100001 + i, At = m, Age = 0, Sees = t => m.To(t) <= Rules.SIGHT && Bias.Angle(m, Front(m, p.Look), t) <= 45 && g.Land.Line(m, t) }).ToList();

        // Null = it did not come off; else in words what happened.
        private static string Play(string kind, Ground g, Settings s, Place p, List<Man> group, Man scout, int dice)
        {
            var units = Units(p, group); var foes = Foes(g, p); var men = p.Men; var memory = new Memory();
            var all = units.Concat(new[] { new Unit { Id = scout.Id, Species = scout.Species, Rank = scout.Rank, At = p.Scout, Health = scout.Health, HealthMax = scout.Health, TimeUnits = scout.TimeUnits, TimeUnitsMax = scout.TimeUnits, Melee = scout.Melee } }).ToList();
            bool Seen(Tile t) => foes.Any(f => f.Sees(t));
            (Tile At, int Left) Best(Decision d, Order o, int tu)
            {
                var from = o.Unit.At; var best = (At: from, Left: tu); double most = double.MinValue;
                foreach (var t in g.Land.Costs(new[] { from }, tu))
                {
                    if (all.Any(u => u != o.Unit && u.At.Equals(t.Key)) || men.Contains(t.Key)) continue;
                    int seen = foes.Count(f => f.Sees(t.Key)); float cover = g.Cover(t.Key, men), near = men.Min(m => m.To(t.Key));
                    double v = 20 * cover - 9 * seen - 10 * Math.Max(0, 1 - near / 10) - 5 * units.Count(u => u != o.Unit && u.At.To(t.Key) < 2) + Bias.Of(d, o, false, new Spot { At = t.Key, Seen = seen, Cover = cover }, s);
                    if (dice > 0) v += ((t.Key.X * 73856093 ^ t.Key.Y * 19349663 ^ dice * 83492791) & 1023) / 1023.0 * 6 - 3;
                    if (v > most) { most = v; best = (t.Key, tu - t.Value); }
                }
                return best;
            }
            int raids = 0, unseen = 0, gathered = 0; Tile? goal = null;
            int start = kind == "rear" ? 4 : kind == "rush" ? 3 : 1;
            for (int round = start; round < start + 7; round++)
            {
                var d = Planner.Plan(all, foes, round, memory, s, new Random(dice * 100 + round), g.Land).FirstOrDefault(x => x.Plan != null && x.Group.Members.Any(m => m.Id == units[0].Id));
                if (kind == "bait")
                {
                    var o = d?.Orders.FirstOrDefault(x => x.Role == Role.Bait);
                    if (d?.Plan != PlanKind.BaitAndAmbush || o == null || d.Orders.Count(x => x.Role == Role.Hidden) < 2) return null;
                    if (!d.Way.Mouth.Equals(p.Mouth.Value)) return null;
                    foreach (var h in d.Orders.Where(x => x.Role == Role.Hidden).OrderBy(x => x.Turn)) h.Unit.At = Best(d, h, (int)h.Unit.TimeUnitsMax - 4).At;
                    int lie = d.Orders.Count(x => x.Role == Role.Hidden && d.Way.Watched.Contains(x.Unit.At) && !Seen(x.Unit.At)); if (lie < 2) return null;
                    var step = Best(d, o, (int)o.Unit.TimeUnitsMax - 4); if (!Seen(step.At)) return null;
                    var home = o.Unit.At; o.Shown = true; o.Unit.At = step.At; var back = Best(d, o, step.Left); o.Unit.At = home;
                    return men.Any(m => g.Land.Line(m, back.At)) ? null : "bait shows himself at " + step.At + " and goes back to " + back.At + ", " + lie + " lie in wait";
                }
                if (kind == "rush")
                {
                    if (d?.Plan != PlanKind.GatherAndRush) return null;
                    int rush = d.Orders.Count(o => o.Role == Role.Rusher);
                    if (d.Going) return gathered > 0 && rush >= 3 ? gathered + " rounds of gathering, then " + rush + " rush" : null;
                    if (d.Orders.Count(o => o.Role == Role.Gatherer) < 3) return null; gathered++;
                }
                else
                {
                    if (d?.Plan != PlanKind.StrikeRear || d.Goal == null)
                    {
                        // Over: behind them, or in the line of a man. Good when most went unseen and now stand at his side or back, near enough to shoot.
                        int behind = units.Count(u => men.Min(m => m.To(u.At)) <= Rules.SIGHT + 4 && Bias.Angle(men[0], Front(men[0], p.Look), u.At) >= 90);
                        return raids >= 2 * units.Count && unseen >= 0.8 * raids && behind >= 3 ? raids / units.Count + " rounds round him to " + goal + ", " + unseen + " of " + raids + " moves unseen, " + behind + " behind him" : null;
                    }
                    if (goal == null) { goal = d.Goal; if (d.Orders.Count(o => o.Role == Role.Raider) < 3 || Bias.Angle(men[0], Front(men[0], p.Look), goal.Value) < 120) return null; }
                }
                foreach (var o in d.Orders.OrderBy(x => x.Turn))
                {
                    o.Unit.At = Best(d, o, (int)o.Unit.TimeUnitsMax - 4).At;
                    if (o.Role == Role.Raider) { raids++; if (!Seen(o.Unit.At)) unseen++; }
                }
            }
            return null;
        }
    }
}
