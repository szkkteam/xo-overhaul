#if SQUADMOVE_TESTS // the mod's DLL compiles every file below src, this one must stay out of it
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using XoOverhaul.SquadMove.Plan;
using XoOverhaul.Tactics.Plan;

// Run:  python mods/_xo_next/src/SquadMove/Tests/run.py [fail]
// Exit code 1 = a test failed. `fail` breaks rules on purpose: the run must then report it.
internal static class Tests
{
    private static int _bad, _good;
    private static bool _fail;

    private static void Check(string what, bool ok) { if (ok) _good++; else { _bad++; Console.WriteLine("FAIL " + what); } }

    // '#' wall, '~' fire, 'x' announced strike, 'S' somebody else, '?' never seen, '+' no stopping, 'C' full cover, 'c' half, '.' floor
    private sealed class Map
    {
        private readonly string[] _rows;
        public Map(params string[] rows) { _rows = rows; }
        public Map(int w, int h) { _rows = Enumerable.Repeat(new string('.', w), h).ToArray(); }
        public char At(Tile t) => t.Y < 0 || t.Y >= _rows.Length || t.X < 0 || t.X >= _rows[t.Y].Length || t.Floor != 0 ? ' ' : _rows[t.Y][t.X];
        public Ground Of(Tile t)
        {
            char c = At(t);
            return new Ground { OnMap = c != ' ', Discovered = c != '?', Blocked = c == '#', NoStop = c == '+', Hazard = c == '~' && !_fail, Strike = c == 'x', Taken = c == 'S' };
        }
        public bool Walk(Tile t) { var g = Of(t); return g.Walk; }
        public bool Open(Tile a, Tile b) => At(b) != '#' && At(b) != ' ';
        public float Cover(Tile t) => At(t) == 'C' ? 1 : At(t) == 'c' ? 0.5f : 0;
        public List<Spot> Spots(Tile goal, int men) => Squad.Spots(goal, men, Open, Of, Cover);
    }

    private static List<Man> Men(params (int X, int Y)[] at) => at.Select((p, i) => new Man { Id = i + 1, At = new Tile(p.X, p.Y), Leader = i == 0 }).ToList();

    private static bool Distinct(Dictionary<int, Tile> d) => d.Values.Distinct().Count() == d.Count;

    private static int Main(string[] a)
    {
        _fail = a.Length > 0 && a[0] == "fail";
        Tiles();
        Formation();
        Cover();
        Orders();
        Ways();
        Reach();
        Marching();
        Random();
        Console.WriteLine($"{_good} checks passed, {_bad} failed");
        return _bad == 0 ? 0 : 1;
    }

    private static void Tiles()
    {
        var map = new Map("..........", "..~~......", "..~~..xx..", "...S..xx..", "..+....#..", ".......#??", ".......#??");
        var goal = new Tile(4, 3);
        var spots = map.Spots(goal, 8);
        Check("the clicked tile is the first", spots[0].At.Equals(goal) && spots[0].Steps == 0);
        Check("no tile twice", spots.Select(s => s.At).Distinct().Count() == spots.Count);
        Check("no fire, strike, wall, comrade or stair", spots.All(s => ".Cc".IndexOf(map.At(s.At)) >= 0));
        Check("nothing the player has not seen", spots.All(s => s.At.X < 8 || s.At.Y < 5));
        var got = Squad.Assign(Men((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3), (1, 3)), goal, spots);
        Check("eight men, eight tiles", got.Count == 8 && Distinct(got));
        Check("the leader gets the clicked tile", got[1].Equals(goal));
        Check("nobody into fire or a strike", got.Values.All(t => map.At(t) != '~' && map.At(t) != 'x'));

        var hot = new Map(".....", ".~~~.", ".~~~.", ".~~~.", ".....");
        got = Squad.Assign(Men((0, 0), (0, 1)), new Tile(2, 2), hot.Spots(new Tile(2, 2), 2));
        Check("a click into the fire: both beside it", got.Count == 2 && Distinct(got) && got.Values.All(t => hot.At(t) == '.'));

        var room = new Map("#####....", "#..##....", "#..##....", "#####....");
        got = Squad.Assign(Men((6, 0), (7, 0), (6, 1), (7, 1), (6, 2), (7, 2)), new Tile(1, 1), room.Spots(new Tile(1, 1), 6));
        Check("a room of four: four get in, two get no tile", got.Count == 4 && Distinct(got) && got.Values.All(t => t.X <= 2));
        Check("nobody is sent behind the wall", got.Values.All(t => t.X < 4));
        Check("no free tile at all: nobody goes", Squad.Assign(Men((0, 0)), new Tile(1, 1), new Map("###", "#~#", "###").Spots(new Tile(1, 1), 1)).Count == 0);
        Check("another tile when the own is lost", Squad.Instead(new Tile(4, 3), spots, t => !t.Equals(new Tile(4, 3))) is Tile o && o.To(new Tile(4, 3)) <= 1.5f);
        Check("no other tile: none", Squad.Instead(new Tile(4, 3), spots, t => false) == null);
    }

