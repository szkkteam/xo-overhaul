using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.Tactics
{
    public static partial class Steer
    {
        // Does a plan show? For each unit under a plan: what came out differently from the game's own choice. And how many groups near an enemy have a plan at all.
        internal static class Tally
        {
            internal const int TILE = 1, PATROL = 2, ORDER = 4, SHOT = 8;
            private const float FIGHT = 25; // tiles

            private sealed class Row { public int Units, Tile, Patrol, Order, Shot, Any; }

            private static readonly Dictionary<PlanKind, Row> _rows = new Dictionary<PlanKind, Row>(); // since Reset
            private static int _near, _planned, _crowd, _grouped, _turnNear, _turnPlanned;
            private static readonly Dictionary<int, (PlanKind Plan, int Marks)> _now = new Dictionary<int, (PlanKind, int)>(); // of this turn, by entity id
            private static bool _ordered;

            internal static void Reset() { _rows.Clear(); _near = _planned = _crowd = _grouped = 0; }

            internal static void Forget() { _now.Clear(); _ordered = false; _turnNear = _turnPlanned = 0; }

            internal static void Begin(List<Unit> units, List<Enemy> enemies, List<Decision> decisions)
            {
                foreach (var d in decisions)
                {
                    if (d.Plan != null) foreach (var o in d.Orders.Where(o => o.Role != Role.Free)) _now[o.Unit.Id] = (d.Plan.Value, 0);
                    if (d.Nearest <= FIGHT) { _turnNear++; if (d.Plan != null) _turnPlanned++; }
                }
                _near += _turnNear; _planned += _turnPlanned;
                var fresh = enemies.Where(e => !e.Harmless && e.Age < 2).ToList();
                var inGroup = new HashSet<int>(decisions.SelectMany(d => d.Group.Members).Select(u => u.Id));
                foreach (var u in units.Where(u => u.Bound == null && fresh.Any(e => e.At.To(u.At) <= FIGHT))) { _crowd++; if (inGroup.Contains(u.Id)) _grouped++; }
            }

            internal static void Mark(int unit, int what) { if (_now.TryGetValue(unit, out var n)) _now[unit] = (n.Plan, n.Marks | what); }

            // The whole row is there only when the game asks the first time in a turn.
            internal static void Sequence(List<Entity> game, List<Entity> ours)
            {
                if (_ordered) return;
                _ordered = true;
                for (int i = 0; i < game.Count; i++) if (!ReferenceEquals(game[i], ours[i])) Mark(ours[i].ID, ORDER);
            }

            internal static void End(int round)
            {
                if (_now.Count == 0 && _turnNear == 0) return;
                var words = new List<string>();
                foreach (var plan in _now.Values.GroupBy(n => n.Plan).OrderBy(p => p.Key))
                {
                    if (!_rows.TryGetValue(plan.Key, out var all)) _rows[plan.Key] = all = new Row();
                    var turn = new Row();
                    foreach (var r in new[] { all, turn })
                        foreach (var n in plan)
                        {
                            r.Units++; if ((n.Marks & TILE) != 0) r.Tile++; if ((n.Marks & PATROL) != 0) r.Patrol++; if ((n.Marks & ORDER) != 0) r.Order++; if ((n.Marks & SHOT) != 0) r.Shot++; if (n.Marks != 0) r.Any++;
                        }
                    words.Add(Words(plan.Key, turn));
                }
                if (Watch.Trace) Overhaul.Log.Error($"[xo] tactics r{round} CHANGED: {_turnPlanned} of {_turnNear} groups near a known enemy have a plan; {string.Join("; ", words)}");
            }

            private static string Words(PlanKind plan, Row r) => $"{plan} {r.Any} of {r.Units} units (tile {r.Tile}, no patrol {r.Patrol}, order {r.Order}, shot passed up {r.Shot})";

            internal static string All() => $"{_planned} of {_near} group turns near a known enemy have a plan, {_grouped} of {_crowd} aliens there are in a group; changed: {(_rows.Count == 0 ? "nobody followed a plan" : string.Join("; ", _rows.OrderBy(r => r.Key).Select(r => Words(r.Key, r.Value))))}";

            // Percent; nothing to count = 0, so that a check for "at least" fails.
            internal static double Planned => Percent(_planned, _near);
            internal static double Grouped => Percent(_grouped, _crowd);
            internal static double Changed => Percent(_rows.Values.Sum(r => r.Any), _rows.Values.Sum(r => r.Units));

            private static double Percent(int part, int whole) => whole == 0 ? 0 : 100.0 * part / whole;
        }
    }
}
