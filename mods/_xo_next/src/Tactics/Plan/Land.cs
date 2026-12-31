using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    // The way on which the enemy would come to a group that he cannot see.
    public sealed class WayIn
    {
        public Tile Mouth;            // where he comes into sight: the first tile behind the last corner
        public Tile From;             // where he stood when they thought of it
        public HashSet<Tile> Watched; // from where that tile can be seen
    }

    // Where the bait can show himself and be gone again in the same turn.
    public sealed class Stage
    {
        public HashSet<Tile> Show;         // one or two of them look there, none is near, and the time units are enough for both ways
        public Dictionary<Tile, int> Back; // time units from a tile to the nearest one out of everybody's line; 0 = it is one
        public Func<Tile, bool> Sees;      // what the game says one of them has in view now, farther than our own 18 tiles too
        public List<Tile> Reach;           // where he can still go after he has shown himself; for the trace
    }

    // What everybody on the map knows about it: walls, ways, and where the enemy has landed (the game tells its AI that too).
    public sealed class Land
    {
        public int Width, Depth;
        public Tile? Ship;
        public Func<Tile, Tile, bool> Line;       // nothing between two tiles that blocks the view
        public Func<Tile, Func<Tile, int>> Steps; // from a tile: steps to every other one, below 0 = none within 30
        public Func<Tile, Tile, bool> Open;       // one can step from one tile to the next

        private const int LONG = 30, NEAR = 14, WATCH = 12;

        public bool Has(Tile t) => t.X >= 0 && t.Y >= 0 && t.X < Width && t.Y < Depth;

        // null = he sees them already, comes no way at all, or the corner is too far from them.
        public WayIn Way(Tile enemy, Tile home)
        {
            if (enemy.To(home) > LONG || Line(enemy, home)) return null;
            var steps = Steps(home);
            int left = steps(enemy);
            if (left <= 0 || left > LONG) return null;
            Tile at = enemy; Tile? mouth = null; bool seen = true; int far = 0;
            while (left > 0)
            {
                Tile? next = null;
                foreach (var t in Around(at))
                    if (steps(t) == left - 1 && Open(t, at) && (next == null || t.To(home) < next.Value.To(home))) next = t;
                if (next == null) return null;
                at = next.Value; left--;
                bool now = Line(enemy, at);
                if (seen && !now) { mouth = at; far = left; }
                seen = now;
            }
            if (mouth == null || seen || far > NEAR) return null;
            var m = mouth.Value; var watched = new HashSet<Tile>();
            for (int y = Math.Max(0, m.Y - WATCH); y <= Math.Min(Depth - 1, m.Y + WATCH); y++)
                for (int x = Math.Max(0, m.X - WATCH); x <= Math.Min(Width - 1, m.X + WATCH); x++)
                {
                    var t = new Tile(x, y, m.Floor);
                    if (t.To(m) <= WATCH && Line(m, t)) watched.Add(t);
                }
            return new WayIn { From = enemy, Mouth = m, Watched = watched };
        }

        internal const int STRAIGHT = 3, SLANTED = 4; // time units, as in the game
        internal static int Straight(Tile a, Tile b) => Math.Max(Math.Abs(a.X - b.X), Math.Abs(a.Y - b.Y)); // steps over open ground

        // Time units from the nearest of these tiles to every other one on the floor, up to `limit`. Who stands about is not in the way. `enough` sees every tile once, the nearest first, and may end the search.
        // `pays` leaves out a tile that costs so much already.
        public Dictionary<Tile, int> Costs(IEnumerable<Tile> from, int limit, Func<Tile, bool> enough = null, Func<Tile, int, bool> pays = null)
        {
            var cost = new Dictionary<Tile, int>(); int floor = -1; int[] best = null; // the same numbers + 1 for the tiles of one floor, quicker to look up
            var open = new List<Tile>[Math.Max(0, limit) + 1];
            open[0] = new List<Tile>();
            foreach (var t in from) { cost[t] = 0; open[0].Add(t); if (best == null) { floor = t.Floor; best = new int[Width * Depth]; } if (t.Floor == floor && Has(t)) best[t.Y * Width + t.X] = 1; }
            for (int c = 0; c <= limit; c++)
            {
                if (open[c] == null) continue;
                foreach (var t in open[c])
                {
                    bool quick = t.Floor == floor; if ((quick && Has(t) ? best[t.Y * Width + t.X] - 1 : cost[t]) != c) continue;
                    if (enough != null && enough(t)) return cost;
                    for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
                    {
                        int then = c + (dx != 0 && dy != 0 ? SLANTED : STRAIGHT);
                        var n = new Tile(t.X + dx, t.Y + dy, t.Floor);
                        if (dx == 0 && dy == 0 || then > limit || !Has(n) || (quick ? best[n.Y * Width + n.X] is int b && b > 0 && b - 1 <= then : cost.TryGetValue(n, out int had) && had <= then) || pays != null && !pays(n, then) || !Open(t, n)) continue;
                        // Not between two corners.
                        if (dx != 0 && dy != 0 && (!Open(t, new Tile(n.X, t.Y, t.Floor)) || !Open(t, new Tile(t.X, n.Y, t.Floor)))) continue;
                        cost[n] = then; if (quick) best[n.Y * Width + n.X] = then + 1; (open[then] ??= new List<Tile>()).Add(n);
                    }
                }
            }
            return cost;
        }

        // Somebody can come to this tile from one beside it.
        public bool Stands(Tile t) => Has(new Tile(t.X + 1, t.Y)) && Open(new Tile(t.X + 1, t.Y, t.Floor), t) || Has(new Tile(t.X - 1, t.Y)) && Open(new Tile(t.X - 1, t.Y, t.Floor), t)
            || Has(new Tile(t.X, t.Y + 1)) && Open(new Tile(t.X, t.Y + 1, t.Floor), t) || Has(new Tile(t.X, t.Y - 1)) && Open(new Tile(t.X, t.Y - 1, t.Floor), t);

        private IEnumerable<Tile> Around(Tile t)
        {
            for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
                if ((dx != 0 || dy != 0) && Has(new Tile(t.X + dx, t.Y + dy))) yield return new Tile(t.X + dx, t.Y + dy, t.Floor);
            yield return new Tile(t.X, t.Y, t.Floor + 1);
            if (t.Floor > 0) yield return new Tile(t.X, t.Y, t.Floor - 1);
        }

        // A place twelve tiles behind them: towards their ship, else on the side away from the others who fight them, else away from who asks. null = he is there already.
        public Tile? Behind(Tile them, Tile us, Tile? others)
        {
            double x, y;
            if (Ship is Tile s && s.To(them) > 6 && s.To(them) <= 40) { x = s.X - them.X; y = s.Y - them.Y; }
            else { var from = others is Tile o && o.To(them) > 3 ? o : us; x = them.X - from.X; y = them.Y - from.Y; }
            double n = Math.Sqrt(x * x + y * y);
            if (n < 1) return null;
            x /= n; y /= n;
            // Not beyond the edge of the map: the nearest direction in which there is room.
            foreach (int turn in new[] { 0, 20, -20, 40, -40, 60, -60, 80, -80, 100, -100 })
            {
                double a = turn * Math.PI / 180, c = Math.Cos(a), d = Math.Sin(a);
                var goal = new Tile((int)Math.Round(them.X + 12 * (x * c - y * d)), (int)Math.Round(them.Y + 12 * (x * d + y * c)), us.Floor);
                if (goal.X < 2 || goal.Y < 2 || goal.X >= Width - 2 || goal.Y >= Depth - 2) continue;
                return Bias.Angle(them, goal, us) < 60 ? (Tile?)null : goal;
            }
            return null;
        }
    }
}