    private static void Formation()
    {
        var map = new Map(40, 40);
        var line = Men((5, 5), (6, 5), (7, 5), (8, 5));
        var got = Squad.Assign(line, new Tile(20, 20), map.Spots(new Tile(20, 20), 4));
        Check("a line stays a line", got[1].Equals(new Tile(20, 20)) && got[2].Equals(new Tile(21, 20)) && got[3].Equals(new Tile(22, 20)) && got[4].X >= 22);
        var square = Men(Enumerable.Range(0, 16).Select(i => (10 + i % 4, 10 + i / 4)).ToArray());
        got = Squad.Assign(square, new Tile(25, 25), map.Spots(new Tile(25, 25), 16));
        Check("sixteen in a square stay beside each other", got.Count == 16 && Distinct(got) && got.Values.Max(t => t.X) - got.Values.Min(t => t.X) <= 5 && got.Values.Max(t => t.Y) - got.Values.Min(t => t.Y) <= 5);
        Check("left stays left", square.Where(m => m.At.X == 10).Average(m => got[m.Id].X) < square.Where(m => m.At.X == 13).Average(m => got[m.Id].X) - 1);
        var wide = Men((0, 0), (30, 0), (0, 30), (30, 30));
        var wish = Squad.Wishes(wide, new Tile(15, 15));
        Check("a wide squad is drawn together", wide.All(m => Math.Abs(wish[m.Id].X - 15) <= Squad.Spread(4) && Math.Abs(wish[m.Id].Y - 15) <= Squad.Spread(4)));
        got = Squad.Assign(wide, new Tile(15, 15), map.Spots(new Tile(15, 15), 4));
        Check("and keeps its shape", got.Count == 4 && got[2].X > got[3].X && got[3].Y > got[2].Y);
    }

    private static void Cover()
    {
        var map = new Map("..........", "..........", "...C..C...", "..........", "....c.....", "..........");
        var got = Squad.Assign(Men((0, 0), (1, 0), (0, 1), (1, 1)), new Tile(4, 3), map.Spots(new Tile(4, 3), 4));
        Check("cover before formation", got.Values.Contains(new Tile(3, 2)) && got.Values.Contains(new Tile(6, 2)));
        Check("full before half", Squad.Assign(Men((0, 0), (1, 0)), new Tile(4, 3), map.Spots(new Tile(4, 3), 2))[2].Equals(new Tile(6, 2)));
        Check("the leader goes where the player clicked, cover or not", got[1].Equals(new Tile(4, 3)));
        var far = new Map(new[] { "......................C" }.Concat(Enumerable.Repeat(new string('.', 23), 6)).ToArray());
        got = Squad.Assign(Men((0, 3), (1, 3)), new Tile(3, 3), far.Spots(new Tile(3, 3), 2));
        Check("no cover at the other end of the map", got[2].To(new Tile(3, 3)) < 4);
    }

    private static void Orders()
    {
        var men = Men((0, 0), (1, 0), (2, 0));
        var t = new Dictionary<int, Tile> { [1] = new Tile(10, 0), [2] = new Tile(11, 0), [3] = new Tile(12, 0) };
        Check("front man first", Squad.Order(men, new Tile(10, 0), t).SequenceEqual(new[] { 3, 2, 1 }));
        t = new Dictionary<int, Tile> { [1] = new Tile(5, 5), [2] = new Tile(0, 0), [3] = new Tile(1, 0) };
        Check("who stands on the tile of another goes before him", Squad.Order(men, new Tile(2, 0), t).SequenceEqual(new[] { 1, 2, 3 }));
        t = new Dictionary<int, Tile> { [1] = new Tile(1, 0), [2] = new Tile(0, 0), [3] = new Tile(7, 0) };
        Check("two who would only change places stay", Squad.Order(men, new Tile(7, 0), t).SequenceEqual(new[] { 3 }) && t[1].Equals(men[0].At) && t[2].Equals(men[1].At));
        t = new Dictionary<int, Tile> { [1] = new Tile(1, 0), [2] = new Tile(2, 0), [3] = new Tile(0, 0) };
        Check("a ring of three stays", Squad.Order(men, new Tile(9, 0), t).Count == 0 && Distinct(t));
        t = new Dictionary<int, Tile> { [1] = new Tile(0, 0), [2] = new Tile(4, 0) };
        Check("who is there already and who has no tile are left out", Squad.Order(men, new Tile(4, 0), t).SequenceEqual(new[] { 2 }));
    }

