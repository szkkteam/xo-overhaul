using System;
using System.Collections.Generic;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// Who gets which tile and who walks first. No type of the game or of Unity in this folder, so that Tests can run it without the game.
namespace XoOverhaul.SquadMove.Plan
{
    public sealed class Man
    {
        public int Id;
        public Tile At;
        public bool Leader;
        public float Units = float.MaxValue; // time units he can spend
    }

    // What the player may know of a tile. Taken = by somebody who does not walk with the squad and whom the player can see.
    public struct Ground
    {
        public bool OnMap, Discovered, Blocked, NoStop, Hazard, Strike, Taken;
        public bool Good => OnMap && Discovered && !Blocked && !NoStop && !Hazard && !Strike && !Taken;
        public bool Walk => OnMap && Discovered && !Blocked && !Hazard && !Taken; // somebody may pass
    }

    public sealed class Spot
    {
        public Tile At;
        public int Steps;    // from the clicked tile
        public float Cover;  // 0..1 against the aliens the player knows of; 0 for all when he knows of none
    }

    public static class Squad
    {
        public const float COVER = 5f;     // full cover is worth so many tiles away from the place in the formation
        public const float STEP = 0.15f;   // a step away from the clicked tile
        private const double NEVER = 1e6;

        // How far the squad spreads round the clicked tile.
        public static int Spread(int men) => (int)Math.Ceiling(Math.Sqrt(Math.Max(1, men))) + 1;

        // The tiles round the clicked one that can be walked to from it on the same floor, so never the far side of a wall. It looks further when there is too little room.
        public static List<Spot> Spots(Tile goal, int men, Func<Tile, Tile, bool> open, Func<Tile, Ground> ground, Func<Tile, float> cover)
        {
            var found = new List<Spot>();
            var steps = new Dictionary<Tile, int> { [goal] = 0 };
            var next = new Queue<Tile>();
            next.Enqueue(goal);
            int reach = Spread(men) + 3, limit = reach + 6;
            while (next.Count > 0)
            {
                Tile t = next.Dequeue();
                int n = steps[t];
                if (n > limit || n > reach && found.Count >= men) break;
                var here = ground(t);
                if (here.Good) found.Add(new Spot { At = t, Steps = n, Cover = Math.Max(0, Math.Min(1, cover(t))) });
                foreach (var to in new[] { new Tile(t.X + 1, t.Y, t.Floor), new Tile(t.X - 1, t.Y, t.Floor), new Tile(t.X, t.Y + 1, t.Floor), new Tile(t.X, t.Y - 1, t.Floor) })
                {
                    if (steps.ContainsKey(to)) continue;
                    var there = ground(to);
                    if (!there.OnMap || !there.Discovered || !open(t, to)) continue; // what the player has not seen is not searched
                    steps[to] = n + 1;
                    next.Enqueue(to);
                }
            }
            return found;
        }

        // Where each would stand if the formation were set down round the clicked tile, drawn together when it is wide.
        public static Dictionary<int, (float X, float Y)> Wishes(IList<Man> men, Tile goal)
        {
            var leader = men.FirstOrDefault(m => m.Leader) ?? men[0];
            float wide = men.Max(m => Flat(m.At, leader.At)), scale = Math.Min(1, Spread(men.Count) / Math.Max(0.001f, wide));
            return men.ToDictionary(m => m.Id, m => (goal.X + (m.At.X - leader.At.X) * scale, goal.Y + (m.At.Y - leader.At.Y) * scale));
        }

