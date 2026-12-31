using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// A squad that attacks: 16 men go for the enemy, shoot at whoever they see and keep what is left for reaction fire. Dice 1 to N, the same men and places for every
// settings file. The numbers are set so that the released AI (1.17.18) loses as many as in the player's mission of 2026-12-27: 6, 9, 12, 16 of 19 after rounds 1 to 4.
//   XO_ONLY=hunt XO_BOARDS=DIR TacticsTests old.json new.json ...
internal static class Hunt
{
    private sealed class Man { public int Id; public Tile At; public float Hp = 57, Acc = 0.58f; public int Tu, TuMax = 66; }
    internal sealed class Sum
    {
        public int Games, Foes, Died, Silent, Attacks, Hits, ManDown, Group4, Alive4, Rounds, Won, Side, Reactions; public double Damage, First6, Ms, Worst; public int Turns; public readonly double[] Dead = new double[13], Shots = new double[13];
        public readonly SortedDictionary<string, int> Plans = new SortedDictionary<string, int>(), Ends = new SortedDictionary<string, int>();
    }
    private const int SHOT = 24, MEN_SHOT = 24, ROUNDS = 12;
    private static readonly int LEAVES = int.TryParse(Environment.GetEnvironmentVariable("XO_LEAVES"), out int l) ? l : 40; // time units a man keeps when he goes on without a target: a careful player

    // The player's mission of 27 December: slots of the board, as the save has them.
    internal static readonly int[] MEN = { 3918, 2854, 3118, 3116, 2852, 2850, 3652, 3382, 3650, 3648, 3384, 3916, 3914, 13710, 13986, 13714 };
    internal static readonly int[] FOES = { 6870, 14812, 9762, 4400, 5816, 9760, 7672, 7678, 6844, 7602, 3184, 11654, 3974, 5738, 6058, 12988, 5570, 4500, 2304 };
    internal static Tile Of(int slot) => new Tile((slot % 133 - 1) / 2, (slot / 133 - 1) / 2);

    public static void Run(string[] files)
    {
        int games = int.TryParse(Environment.GetEnvironmentVariable("XO_GAMES"), out int n) ? n : 100; string only = Environment.GetEnvironmentVariable("XO_MAP");
        var boards = Directory.GetFiles(Environment.GetEnvironmentVariable("XO_BOARDS"), "*.board").Where(f => only == null || f.Contains(only)).Select(f => new Board(f)).ToList();
        foreach (string crew in (Environment.GetEnvironmentVariable("XO_CREW") ?? "cleaner").Split(','))
            foreach (string file in files)
            {
                var s = Reader.Load(file); var sum = new Sum();
                foreach (var b in boards) for (int g = 0; g < games; g++) Game(b, s, g, crew, sum);
                Print($"{crew} {Path.GetFileNameWithoutExtension(file)}", sum);
            }
    }

    private static void Print(string name, Sum s)
    {
        double g = s.Games; string Row(double[] x) => string.Join(" ", x.Skip(1).Take(8).Select(v => (v / g).ToString("0.0")));
        Console.WriteLine($"\n{name}: {s.Games} fights, {s.Foes / g:0} enemies; planning {s.Ms / Math.Max(1, s.Turns):0.0} ms per turn, worst {s.Worst:0}");
        Console.WriteLine($"  dead after rounds 1-8: {Row(s.Dead)};  attacks per round 1-8: {Row(s.Shots)}");
        Console.WriteLine($"  died without an attack {100.0 * s.Silent / Math.Max(1, s.Died):0} %;  attacks {s.Attacks / g:0.0} (from the side {100.0 * s.Side / Math.Max(1, s.Attacks):0} %), reaction shots {s.Reactions / g:0.0};  damage {s.Damage / g:0}, men down {s.ManDown / g:0.0};  round 4: {s.Alive4 / g:0.0} alive, {100.0 * s.Group4 / Math.Max(1, s.Alive4):0} % in groups of 3+;  over after {s.Rounds / g:0.0} rounds, won by us {100.0 * s.Won / g:0} %");
        if (Environment.GetEnvironmentVariable("XO_WHY") != null) Console.WriteLine("  ends: " + string.Join("; ", s.Ends.OrderByDescending(p => p.Value).Take(16).Select(p => $"{p.Key} {p.Value / g:0.0}")));
        Console.WriteLine("  " + string.Join(", ", s.Plans.OrderByDescending(p => p.Value).Select(p => $"{p.Key} {p.Value / g:0.0}")));
    }