    // Everybody walks in this order, as in the game: comrades are in the way, who runs out of time units stands where he is. Returns who stands on his tile.
    private static int Walked(Map map, IList<Man> men, List<int> order, Dictionary<int, Tile> targets, float units, out float paid, Dictionary<int, int> told = null)
    {
        var at = men.ToDictionary(m => m.Id, m => m.At);
        paid = 0;
        foreach (int id in order)
        {
            var cost = new Dictionary<Tile, int> { [at[id]] = 0 };
            var from = new Dictionary<Tile, Tile>();
            var taken = new HashSet<Tile>(at.Values);
            var open = new List<Tile>[400];
            open[0] = new List<Tile> { at[id] };
            for (int c = 0; c < 390; c++) for (int k = 0; open[c] != null && k < open[c].Count; k++)
            {
                Tile t = open[c][k];
                if (cost[t] != c) continue;
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
                {
                    bool Free(Tile q) => map.Walk(q);
                    var n = new Tile(t.X + dx, t.Y + dy);
                    if (dx == 0 && dy == 0 || !Free(n) || taken.Contains(n) || dx != 0 && dy != 0 && (!Free(new Tile(n.X, t.Y)) || !Free(new Tile(t.X, n.Y)))) continue;
                    int then = cost[t] + (dx != 0 && dy != 0 ? 4 : 3);
                    if (cost.TryGetValue(n, out int had) && had <= then) continue;
                    cost[n] = then; from[n] = t; (open[then] ??= new List<Tile>()).Add(n);
                }
            }
            if (!cost.ContainsKey(targets[id])) continue;
            Tile end = targets[id];
            while (cost[end] > units) end = from[end];
            if (told != null && end.Equals(targets[id]) && told[id] != cost[end]) paid += 1e6f;
            at[id] = end;
            paid += cost[end];
        }
        return targets.Count(t => at[t.Key].Equals(t.Value));
    }