        private static float Flat(Tile a, Tile b) => (float)Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Y - b.Y) * (a.Y - b.Y));

        private static double Price((float X, float Y) wish, Spot s) =>
            Math.Sqrt((wish.X - s.At.X) * (wish.X - s.At.X) + (wish.Y - s.At.Y) * (wish.Y - s.At.Y)) - COVER * s.Cover + STEP * s.Steps;

        // One tile for each, never two on one. The leader gets the clicked tile, or the good one nearest to it. Who gets none is not in the answer.
        public static Dictionary<int, Tile> Assign(IList<Man> men, Tile goal, IList<Spot> spots)
        {
            var answer = new Dictionary<int, Tile>();
            if (men.Count == 0 || spots.Count == 0) return answer;
            var leader = men.FirstOrDefault(m => m.Leader) ?? men[0];
            var first = spots.OrderBy(s => s.Steps).ThenByDescending(s => s.Cover).First();
            answer[leader.Id] = first.At;
            var rest = men.Where(m => m != leader).ToList();
            var left = spots.Where(s => s != first).ToList();
            if (rest.Count == 0) return answer;
            var wish = Wishes(men, goal);
            int columns = Math.Max(left.Count, rest.Count);
            var price = new double[rest.Count, columns];
            for (int i = 0; i < rest.Count; i++)
                for (int j = 0; j < columns; j++)
                    price[i, j] = j < left.Count ? Price(wish[rest[i].Id], left[j]) : NEVER;
            int[] pick = Match(price, rest.Count, columns);
            for (int i = 0; i < rest.Count; i++)
                if (pick[i] < left.Count) answer[rest[i].Id] = left[pick[i]].At;
            return answer;
        }

        // Another tile for one man whose own is no longer good; null = none left.
        public static Tile? Instead(Tile lost, IEnumerable<Spot> spots, Func<Tile, bool> good) =>
            spots.Where(s => good(s.At)).OrderBy(s => Flat(lost, s.At) - COVER * s.Cover + STEP * s.Steps).Select(s => (Tile?)s.At).FirstOrDefault();

        // Least total price, one column for each row (Hungarian method); rows <= columns.
        private static int[] Match(double[,] price, int rows, int columns)
        {
            var u = new double[rows + 1]; var v = new double[columns + 1];
            var row = new int[columns + 1]; var way = new int[columns + 1];
            for (int i = 1; i <= rows; i++)
            {
                row[0] = i;
                int at = 0;
                var least = Enumerable.Repeat(double.PositiveInfinity, columns + 1).ToArray();
                var used = new bool[columns + 1];
                do
                {
                    used[at] = true;
                    int r = row[at], to = 0;
                    double step = double.PositiveInfinity;
                    for (int j = 1; j <= columns; j++)
                    {
                        if (used[j]) continue;
                        double x = price[r - 1, j - 1] - u[r] - v[j];
                        if (x < least[j]) { least[j] = x; way[j] = at; }
                        if (least[j] < step) { step = least[j]; to = j; }
                    }
                    for (int j = 0; j <= columns; j++)
                        if (used[j]) { u[row[j]] += step; v[j] -= step; }
                        else least[j] -= step;
                    at = to;
                } while (row[at] != 0);
                do { int before = way[at]; row[at] = row[before]; at = before; } while (at != 0);
            }
            var pick = new int[rows];
            for (int j = 1; j <= columns; j++) if (row[j] > 0) pick[row[j] - 1] = j - 1;
            return pick;
        }

        // Front man first: the nearest to the goal. Only who stands on the tile of another walks before him. Men who would only change places in a ring stay
        // where they are; their targets are set to their own tiles. Who is on his tile already is not in the answer.
        public static List<int> Order(IList<Man> men, Tile goal, Dictionary<int, Tile> targets)
        {
            var going = men.Where(m => targets.TryGetValue(m.Id, out var t) && !t.Equals(m.At)).OrderBy(m => m.At.To(goal)).ThenBy(m => m.Id).ToList();
            var order = new List<int>();
            while (going.Count > 0)
            {
                var next = going.FirstOrDefault(m => !going.Any(o => o != m && o.At.Equals(targets[m.Id])));
                if (next == null) // everybody left waits for another: at least one ring
                {
                    var ring = new List<Man>();
                    for (var m = going[0]; !ring.Contains(m); m = going.First(o => o.At.Equals(targets[m.Id]))) ring.Add(m);
                    var last = going.First(o => o.At.Equals(targets[ring[ring.Count - 1].Id]));
                    foreach (var m in ring.Skip(ring.IndexOf(last))) { targets[m.Id] = m.At; going.Remove(m); }
                    continue;
                }
                going.Remove(next);
                order.Add(next.Id);
            }
            return order;
        }
    }

    // One tile of a man's way.
    public struct Stop
    {
        public float Left;   // time units left there, the reserve not taken off
        public bool Legal;   // the game lets him end there
        public bool Good;    // no fire, gas or strike, nobody there
    }

    public enum Way { None, Whole, Shorter }

    public static class Budget
    {
        // How far he gets. Whole = order the real tile, the game itself stops him in a good place (or there). Shorter = order way[index]. None = he stays.
        public static Way Reach(IList<Stop> way, float reserve, out int index)
        {
            index = -1;
            int games = -1;
            for (int i = 1; i < way.Count; i++)
            {
                if (way[i].Left < reserve) break;
                if (way[i].Legal) games = i;
                if (way[i].Legal && way[i].Good) index = i;
            }
            return index < 0 ? Way.None : index == games ? Way.Whole : Way.Shorter;
        }
    }
}
