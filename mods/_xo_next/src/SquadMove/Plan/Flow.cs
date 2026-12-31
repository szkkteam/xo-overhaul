using System;
using System.Collections.Generic;
using System.Linq;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.SquadMove.Plan
{
    // Who goes first and to which tile, so that nobody stops in the way of the others. Without it the first men out of the dropship stood still at the foot of the
    // ramp, and the last four of sixteen, the leader among them, did not get out (live, 2026-12-24).
    public sealed class Flow
    {
        public const int NEVER = 1 << 20;
        private const int WIDE = 18, SIZE = 2 * WIDE + 1, LONG = 150; // tiles round the goal; time units one way may cost
        private const int MOST = 150;                                // searches in one plan, so that a click never takes long; then nobody is asked any more
        private const int DETOUR = 6;                                // time units more that nobody minds

        public static int Runs; // for the tests
        private int _runs;
        private readonly Tile _goal;
        private readonly Func<Tile, Tile, bool> _open;
        private readonly Func<Tile, bool> _walk;
        private readonly int[][] _next = new int[SIZE * SIZE][];
        private readonly sbyte[] _known = new sbyte[SIZE * SIZE];
        private readonly bool[] _shut = new bool[SIZE * SIZE];
        private readonly List<int>[] _due = new List<int>[LONG + 5];

        private Flow(Tile goal, Func<Tile, Tile, bool> open, Func<Tile, bool> walk) { _goal = goal; _open = open; _walk = walk; }

        private bool Has(Tile t) => t.Floor == _goal.Floor && Math.Abs(t.X - _goal.X) <= WIDE && Math.Abs(t.Y - _goal.Y) <= WIDE;
        private int At(Tile t) => (t.Y - _goal.Y + WIDE) * SIZE + t.X - _goal.X + WIDE;
        private Tile Of(int i) => new Tile(i % SIZE - WIDE + _goal.X, i / SIZE - WIDE + _goal.Y, _goal.Floor);

        private bool Walk(Tile t)
        {
            if (!Has(t)) return false;
            int i = At(t);
            if (_known[i] == 0) _known[i] = (sbyte)(_walk(t) ? 1 : -1);
            return _known[i] > 0;
        }

        private bool Step(Tile a, Tile b) => Walk(b) && _open(a, b);

        // The steps from a tile: straight ones first, then slanted ones that do not pass between two corners.
        private int[] Next(int i)
        {
            if (_next[i] != null) return _next[i];
            Tile t = Of(i);
            var to = new List<int>();
            foreach (int slanted in new[] { 0, 1 })
            {
                for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
                {
                    if (Math.Abs(dx) + Math.Abs(dy) != 1 + slanted) continue;
                    var n = new Tile(t.X + dx, t.Y + dy, t.Floor);
                    if (!Step(t, n) || slanted == 1 && (!Step(t, new Tile(n.X, t.Y, t.Floor)) || !Step(t, new Tile(t.X, n.Y, t.Floor)))) continue;
                    to.Add(At(n) * 2 + slanted);
                }
            }
            return _next[i] = to.ToArray();
        }

        // Time units from one tile to these others (and all nearer ones), turning not counted.
        private int[] From(Tile start, HashSet<int> closed, ICollection<int> to)
        {
            Runs++;
            _runs++;
            var wanted = new HashSet<int>(to);
            wanted.Remove(At(start));
            var cost = new int[SIZE * SIZE];
            for (int i = 0; i < cost.Length; i++) cost[i] = NEVER;
            var due = _due;
            foreach (var list in due) list?.Clear();
            foreach (int i in closed) _shut[i] = true;
            try { return Spread(start, wanted, cost, due); }
            finally { foreach (int i in closed) _shut[i] = false; }
        }

        private int[] Spread(Tile start, HashSet<int> wanted, int[] cost, List<int>[] due)
        {
            cost[At(start)] = 0;
            (due[0] ??= new List<int>()).Add(At(start));
            for (int c = 0; c <= LONG; c++)
            {
                if (due[c] == null) continue;
                foreach (int i in due[c])
                {
                    if (cost[i] != c) continue;
                    if (wanted.Remove(i) && wanted.Count == 0) return cost;
                    foreach (int step in Next(i))
                    {
                        int n = step >> 1, then = c + 3 + (step & 1);
                        if (cost[n] <= then || _shut[n]) continue;
                        cost[n] = then;
                        (due[then] ??= new List<int>()).Add(n);
                    }
                }
            }
            return cost;
        }

        // The order in which they walk. Two men may change tiles, the leader never. cost = time units each will need, without turning; NEVER = no way seen.
        public static List<int> Order(IList<Man> men, Tile goal, Dictionary<int, Tile> targets, Func<Tile, Tile, bool> open, Func<Tile, bool> walk, Dictionary<int, int> cost)
        {
            var plain = Squad.Order(men, goal, targets);
            var flow = new Flow(goal, open, walk);
            var line = plain.Select(id => men.First(m => m.Id == id)).Where(m => flow.Has(m.At) && flow.Has(targets[m.Id])).ToList();
            var order = new List<int>();
            var closed = new HashSet<int>(men.Where(m => flow.Has(m.At) && !plain.Contains(m.Id)).Select(m => flow.At(m.At))); // who stays where he is
            if (line.Count > 1)
            {
                var first = line.ToDictionary(m => m, m => flow.From(m.At, closed, new[] { flow.At(targets[m.Id]) })[flow.At(targets[m.Id])]);
                line = line.OrderBy(m => first[m] > m.Units).ToList(); // who will be left on the way goes last
            }
            while (line.Count > 0)
            {
                var next = flow.Pick(line, targets, closed, out int price);
                if (next == null) break;
                line.Remove(next);
                order.Add(next.Id);
                cost[next.Id] = price;
                closed.Add(flow.At(targets[next.Id]));
            }
            if (line.Count > 0) order.AddRange(Squad.Order(line, goal, targets)); // they wait for each other in a ring
            order.AddRange(plain.Where(id => men.First(m => m.Id == id) is Man m && !(flow.Has(m.At) && flow.Has(targets[id])))); // from too far away to be in anybody's way
            return order;
        }

        private Man Pick(List<Man> line, Dictionary<int, Tile> targets, HashSet<int> closed, out int price)
        {
            var standing = new HashSet<int>(line.Select(m => At(m.At)));
            var all = line.Select(m => At(targets[m.Id])).ToList();
            var alone = new Dictionary<Man, int[]>();
            int[] Alone(Man m) => alone.TryGetValue(m, out var a) ? a : alone[m] = From(m.At, closed, all);
            Man best = null;
            int least = int.MaxValue;
            price = NEVER;
            foreach (int more in new[] { DETOUR, NEVER })
            {
                foreach (var man in line)
                {
                    var shut = new HashSet<int>(closed);
                    shut.UnionWith(standing);
                    shut.Remove(At(man.At));
                    var now = From(man.At, shut, all);
                    Tile own = targets[man.Id];
                    var others = man.Leader ? new List<Man>() : line.Where(o => o != man && !o.Leader && !o.At.Equals(own) && !targets[o.Id].Equals(man.At)).OrderBy(o => targets[o.Id].To(own)).ThenBy(o => o.Id).ToList();
                    others.Insert(0, man);
                    foreach (var other in others)
                    {
                        Tile t = targets[other.Id];
                        int i = At(t);
                        if (standing.Contains(i) || now[i] >= NEVER || now[i] > Alone(man)[i] + more || other != man && now[i] > man.Units) continue;
                        int harm = _runs > MOST ? 0 : Harm(line, man, i, targets, closed, Alone);
                        if (harm <= DETOUR)
                        {
                            if (other != man) { targets[other.Id] = own; targets[man.Id] = t; }
                            price = now[i];
                            return man;
                        }
                        if (other == man && harm < least) { least = harm; best = man; price = now[i]; }
                    }
                }
            }
            return best ?? line.FirstOrDefault(m => !standing.Contains(At(targets[m.Id])));
        }

        // How much longer the way of the others gets when somebody stands on this tile. The first and the last of them are asked.
        private int Harm(List<Man> line, Man man, int tile, Dictionary<int, Tile> targets, HashSet<int> closed, Func<Man, int[]> alone)
        {
            var rest = line.Where(m => m != man).OrderBy(m => m.At.To(_goal)).ThenBy(m => m.Id).ToList();
            if (rest.Count == 0) return 0;
            var left = line.Select(m => At(targets[m.Id])).Where(i => i != tile).ToList();
            int most = 0;
            foreach (var one in rest.Count == 1 ? rest : new List<Man> { rest[rest.Count - 1], rest[0] })
            {
                var before = alone(one); // before the tile is closed
                closed.Add(tile);
                var after = From(one.At, closed, left);
                closed.Remove(tile);
                foreach (int i in left) if (before[i] < NEVER) most = Math.Max(most, after[i] - before[i]);
            }
            return most;
        }
    }
}