    // Out of narrow places. The dropship: three wide, a ramp at one end and a door at the side; the picture of the live run of 2026-12-24.
    private static void Ways()
    {
        var hull = new List<string>();
        for (int y = 0; y < 24; y++)
            hull.Add(new string(Enumerable.Range(0, 24).Select(x => y >= 4 && y <= 15 && (x == 9 || x == 13) && y != 10 || (y == 4 || y == 8) && x > 9 && x < 13 && !(y == 8 && x == 11) ? '#' : '.').ToArray()));
        var ship = new Map(hull.ToArray());
        var seats = Men(new[] { (11, 9) }.Concat(Enumerable.Range(0, 15).Select(i => (10 + i % 3, 10 + i / 3))).ToArray());
        foreach (var goal in new[] { new Tile(7, 10), new Tile(7, 12), new Tile(15, 10), new Tile(11, 18), new Tile(4, 14), new Tile(8, 8) })
        {
            var spots = ship.Spots(goal, seats.Count);
            var got = Squad.Assign(seats, goal, spots);
            var old = new Dictionary<int, Tile>(got);
            int before = Walked(ship, seats, Squad.Order(seats, goal, old), old, 53, out float dear);
            var told = new Dictionary<int, int>();
            Flow.Runs = 0;
            var watch = Stopwatch.StartNew();
            var order = _fail ? Squad.Order(seats, goal, got) : Flow.Order(seats, goal, got, ship.Open, ship.Walk, told);
            double ms = watch.Elapsed.TotalMilliseconds;
            int now = Walked(ship, seats, order, got, 53, out float paid, _fail ? null : told);
            Console.WriteLine($"  dropship to {goal.X},{goal.Y}: {before} of 16 arrive for {dear} TU in the old order, {now} for {paid} now ({ms:0.0} ms, {Flow.Runs} searches)");
            Check($"out of the dropship to {goal.X},{goal.Y}: everybody arrives, at the price told", now == 16 && paid < 1e6f);
            Check("the leader keeps the clicked tile", got[1].Equals(goal) && Distinct(got));
        }

        // A room with one door, everybody in; and a corridor one tile wide, everybody through.
        var room = new Map("..............", "..............", "......#######.", "......#.....#.", "............#.", "......#.....#.", "......#######.");
        var men = Men((4, 4), (4, 3), (4, 5), (3, 4), (3, 3), (3, 5), (2, 4), (2, 3));
        var to = Squad.Assign(men, new Tile(8, 4), room.Spots(new Tile(8, 4), 8));
        var line = Flow.Order(men, new Tile(8, 4), to, room.Open, room.Walk, new Dictionary<int, int>());
        int inside = Walked(room, men, line, to, 53, out _);
        Check("into a room through one door: all eight", inside == 8);
        if (inside != 8) Console.WriteLine("  " + string.Join(" ", line.Select(i => $"{i}:{men[i - 1].At.X},{men[i - 1].At.Y}>{to[i].X},{to[i].Y}")));
        var pipe = new Map("....#######....", "....#######....", "...............", "....#######....", "....#######....");
        men = Men((0, 2), (1, 2), (2, 2), (3, 2), (1, 1), (2, 1));
        to = Squad.Assign(men, new Tile(12, 2), pipe.Spots(new Tile(12, 2), 6));
        line = Flow.Order(men, new Tile(12, 2), to, pipe.Open, pipe.Walk, new Dictionary<int, int>());
        Check("through a corridor: all six", Walked(pipe, men, line, to, 60, out _) == 6);

        // On open ground nothing is different from the plain assignment.
        var field = new Map(40, 40);
        var square = Men(Enumerable.Range(0, 16).Select(i => (10 + i % 4, 10 + i / 4)).ToArray());
        to = Squad.Assign(square, new Tile(20, 20), field.Spots(new Tile(20, 20), 16));
        var same = new Dictionary<int, Tile>(to);
        Flow.Order(square, new Tile(20, 20), to, field.Open, field.Walk, new Dictionary<int, int>());
        Check("open ground: nobody changes his tile", same.All(x => to[x.Key].Equals(x.Value)));
    }

    private static void Reach()
    {
        Stop S(float left, bool legal = true, bool good = true) => new Stop { Left = left, Legal = legal, Good = good };
        Check("the whole way", Budget.Reach(new[] { S(30), S(20), S(10) }, 0, out int i) == Way.Whole && i == 2);
        Check("as far as he can", Budget.Reach(new[] { S(12), S(8), S(4), S(0), S(-4) }, 0, out i) == Way.Whole && i == 3);
        Check("the reserve counts", Budget.Reach(new[] { S(30), S(20), S(10) }, 15, out i) == Way.Whole && i == 1);
        Check("not one step", Budget.Reach(new[] { S(3), S(-1) }, 0, out i) == Way.None);
        Check("the reserve leaves nothing", Budget.Reach(new[] { S(30), S(26) }, 28, out i) == Way.None);
        Check("he does not end in the fire", Budget.Reach(new[] { S(12), S(8), S(4, good: false), S(-1) }, 0, out i) == Way.Shorter && i == 1);
        Check("a place the game does not allow is not his end", Budget.Reach(new[] { S(12), S(8), S(4, legal: false), S(-1) }, 0, out i) == Way.Whole && i == 1);
        Check("only fire in reach: he stays", Budget.Reach(new[] { S(12), S(8, good: false), S(-1) }, 0, out i) == Way.None);
        Check("no way: he stays", Budget.Reach(new Stop[0], 0, out i) == Way.None);
    }

    // Plays a march. each(man, frame of his move) may set reasons to stop; returns who walked.
    private static List<int> Play(March m, Action<int, int> each = null, Func<int, bool> can = null, Func<int, bool> turn = null, int length = 3, Func<int, bool> covered = null)
    {
        var walked = new List<int>();
        int left = 0, now = 0, frames = 0;
        while (frames++ < 10000)
        {
            var what = m.Next(0.1f, left > 0, turn?.Invoke(frames) ?? true, covered?.Invoke(frames) ?? false, out int man);
            if (what == March.Do.Over) return walked;
            if (left > 0) { each?.Invoke(now, length - left); left--; }
            if (what != March.Do.Go) continue;
            if (can != null && !can(man)) { m.Stays(man); continue; }
            now = man; left = length; walked.Add(man); m.Sent(man);
        }
        throw new Exception("it never ends");
    }

