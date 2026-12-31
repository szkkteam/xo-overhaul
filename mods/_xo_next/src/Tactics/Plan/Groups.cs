using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    public static class Groups
    {
        public static bool Linked(Tile a, Tile b, Settings s)
        {
            int floors = Math.Abs(a.Floor - b.Floor);
            return floors < 2 && a.To(b) <= (floors == 0 ? s.LinkTiles : s.LinkTilesOtherFloor);
        }

        // Groups of 2 to MaxSize, the nearest join first; nobody in a group is further than two links from anybody else in it.
        // Whoever is bound, alone by nature or too far from everybody is in none of them.
        // `stands` = where somebody counts instead of where he is (a flanker on his way: with his leader). `before` = they were in one group last turn, which goes first.
        public static List<Group> Build(IEnumerable<Unit> units, Settings s, Func<Unit, Tile> stands = null, Func<Unit, Unit, bool> before = null)
        {
            var free = units.Where(u => u.Bound == null && !s.IsAlone(u) && !s.IsHunter(u)).OrderBy(u => u.Id).ToList();
            var at = free.ToDictionary(u => u, u => stands?.Invoke(u) ?? u.At);
            var of = free.ToDictionary(u => u, u => new List<Unit> { u });
            var pairs = new List<(Unit A, Unit B, float Far)>();
            for (int i = 0; i < free.Count; i++)
                for (int k = i + 1; k < free.Count; k++)
                {
                    // Who fought together last turn is not torn apart by a few steps, or two groups in the fight become three (log of 2026-12-23, round 7).
                    bool old = before != null && before(free[i], free[k]); Tile a = at[free[i]], b = at[free[k]];
                    if (Linked(a, b, s) || old && a.Floor == b.Floor && a.To(b) <= 1.5f * s.LinkTiles) pairs.Add((free[i], free[k], a.To(b) - (old ? 4 : 0)));
                }
            pairs = pairs.OrderBy(p => p.Far).ToList();
            foreach (var p in pairs)
            {
                List<Unit> a = of[p.A], b = of[p.B];
                if (a == b || a.Count + b.Count > s.MaxSize || a.Any(x => b.Any(y => at[x].To(at[y]) > 2 * s.LinkTiles))) continue;
                a.AddRange(b);
                foreach (var u in b) of[u] = a;
            }
            // The groups around him are full: his neighbour comes over to him.
            foreach (var p in pairs)
                foreach (var (lone, friend) in new[] { (p.A, p.B), (p.B, p.A) })
                    if (of[lone].Count == 1 && of[friend].Count > 2) { of[friend].Remove(friend); of[lone].Add(friend); of[friend] = of[lone]; }
            var groups = of.Values.Distinct().Where(g => g.Count > 1).Select(g => new Group { Leader = ByCommand(g, s).First(), Members = g.OrderBy(u => u.Id).ToList() }).OrderBy(g => g.Members[0].Id).ToList();
            for (int i = 0; i < groups.Count; i++) groups[i].Number = i + 1;
            return groups;
        }

        public static IOrderedEnumerable<Unit> ByCommand(IEnumerable<Unit> units, Settings s) =>
            units.OrderBy(u => u.Machine).ThenBy(s.RankOf).ThenByDescending(u => u.Health).ThenBy(u => u.Id);
    }
}
