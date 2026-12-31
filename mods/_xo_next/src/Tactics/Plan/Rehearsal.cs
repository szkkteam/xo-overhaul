using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    // Runs through every plan and every role once with made-up units, so that all of it is compiled before the first alien turn.
    public static class Rehearsal
    {
        public static int Run(Settings s)
        {
            int done = 0, lap = 0;
            var units = Enumerable.Range(1, 8).Select(i => new Unit { Id = i, Species = "psyon", Rank = i == 1 ? "leader" : "soldier", At = new Tile(i % 4 * 2, i / 4 * 2), TimeUnits = 60, TimeUnitsMax = 60 }).ToList();
            var foes = new List<Enemy> { new Enemy { Id = 90, At = new Tile(12, 4) }, new Enemy { Id = 91, At = new Tile(13, 6), Age = 1 } };
            var spot = new Spot { At = new Tile(12, 10), Seen = 1, Shot = true };
            var memory = new Memory();
            for (int round = 1; round <= 3; round++) done += Planner.Plan(units, foes, round, memory, s, new Random(round)).Count;
            // A wall between them, so that the corner and the way behind them are looked for too.
            var land = new Land { Width = 40, Depth = 40, Ship = new Tile(30, 30), Line = (a, b) => a.X < 8 == b.X < 8, Open = (a, b) => true, Steps = from => t => from.To(t) <= 30 ? (int)from.To(t) : -1 };
            for (int seed = 0; seed < 40; seed++) done += Planner.Plan(units, foes, 5, new Memory(), s, new Random(seed), land).Count;
            // Those far from the fight gather, wait and strike; one stands alone near a man.
            var far = Enumerable.Range(1, 6).Select(i => new Unit { Id = 20 + i, Species = "cleaner", Rank = "soldier", At = i == 6 ? new Tile(9, 38) : new Tile(i % 3 * 2, 30 + i / 3 * 2), TimeUnits = 60, TimeUnitsMax = 60 }).ToList();
            var gone = new Memory(); foreach (int y in new[] { 8, 8, 14, 20, 20 }) done += Planner.Plan(far, new List<Enemy> { new Enemy { Id = 92, At = new Tile(12, y) }, new Enemy { Id = 93, At = new Tile(13, y + 1) } }, ++lap, gone, s, new Random(lap), land).Count;
            if (land.Way(foes[0].At, units[0].At) != null) done++;
            if (land.Behind(foes[0].At, units[0].At, null) != null) done++;
            if (s.Hunters.Length > 0)
            {
                string[] kind = (s.Hunters[0] + ".").Split('.');
                units[7].Species = kind[0]; units[7].Rank = kind[1]; foes[0].Machine = true;
                for (int round = 4; round <= 5; round++) done += Planner.Plan(units, foes, round, memory, s, new Random(round)).Count;
            }
            foreach (PlanKind plan in Enum.GetValues(typeof(PlanKind)))
            {
                var d = Planner.Rehearse(plan, units.Take(4).ToList(), foes, s);
                foreach (var o in d.Orders) foreach (bool attack in new[] { true, false })
                    if (Bias.Of(d, o, attack, spot, s) > 0 | Rules.WorthTheWay(d, o, o.Unit.At, spot, 1, 0)) done++;
                done += Rules.Sequence(d.Orders, o => (d.Group.Number, o.Turn)).Count;
            }
            Rules.KillChance(0.5f, 3, 20, 30); Rules.Preference(true, true, true, s.Shared);
            return done;
        }
    }
}