    private static void Marching()
    {
        March M(params int[] known) => new March(new[] { 1, 2, 3, 4 }, known);
        var m = M();
        Check("one after the other", Play(m).SequenceEqual(new[] { 1, 2, 3, 4 }) && m.Halt == Why.None && m.Stayed.Count == 0);
        m = M(9);
        Check("a new alien stops all behind", Play(m, (man, f) => { if (man == 2) m.Sees(new[] { 9, 10 }); }).SequenceEqual(new[] { 1, 2 }) && m.Halt == (_fail ? Why.None : Why.NewAlien) && m.Waiting.SequenceEqual(new[] { 3, 4 }));
        m = M(9);
        Check("an alien known before does not", Play(m, (man, f) => m.Sees(new[] { 9 })).Count == 4);
        m = M(9);
        Check("nor one that is gone", Play(m, (man, f) => m.Sees(new int[0])).Count == 4);
        foreach (Why why in new[] { Why.ShotAt, Why.Hurt, Why.Panic, Why.Player, Why.Selection, Why.Fault })
        {
            m = M();
            Check("stop: " + why, Play(m, (man, f) => { if (man == 1 && f == 2) m.Stop(why); }).SequenceEqual(new[] { 1 }) && m.Halt == why);
        }
        m = M();
        m.Stop(Why.Hurt); m.Stop(Why.Player);
        Check("the first reason stays", m.Halt == Why.Hurt);
        m = M();
        Check("a report in the last frame still counts", PlayLate(m).SequenceEqual(new[] { 1 }));
        m = M();
        Check("a man who cannot does not hold up the others", Play(m, can: x => x != 2).SequenceEqual(new[] { 1, 3, 4 }) && m.Stayed.SequenceEqual(new[] { 2 }));
        m = M();
        var tried = new List<int>();
        for (int n = 0; n < 20; n++)
        {
            if (m.Next(0.1f, false, true, false, out int who) != March.Do.Go) continue;
            tried.Add(who);
            if ((who == 2 || who == 4) && m.Later(who)) continue;
            if (who == 4) m.Stays(who); else m.Sent(who);
        }
        Check("in whose way somebody stands: once more after the others", tried.SequenceEqual(new[] { 1, 2, 3, 4, 2, 4 }) && m.Went.SequenceEqual(new[] { 1, 3, 2 }) && m.Stayed.SequenceEqual(new[] { 4 }));
        m = M();
        Check("nobody can: it ends", Play(m, can: x => false).Count == 0 && m.Stayed.Count == 4);
        m = M();
        Check("the turn is over: no more orders", Play(m, turn: f => f < 6).Count < 4 && m.Halt == Why.TurnOver);
        // An alien nobody has seen stands where only the far end of the way shows him. Every man has the time units for "reach" of 10 tiles; he comes into view on tile 7.
        // The game calls such a move interrupted in both cases, so the march may only ask who is seen.
        foreach (int reach in new[] { 4, 6, 7, 10 })
        {
            m = M();
            var went = Play(m, (man, f) => m.Sees(f + 1 >= 7 ? new[] { 50 } : new int[0]), length: Math.Min(reach, 7));
            bool shows = reach >= 7;
            Check($"hidden alien, time units for {reach} tiles", m.Halt == (shows && !_fail ? Why.NewAlien : Why.None) && went.Count == (shows ? 1 : 4));
        }
        m = M();
        Check("a menu opened while one walks: nobody else goes", Play(m, covered: f => f == 3).SequenceEqual(new[] { 1 }) && m.Halt == Why.Player);
        m = M();
        Check("a window opened in the gap between two men", Play(m, covered: f => f == 5).SequenceEqual(new[] { 1 }) && m.Halt == Why.Player);
        m = M();
        Check("a move that never ends lets go", Play(m, length: 5000).SequenceEqual(new[] { 1 }) && m.Halt == Why.Stuck);
        m = M();
        m.Next(0.1f, false, true, false, out int one); m.Sent(one);
        Check("a move the game refuses at once goes on", m.Next(0.1f, false, true, false, out _) == March.Do.Wait && m.Next(0.1f, false, true, false, out int two) == March.Do.Go && two == 2);
    }