    private static void Game(Board b, Settings s, int seed, string crew, Sum sum)
    {
        var r = new Random(seed * 7919 + b.Name.Length); int id = 1000; bool real = b.Name.StartsWith("rescue");
        var land = b.Land; var men = new List<Man>(); var foes = new List<Unit>(); var steps = new Dictionary<Tile, Dictionary<Tile, int>>();
        Dictionary<Tile, int> Costs(Tile t, int tu) => land.Costs(new[] { t }, tu);
        bool Sees(Tile a, Tile c) => a.To(c) <= Rules.SIGHT && b.Line(a, c);
        Tile Near(Tile t, int by, Func<Tile, bool> ok) { for (int i = 0; ; i++) { int w = by + i / 40; var p = new Tile(t.X + r.Next(-w, w + 1), t.Y + r.Next(-w, w + 1)); if (b.Free(p) && ok(p)) return p; } }
        Tile start = real ? Of(3118) : Near(new Tile(land.Width / 2, r.Next(2) == 0 ? 8 : land.Depth - 9), 12, p => true);
        var reach = Costs(start, 900); for (int i = 0; !real && reach.Count < 1500 && i < 50; i++) { start = Near(new Tile(land.Width / 2, r.Next(2) == 0 ? 8 : land.Depth - 9), 12 + i, p => true); reach = Costs(start, 900); } // only ground that can be reached, and no closed yard
        if (!real && reach.Count < 1500) { if (seed == 0) Console.WriteLine($"{b.Name}: rooms behind doors only ({reach.Count} tiles), left out"); return; }
        bool Ground(Tile p) => reach.ContainsKey(p) && !men.Any(m => m.At.Equals(p)) && !foes.Any(f => f.At.Equals(p));
        for (int i = 0; i < 16; i++) men.Add(new Man { Id = ++id, At = real ? Near(Of(MEN[i]), 0, Ground) : Near(start, 4, Ground), Acc = 0.45f + (float)r.NextDouble() * 0.25f });
        string[] kinds = crew == "cleaner" ? new[] { "cleaner.soldier" } : crew == "secton" ? new[] { "secton.soldier", "secton.soldier", "secton.soldier", "secton.guard" } : new[] { crew + ".soldier", crew + ".warrior", crew + ".officer" };
        for (int i = 0; i < FOES.Length; i++)
        {
            string kind = kinds[r.Next(kinds.Length)]; float hp = r.Next(29, 55);
            var u = new Unit { Id = ++id, Species = kind.Split('.')[0], Rank = kind.Split('.')[1], At = real ? Near(Of(FOES[i]), 1, Ground) : Near(new Tile(r.Next(land.Width), r.Next(land.Depth)), 3, p => Ground(p) && p.To(start) > 14), Health = hp, HealthMax = hp, TimeUnits = 50, TimeUnitsMax = 50 };
            u.Reaches = e => men.Any(m => m.Id == e && Sees(u.At, m.At)); foes.Add(u);
        }
        if (Environment.GetEnvironmentVariable("XO_OPENING") != null) // as the module places them before the first turn
        {
            var x = Opening.Arrange(foes.Select(f => new Starter { Id = f.Id, At = f.At }).ToList(), men.Select(m => m.At).ToList(), Openings.WALK, land, b.Free, b.Walls, new Random(seed));
            foreach (var f in foes) if (x.Posts.TryGetValue(f.Id, out var post)) { f.At = post.At; f.Settled = true; }
        }
        var believed = new Dictionary<int, (Tile At, int Round)>(); var met = new Dictionary<int, int>(); var fired = new HashSet<int>(); var memory = new Memory(); var pinned = new HashSet<int>();
        sum.Games++; sum.Foes += foes.Count; int dead = 0, round = 1, noted = 0;
        var last = new Dictionary<int, string>(); bool ours = true;
        void Kill(Unit u) { string e = (ours ? "our turn, " : "walked into fire, ") + (last.TryGetValue(u.Id, out string w) ? w : "round 1") + (fired.Contains(u.Id) ? "" : " (silent)"); sum.Ends[e] = (sum.Ends.TryGetValue(e, out int n) ? n : 0) + 1; foes.Remove(u); dead++; sum.Died++; if (!fired.Contains(u.Id)) sum.Silent++; }
        float Chance(float acc, Tile from, Tile to, Tile foe) => acc * Math.Max(0.25f, 1.25f - from.To(to) / 24f) * (1 - 0.5f * b.Cover(to, new[] { foe }));
        void ShootFoe(Man m, Unit u, float times)
        {
            for (int k = 0; k < 2 && u.Health > 0; k++) if (r.NextDouble() < 0.85f * Chance(m.Acc, m.At, u.At, m.At) * times) u.Health -= r.Next(12, 29); else if (r.Next(4) == 0) pinned.Add(u.Id);
            believed[m.Id] = (m.At, round); met[u.Id] = round; if (u.Health <= 0) Kill(u);
        }
        void ShootMan(Unit u, Man m, float times)
        {
            for (int k = 0; k < 2; k++) if (r.NextDouble() < Chance(0.5f, u.At, m.At, u.At) * times) { float x = r.Next(8, 24); m.Hp -= x; sum.Damage += x; sum.Hits++; }
            if (m.Hp <= 0) { men.Remove(m); sum.ManDown++; if (foes.Any(f => Sees(f.At, m.At))) memory.Fallen.Add(m.Id); }
        }
        // ---- rounds: the squad, then they
        for (; round <= ROUNDS && men.Count > 0 && foes.Count > 0; round++)
        {
            ours = true; pinned.Clear(); var ready = foes.ToDictionary(f => f.Id, f => 2); foreach (var m in men) m.Tu = m.TuMax;
            foreach (var m in men.OrderBy(m => foes.Min(f => f.At.To(m.At))).ToList())
            {
                if (m.Hp <= 0) continue;
                for (int act = 0; act < 6 && foes.Count > 0 && m.Hp > 0; act++)
                {
                    var spotted = foes.Where(f => men.Any(x => Sees(x.At, f.At))).ToList();
                    var mine = spotted.Where(f => Sees(m.At, f.At)).OrderBy(f => f.Health / Chance(m.Acc, m.At, f.At, m.At)).ToList();
                    if (mine.Count > 0 && m.Tu >= MEN_SHOT) { m.Tu -= MEN_SHOT; ShootFoe(m, mine[0], 1); continue; }
                    if (mine.Count > 0 || m.Tu < 20) break;
                    // to the nearest place from which he sees one of those they know, else towards the nearest of them; as far as leaves a shot
                    var all = Costs(m.At, m.Tu - 4); Tile? to = null; int left = spotted.Count > 0 ? MEN_SHOT : LEAVES;
                    var free = all.Where(t => t.Value <= m.Tu - left && !men.Any(x => x != m && x.At.Equals(t.Key)) && !foes.Any(f => f.At.Equals(t.Key))).ToList();
                    var shots = free.Where(t => t.Value > 0 && spotted.Any(f => Sees(t.Key, f.At))).Select(t => (t.Key, V: t.Value - 14 * b.Cover(t.Key, spotted.Select(f => f.At)))).ToList();
                    if (shots.Count > 0) to = shots.OrderBy(t => t.V).ThenBy(t => t.Key.X).ThenBy(t => t.Key.Y).First().Key;
                    else if (act == 0)
                    {
                        var goal = foes.OrderBy(f => f.At.To(m.At)).First().At; var field = Field(goal);
                        if (field.TryGetValue(m.At, out int far)) { var on = free.Where(t => field.TryGetValue(t.Key, out int x) && x < far).OrderBy(t => field[t.Key] - 6 * b.Cover(t.Key, new[] { goal })).Take(1).ToList(); if (on.Count > 0) to = on[0].Key; }
                    }
                    if (to == null) break;
                    m.Tu -= all[to.Value]; m.At = to.Value;
                    foreach (var f in foes.Where(f => ready[f.Id] > 0 && f.TimeUnits >= SHOT && Sees(f.At, m.At)).OrderBy(f => f.At.To(m.At)).Take(2).ToList())
                        if (m.Hp > 0 && r.Next(3) == 0) { ready[f.Id]--; f.TimeUnits -= SHOT; sum.Reactions++; met[f.Id] = round; believed[m.Id] = (m.At, round); ShootMan(f, m, 0.8f); }
                }
            }
            if (round <= 8) { sum.Dead[round] += dead; noted = round; }
            if (foes.Count == 0) break;
            ours = false; if (round > 1) foreach (var u in foes) u.Settled = false; // ---- their turn
            foreach (var u in foes) { u.TimeUnits = u.TimeUnitsMax; foreach (var m in men) if (Sees(u.At, m.At)) { believed[m.Id] = (m.At, round); met[u.Id] = round; } u.Seen = men.Any(m => Sees(m.At, u.At)); u.Pinned = pinned.Contains(u.Id); }
            var known = men.Where(m => believed.TryGetValue(m.Id, out var x) && round - x.Round <= 3).Select(m => new Enemy { Id = m.Id, At = believed[m.Id].At, Age = round - believed[m.Id].Round, Hurt = m.Hp < 40 }).ToList();
            foreach (var e in known.Where(e => e.Age == 0)) { var m = men.First(x => x.Id == e.Id); e.Sees = t => Sees(m.At, t); }
            var clock = System.Diagnostics.Stopwatch.StartNew(); var ds = Planner.Plan(foes.ToList(), known, round, memory, s, r, land); double ms = clock.Elapsed.TotalMilliseconds; sum.Ms += ms; sum.Turns++; sum.Worst = Math.Max(sum.Worst, ms);
            foreach (var d in ds) foreach (var o in d.Orders) { string k = d.Plan == null ? "none" : d.Plan.ToString(); sum.Plans[k] = (sum.Plans.TryGetValue(k, out int c) ? c : 0) + 1; }
            var place = ds.SelectMany(d => d.Orders.Select(o => (d, o))).ToDictionary(x => x.o.Unit.Id);
            foreach (var u in Rules.Sequence(foes.ToList(), u => place.TryGetValue(u.Id, out var x) && Rules.HasOrder(x.d) ? Rules.Place(x.d, x.o, s) : ((int, int)?)null))
            {
                if (u.Health <= 0 || men.Count == 0) continue;
                bool ordered = place.TryGetValue(u.Id, out var p) && p.d.Plan != null; var d = ordered ? p.d : new Decision { Group = new Group { Leader = u, Members = new List<Unit> { u } } }; var o = ordered ? p.o : new Order { Unit = u, Role = Role.Free };
                bool lately = met.TryGetValue(u.Id, out int when) && round - when <= 3, stays = ordered && o.Role != Role.Free && (d.Plan != PlanKind.Poke || d.Advance && o.Role == Role.Shooter);
                last[u.Id] = u.Pinned ? "pinned" : ordered ? d.Plan + (d.Group.Members.Count == 1 ? " alone" : "") : lately ? "game alone" : "patrol"; float whole = u.TimeUnitsMax; if (u.Pinned) u.TimeUnitsMax = u.TimeUnits = whole / 2; // suppressed: half the time units
                var taken = new HashSet<Tile>(foes.Where(f => f != u).Select(f => f.At).Concat(men.Select(m => m.At)));
                if (!lately && !stays) // the game's patrol: eight to twelve tiles, and who hears of the enemy drifts that way
                {
                    var c = Costs(u.At, 40).Where(t => t.Value >= 20 && !taken.Contains(t.Key)).ToList(); if (c.Count == 0) { u.TimeUnitsMax = whole; continue; }
                    var near = known.Where(e => e.Age < 2).OrderBy(e => e.At.To(u.At)).FirstOrDefault(); var pick = Enumerable.Range(0, near == null ? 1 : 4).Select(_ => c[r.Next(c.Count)].Key);
                    u.At = near == null ? pick.First() : pick.OrderBy(t => t.To(near.At)).First(); Met(u, u.At); u.TimeUnitsMax = whole; continue;
                }
                var line = known.Where(e => e.Age < 2).Select(e => e.At).ToList(); if (line.Count == 0) line = known.Select(e => e.At).DefaultIfEmpty(new Tile(-99, -99)).ToList();
                var turn = new GameTurn { Map = b, Man = line.OrderBy(m => m.To(u.At)).First(), Men = line, SeenBy = t => line.Count(m => Sees(m, t)), Seen = t => line.Any(m => Sees(m, t)), S = s, Ours = ordered, Taken = taken, Hit = u.Hit, Prefer = d.Targets.Count > 0 ? d.Targets[0].At : (Tile?)null };
                var from = u.At; turn.Play(d, o, lately); var end = u.At; int shot = 0;
                foreach (var stop in turn.Stops.ToList())
                {
                    u.At = stop; if (!stop.Equals(from) && Met(u, stop)) break; from = stop;
                    while (shot < turn.ShotFrom.Count && turn.ShotFrom[shot].Equals(stop) && u.Health > 0)
                    {
                        var aim = turn.ShotAt[shot++]; var man = men.Where(m => Sees(stop, m.At)).OrderBy(m => m.At.To(aim)).FirstOrDefault(); if (man == null) continue;
                        fired.Add(u.Id); u.TimeUnits -= SHOT; sum.Attacks++; if (round <= 8) sum.Shots[round]++; believed[man.Id] = (man.At, round); met[u.Id] = round;
                        var others = foes.Where(f => f != u && Sees(f.At, man.At)).Select(f => f.At).ToList(); if (others.Count > 0 && others.Max(t => Bias.Angle(man.At, t, stop)) >= Rules.SIDE) sum.Side++;
                        ShootMan(u, man, 1);
                    }
                }
                if (u.Health > 0) { u.At = end; u.TimeUnits = Math.Max(0, Math.Min(u.TimeUnits, turn.Left)); }
                u.TimeUnitsMax = whole;
            }
            if (round == 4) { sum.Alive4 += foes.Count; sum.Group4 += Groups.Build(foes, s).Where(g => g.Members.Count >= 3).Sum(g => g.Members.Count); }
        }
        for (int i = noted + 1; i <= 8; i++) sum.Dead[i] += dead;
        sum.Rounds += Math.Min(round, ROUNDS); if (men.Count > 0 && foes.Count == 0) sum.Won++;

        // He steps into their view: who has time units left shoots.
        bool Met(Unit u, Tile at)
        {
            foreach (var m in men.Where(m => m.Tu >= 14 && Sees(m.At, at)).OrderBy(m => m.At.To(at)).Take(3).ToList()) if (r.Next(2) == 0 && foes.Contains(u)) { m.Tu -= 14; ShootFoe(m, u, 0.7f); }
            foreach (var m in men) if (Sees(at, m.At)) { believed[m.Id] = (m.At, round); met[u.Id] = round; }
            return u.Health <= 0;
        }
        Dictionary<Tile, int> Field(Tile goal) => steps.TryGetValue(goal, out var f) ? f : steps[goal] = Costs(goal, 400);
    }
}
