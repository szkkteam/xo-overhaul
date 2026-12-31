using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    // One of them where the game has put him, before the first turn.
    public sealed class Starter
    {
        public int Id;
        public Tile At;
        public bool Fixed; // has a post of his own (commander, crew inside the ship, guard, objective): stays where he is
    }

    public sealed class Post { public Tile At; public Tile Look; public int Party; public string Side; }

    // Where the enemies stand when a mission begins. The order of 2026-12-28: nobody within reach of the other side in the first round, so that both have one to get ready;
    // small groups, in cover, one or two of them off to the side, but never behind the squad. Numbers and values stay the game's.
    public static class Opening
    {
        public const int SHOT = 24;       // time units a man keeps for his shot
        public const int VIEW = 20;       // tiles from which he would take it
        public const int NEAR = 14;       // nobody starts nearer than this, whatever stands between
        private const int PARTY = 4, SPACE = 8, ROOM = 15, LOOK = 8; // men in a group; tiles between two groups; time units from the middle of a group to its last man; tiles ahead of him that cover is asked for
        private const int FRONT = 50, BACK = 110; // degrees off the line from the squad to them: up to the first in front, up to the second at the side, then behind
        private static readonly (int X, int Y)[] Compass = { (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1) };

        public sealed class Result
        {
            public readonly Dictionary<int, Post> Posts = new Dictionary<int, Post>(); // only of those who move
            public HashSet<Tile> Danger;                                               // where the squad can shoot at somebody in round 1
            public int Exposed, Still, Fixed;                                          // free ones in it before and after; ones with a post in it
            public int Reach;                                                          // time units of walking that were counted
            public string Text = "";
        }

        // Every tile somebody could shoot at in his first turn: he walks as far as leaves a shot and looks.
        public static HashSet<Tile> Reached(IReadOnlyCollection<Tile> men, int walk, Land land, Func<Tile, bool> free)
        {
            var seen = new HashSet<Tile>(); if (men.Count == 0) return seen;
            foreach (var floor in men.GroupBy(m => m.Floor))
            {
                var from = land.Costs(floor, Math.Max(0, walk)).Keys.Where(t => (t.X + t.Y) % 2 == 0 || floor.Contains(t)).ToList(); // every second one: what one sees his neighbour sees
                for (int y = 0; y < land.Depth; y++) for (int x = 0; x < land.Width; x++)
                {
                    var t = new Tile(x, y, floor.Key); if (!free(t)) continue;
                    if (floor.Any(m => m.To(t) < Math.Min(NEAR, 8 + walk / 6))) { seen.Add(t); continue; }
                    foreach (var f in from) if (Math.Abs(f.X - x) <= VIEW && Math.Abs(f.Y - y) <= VIEW && f.To(t) <= VIEW && land.Line(f, t)) { seen.Add(t); break; }
                }
            }
            return seen;
        }

        public static float Angle(double ax, double ay, double bx, double by)
        {
            double n = Math.Sqrt((ax * ax + ay * ay) * (bx * bx + by * by));
            return n < 0.001 ? 0 : (float)(Math.Acos(Math.Max(-1, Math.Min(1, (ax * bx + ay * by) / n))) * 180 / Math.PI);
        }

        // walls: what stands beside a tile in one of the eight directions (north first, clockwise): 0 nothing, 0.5 half, 1 full cover.
        public static float Cover(Tile t, Tile man, Func<Tile, int, float> walls)
        {
            int k = ((int)Math.Round(Math.Atan2(man.X - t.X, man.Y - t.Y) / (Math.PI / 4)) % 8 + 8) % 8;
            float a = walls(t, k); return a == 0 ? 0 : Math.Min(1, 0.8f * a + 0.1f * (walls(t, (k + 7) % 8) + walls(t, (k + 1) % 8)));
        }

        public sealed class Scene { public readonly Dictionary<int, Post> Posts = new Dictionary<int, Post>(); public Tile At, Goal; public int Seen; }

        // The order of 2026-12-29: the mission is under way when the squad arrives. A few of them are in its view from the first moment, busy with what they came for (goals: tubes, civilians,
        // the ship, a prisoner): as near to it as the squad can see, never nearer than NEAR and never behind the squad. The others stay out of reach (Arrange). null = nothing to be seen from here.
        // before: places of the scenes before this one. view: how many of the squad have a tile in view, with the way they look; without it whoever could see it if he looked there.
        private const int STAGE = 4, WIDE = 12; // tiles round the place of a scene; tiles to another scene
        public static Scene Stage(IReadOnlyList<Starter> all, IReadOnlyList<Tile> goals, IReadOnlyCollection<Tile> men, Land land, Func<Tile, bool> free, Func<Tile, int, float> walls, Random dice, int size, IReadOnlyCollection<Tile> before = null, Func<Tile, int> view = null)
        {
            var movers = all.Where(s => !s.Fixed).ToList(); if (men.Count == 0 || goals.Count == 0 || size < 2 || movers.Count < size) return null;
            int floor = men.GroupBy(m => m.Floor).OrderByDescending(g => g.Count()).First().Key; var ground = men.Where(m => m.Floor == floor).ToList();
            double mx = ground.Average(m => m.X), my = ground.Average(m => m.Y), ax = movers.Average(s => s.At.X) - mx, ay = movers.Average(s => s.At.Y) - my;
            if (Math.Sqrt(ax * ax + ay * ay) < 6) { ax = land.Width / 2.0 - mx; ay = land.Depth / 2.0 - my; }
            bool middle = Math.Sqrt(ax * ax + ay * ay) < 6;
            var way = land.Costs(ground, 900); var taken = new HashSet<Tile>(all.Where(s => s.Fixed).Select(s => s.At).Concat(men).Concat(goals)); var starts = new HashSet<Tile>(movers.Select(s => s.At));
            var eyes = new Dictionary<Tile, int>(); int Eyes(Tile t) => eyes.TryGetValue(t, out int n) ? n : eyes[t] = view != null ? view(t) : ground.Count(m => m.To(t) <= Rules.SIGHT && land.Line(m, t));
            bool Good(Tile t) => way.ContainsKey(t) && !taken.Contains(t) && free(t) && !starts.Contains(t) && Rules.Nearest(ground, t) >= NEAR && (middle || Angle(ax, ay, t.X - mx, t.Y - my) <= BACK);
            var near = new List<Tile>(); int far = (int)Rules.SIGHT;
            for (int y = (int)my - far - 8; y <= my + far + 8; y++) for (int x = (int)mx - far - 8; x <= mx + far + 8; x++) { var t = new Tile(x, y, floor); if (Good(t) && Eyes(t) > 0 && (before == null || before.All(o => o.To(t) > WIDE))) near.Add(t); }
            Tile Goal(Tile t) => goals.OrderBy(g => g.To(t) + 3 * Math.Abs(g.Floor - t.Floor)).First();
            Scene best = null; float most = float.MinValue; int tried = 0;
            foreach (var (t, v) in near.Select(t => (t, V: -Goal(t).To(t) + 0.5f * Math.Min(4, Eyes(t)) + (float)dice.NextDouble() * 2)).OrderByDescending(p => p.V).ThenBy(p => p.t.X).ThenBy(p => p.t.Y))
            {
                if (tried++ >= 16) break;
                var goal = Goal(t); var got = new List<Tile>(); var costs = land.Costs(new[] { t }, 3 * STAGE + 3);
                foreach (var x in costs.Keys.Where(x => x.To(t) <= STAGE && Good(x)).OrderByDescending(x => Math.Min(3, Eyes(x)) + 1.5f * Shelter(x) - 0.25f * x.To(goal) + (float)dice.NextDouble()).ThenBy(x => x.X).ThenBy(x => x.Y))
                {
                    if (got.Any(o => o.To(x) < 2)) continue;
                    got.Add(x); if (got.Count == size) break;
                }
                int seen = got.Count(x => Eyes(x) > 0); if (got.Count < size || seen * 2 < size) continue;
                float worth = v + seen + got.Sum(Shelter); if (worth <= most) continue;
                most = worth; best = new Scene { At = t, Goal = goal, Seen = seen };
                foreach (var s in movers.OrderBy(s => s.At.To(t)).ThenBy(s => s.Id).Take(size)) { var at = got.OrderBy(o => o.To(s.At)).First(); got.Remove(at); best.Posts[s.Id] = new Post { At = at, Look = goal, Party = 0, Side = "scene" }; }
            }
            return best;

            float Shelter(Tile t)
            {
                var man = ground.OrderBy(m => m.To(t)).First(); double dx = man.X - t.X, dy = man.Y - t.Y, n = Math.Max(1, Math.Sqrt(dx * dx + dy * dy));
                return Cover(t, new Tile((int)Math.Round(t.X + dx / n * LOOK), (int)Math.Round(t.Y + dy / n * LOOK), t.Floor), walls);
            }
        }

        // walk: time units a man has for walking in his first turn when he keeps a shot. goals: what they are here for; every second group begins near one of them. free: somebody can stand there and nobody of the others does; the starters themselves do not count.
        public static Result Arrange(IReadOnlyList<Starter> all, IReadOnlyCollection<Tile> men, int walk, Land land, Func<Tile, bool> free, Func<Tile, int, float> walls, Random dice, IReadOnlyList<Tile> goals = null)
        {
            var result = new Result { Reach = walk }; if (men.Count == 0 || all.Count == 0) return result;
            var starters = all.Where(s => !s.Fixed).ToList(); int floor = men.GroupBy(m => m.Floor).OrderByDescending(g => g.Count()).First().Key;
            var stand = new HashSet<Tile>(all.Select(s => s.At)); bool Seen(Tile t) => free(t) || stand.Contains(t); // the game calls a tile taken when somebody stands on it
            var danger = result.Danger = Reached(men, walk, land, Seen);
            result.Fixed = all.Count(s => s.Fixed && danger.Contains(s.At)); result.Exposed = result.Still = starters.Count(s => danger.Contains(s.At));
            var movers = starters.Where(s => s.At.Floor == floor).ToList(); if (movers.Count == 0) return result;
            // Ground on which they can meet each other at all: who stands in a closed yard is of no use to anybody.
            var way = land.Costs(men.Where(m => m.Floor == floor), 900);
            var taken = new HashSet<Tile>(all.Except(movers).Select(s => s.At));
            var ground = way.Keys.Where(t => free(t) && !taken.Contains(t) && !men.Contains(t)).ToList();
            var safe = ground.Where(t => !danger.Contains(t)).ToList(); int needed = movers.Count * 6;
            // A small map without so much room: then at least nobody who can be shot at after half the way, or from where the squad stands.
            foreach (int less in new[] { walk / 2, 0 })
            {
                if (safe.Count >= needed) break;
                var nearer = Reached(men, less, land, Seen); safe = ground.Where(t => !nearer.Contains(t)).ToList(); result.Reach = less; danger = nearer;
            }
            if (safe.Count < needed) { result.Text = $"no room: {safe.Count} tiles out of reach for {movers.Count}"; return result; }

            var room = new HashSet<Tile>(safe);
            double mx = men.Average(m => m.X), my = men.Average(m => m.Y), ax = movers.Average(s => s.At.X) - mx, ay = movers.Average(s => s.At.Y) - my;
            if (Math.Sqrt(ax * ax + ay * ay) < 6) { ax = land.Width / 2.0 - mx; ay = land.Depth / 2.0 - my; } // they are all around: the front is where the map lies
            bool middle = Math.Sqrt(ax * ax + ay * ay) < 6; // the squad starts in the middle: no front and no back
            float Off(Tile t) => middle ? 0 : Angle(ax, ay, t.X - mx, t.Y - my);
            Tile Nearest(Tile t) => men.OrderBy(m => m.To(t)).First();

            // Groups: who stands farthest out takes the nearest ones with him.
            var parties = new List<List<Starter>>(); var left = movers.OrderBy(s => s.Id).ToList(); int groups = Math.Max(1, (int)Math.Round(left.Count / (double)PARTY));
            for (int g = groups; g > 0; g--)
            {
                var first = left.OrderByDescending(s => Nearest(s.At).To(s.At)).ThenBy(s => s.Id).First(); int size = (int)Math.Ceiling(left.Count / (double)g);
                var party = left.OrderBy(s => s.At.To(first.At)).ThenBy(s => s.Id).Take(size).ToList(); parties.Add(party); left.RemoveAll(party.Contains);
            }

            // One group in three goes to the side, at least one of two; those who are nearest to it already.
            Tile Middle(List<Starter> p) => new Tile((int)Math.Round(p.Average(s => s.At.X)), (int)Math.Round(p.Average(s => s.At.Y)), floor);
            int beside = middle ? 0 : groups < 2 ? 0 : Math.Max(1, groups / 3);
            var sides = new HashSet<List<Starter>>(parties.OrderByDescending(p => { float o = Off(Middle(p)); return o > BACK ? BACK - (o - BACK) : o; }).Take(beside));

            var homes = new List<Tile>(); var used = new HashSet<Tile>(); int number = 0; var open = goals?.Where(g => g.Floor == floor).ToList() ?? new List<Tile>();
            foreach (var party in parties.OrderBy(p => sides.Contains(p) ? 0 : 1).ThenByDescending(p => p.Count))
            {
                var home = Middle(party); bool side = sides.Contains(party); number++;
                if (number % 2 == 1 && open.Count > 0) { home = open.OrderBy(g => g.To(home)).First(); var there = home; open.RemoveAll(g => g.To(there) < WIDE); } // out in the field, at the next one
                float Worth(Tile t)
                {
                    float off = Off(t), v = -t.To(home) - 0.02f * Math.Max(0, way[t] - 150);                           // near where the game wanted them, and not out of the world
                    v -= off > BACK ? 60 + off - BACK : side ? (off < FRONT ? 0.5f * (FRONT - off) + 5 : 0) : (off > FRONT ? 0.3f * (off - FRONT) : 0);
                    foreach (var h in homes) { float d = h.To(t); if (d < SPACE) v -= 6 * (SPACE - d); }
                    return v;
                }
                var places = safe.Where(t => !used.Contains(t)).Select(t => (t, V: Worth(t) + (float)dice.NextDouble() * 4)).OrderByDescending(p => p.V).ThenBy(p => p.t.X).ThenBy(p => p.t.Y).ToList();
                List<Tile> best = null; float most = float.MinValue; Tile middleOf = home; int tried = 0;
                foreach (var (t, v) in places)
                {
                    if (tried >= 24) break; if (tried > 0 && v < most - 25) break;
                    tried++;
                    var near = land.Costs(new[] { t }, ROOM); var got = new List<Tile>(); float sum = 0;
                    foreach (var x in near.Keys.Where(x => room.Contains(x) && !used.Contains(x)).Select(x => (x, V: Shelter(x) - 0.02f * near[x] + (land.Line(t, x) ? 0.15f : 0))).OrderByDescending(x => x.V).ThenBy(x => x.x.X).ThenBy(x => x.x.Y))
                    {
                        if (got.Any(o => o.To(x.x) < 2)) continue; // no grenade for all of them
                        got.Add(x.x); sum += Shelter(x.x); if (got.Count == party.Count) break;
                    }
                    if (got.Count < party.Count) continue;
                    float whole = v + 14 * sum / party.Count; // full cover for all is worth fourteen tiles
                    if (whole > most) { most = whole; best = got; middleOf = t; }
                }
                if (best == null) continue; // no room for all of them together: they stay
                homes.Add(middleOf); string where = Off(middleOf) > BACK ? "behind" : Off(middleOf) > FRONT ? "side" : "front";
                foreach (var s in party.OrderBy(s => best.Min(b => b.To(s.At))).ThenBy(s => s.Id))
                {
                    var at = best.OrderBy(b => b.To(s.At)).First(); best.Remove(at); used.Add(at);
                    foreach (var o in Compass) used.Add(new Tile(at.X + o.X, at.Y + o.Y, at.Floor));
                    result.Posts[s.Id] = new Post { At = at, Look = Nearest(at), Party = number, Side = where };
                }
            }
            // Whoever stays may not stand on a tile that has been given away.
            var staying = new HashSet<Tile>(movers.Where(s => !result.Posts.ContainsKey(s.Id)).Select(s => s.At));
            foreach (int id in result.Posts.Where(p => staying.Contains(p.Value.At)).Select(p => p.Key).ToList()) result.Posts.Remove(id);
            result.Still = starters.Count(s => result.Danger.Contains(result.Posts.TryGetValue(s.Id, out var p) ? p.At : s.At));
            result.Text = $"{movers.Count} in {homes.Count} groups, {result.Posts.Values.Select(p => (p.Party, p.Side)).Distinct().Count(p => p.Side == "side")} at the side";
            return result;

            // Against somebody who comes from the squad.
            float Shelter(Tile t)
            {
                var man = Nearest(t); double dx = man.X - t.X, dy = man.Y - t.Y, n = Math.Max(1, Math.Sqrt(dx * dx + dy * dy));
                return Cover(t, new Tile((int)Math.Round(t.X + dx / n * LOOK), (int)Math.Round(t.Y + dy / n * LOOK), t.Floor), walls);
            }
        }
    }
}