    // The first man has arrived, and only then the game tells of the alien.
    private static List<int> PlayLate(March m)
    {
        var walked = new List<int>();
        m.Next(0.1f, false, true, false, out int man); m.Sent(man); walked.Add(man);
        m.Next(0.1f, true, true, false, out _);
        if (m.Next(0.1f, false, true, false, out _) == March.Do.Go) walked.Add(-1);
        m.Sees(new[] { 77 });
        if (m.Next(0.1f, false, true, false, out man) == March.Do.Go) walked.Add(man);
        return walked;
    }

    private static void Random()
    {
        var r = new Random(7);
        int doubles = 0, bad = 0, missing = 0, order = 0, worse = 0, fewer = 0, more = 0, runs = 0;
        var times = new List<double>(); // one in a hundred may be the machine
        for (int n = 0; n < 400; n++)
        {
            var map = new Map(Enumerable.Range(0, 30).Select(_ => new string(Enumerable.Range(0, 30).Select(__ => { int x = r.Next(100); return x < 12 ? '#' : x < 17 ? '~' : x < 20 ? 'x' : x < 23 ? 'S' : x < 30 ? 'C' : x < 37 ? 'c' : '.'; }).ToArray())).ToArray());
            var free = (from x in Enumerable.Range(0, 30) from y in Enumerable.Range(0, 30) where map.At(new Tile(x, y)) != '#' select (x, y)).OrderBy(_ => r.Next()).ToList();
            int count = r.Next(1, 25);
            var men = Men(free.Take(count).ToArray());
            var goal = new Tile(free[count].x, free[count].y);
            var watch = Stopwatch.StartNew();
            Flow.Runs = 0;
            var spots = map.Spots(goal, count);
            var got = Squad.Assign(men, goal, spots);
            var plain = new Dictionary<int, Tile>(got);
            var first = Squad.Order(men, goal, plain);
            var queue = Flow.Order(men, goal, got, map.Open, map.Walk, new Dictionary<int, int>());
            double ms = watch.Elapsed.TotalMilliseconds;
            if (n >= 5) times.Add(ms);
            runs = Math.Max(runs, Flow.Runs);
            fewer += Walked(map, men, first, plain, 53, out _); more += Walked(map, men, queue, got, 53, out _);
            if (!Distinct(got)) doubles++;
            if (got.Any(g => ".Cc".IndexOf(map.At(g.Value)) < 0 && !men.Any(m => m.Id == g.Key && m.At.Equals(g.Value)))) bad++;
            if (got.Count != Math.Min(count, spots.Count)) missing++;
            var at = men.ToDictionary(m => m.Id, m => m.At);
            foreach (int id in queue) { if (at.Any(o => o.Key != id && o.Value.Equals(got[id]))) order++; at[id] = got[id]; }
            // No two men could swap their tiles and both be better off in sum (the leader is set).
            var wish = count > 1 ? Squad.Wishes(men, goal) : null;
            var fresh = Squad.Assign(men, goal, spots);
            double P(int id, Tile t) { var s = spots.First(q => q.At.Equals(t)); return Math.Sqrt(Math.Pow(wish[id].X - t.X, 2) + Math.Pow(wish[id].Y - t.Y, 2)); }
            var ids = fresh.Keys.Where(i => i != 1).ToList();
            foreach (int a in ids) foreach (int b in ids) if (a < b && P(a, fresh[b]) + P(b, fresh[a]) < P(a, fresh[a]) + P(b, fresh[b]) - 0.001) worse++;
        }
        Check($"400 random maps: no two on one tile ({doubles})", doubles == 0);
        Check($"400 random maps: only good tiles ({bad})", bad == 0);
        Check($"400 random maps: everybody has a tile while there are any ({missing})", missing == 0);
        Check($"400 random maps: nobody walks onto a tile somebody still stands on ({order})", order == 0);
        Check($"400 random maps: no two would do better the other way round ({worse})", worse == 0);
        Console.WriteLine($"  on 400 random maps {fewer} arrive in the plain order, {more} now");
        Check("random maps: not fewer arrive", more >= fewer);
        double slow = times.OrderBy(t => t).ElementAt(times.Count * 98 / 100);
        Check($"fast enough ({slow:0.0} ms, {runs} searches)", slow < 30 && runs <= 250);
        Console.WriteLine($"98 of 100 plans within {slow:0.0} ms, the longest {times.Max():0.0} ms, at most {runs} searches");
    }
}
#endif
