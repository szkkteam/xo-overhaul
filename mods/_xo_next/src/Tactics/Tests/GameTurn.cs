using System;
using System.Collections.Generic;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// One turn of one alien against one man as the game plays it (CombatantAttackAIBehavior, DecisionLayer.DetermineMood), on a real map.
// Whoever has seen a man lately and has not attacked yet decides in the mood "attack": a tile to shoot from is worth 20 there. He stops on the way
// for a shot unless his goal has one too, attacks after the walk, and then decides again. The points are those of the live logs of 23 December.
internal sealed class GameTurn
{
    private const int SHOT = 24, CROUCH = 4;

    public Board Map;
    public Tile Man;
    public Func<Tile, bool> Seen;   // what the side believes the man sees
    public Settings S;
    public bool Ours = true;        // false = the game alone
    public HashSet<Tile> Taken;     // where others stand
    public List<Tile> Men;          // more than one: then `SeenBy` says how many of them see a tile, and `Prefer` whom the group has picked
    public Func<Tile, int> SeenBy;
    public Tile? Prefer;
    public Dictionary<Tile, HashSet<int>> Attackers; // who has attacked whom in this turn; null = nobody counts
    public bool Forgets;            // a planted fault: nobody tells him that he burns
    public HashSet<Tile> Fire;      // tiles in fire or gas
    public bool Hit;                // he has been hit since his last turn
    public List<Tile> Bodies;       // up to 1.17.17: dead men whom he sees counted as men beside him

    public bool Silent;             // the first 1.17.18: who has shifted a tile or two and not got away holds his fire

    // What came of it.
    public int Shots, AttackMoods, Left;
    public readonly List<Tile> ShotAt = new List<Tile>();
    public readonly List<Tile> ShotFrom = new List<Tile>(), Stops = new List<Tile>();
    public double Points, Cover;    // of the last tile taken

    private bool InLine(Tile m, Tile t) => m.To(t) <= Rules.SIGHT && Map.Line(m, t);
    private bool InLine(Tile t) => Men == null ? InLine(Man, t) : Men.Any(m => InLine(m, t));
    private float Near(Tile t) => Men == null ? Man.To(t) : Men.Min(m => m.To(t));
    private int Watched(Tile t) => SeenBy != null ? SeenBy(t) : Seen(t) ? 1 : 0;

    private bool Spent(Tile man, int by) => Ours && Attackers != null && Attackers.TryGetValue(man, out var a) && Rules.Spent(a.Count(x => x != by), false);
    private void Note(Tile man, int by) { if (Attackers == null) return; if (!Attackers.TryGetValue(man, out var a)) Attackers[man] = a = new HashSet<int>(); a.Add(by); }

    // met: he has seen a man in the last rounds.
    public Tile Play(Decision d, Order o, bool met)
    {
        Tile at = o.Unit.At; int tu = (int)o.Unit.TimeUnitsMax, attacks = 0; bool turned = false, stuck = false;
        bool Holds(Tile t) => Ours && !stuck && Rules.HoldsFire(d, o, t, Bodies == null ? Men ?? new List<Tile> { Man } : (Men ?? new List<Tile> { Man }).Concat(Bodies.Where(m => InLine(m, t))), Hit, S);
        void Turn() { if (Ours && o.Role == Role.Bait && o.Shown && d.Stage != null && !turned) { turned = true; Planner.Turn(d.Stage, at, tu, new List<Tile> { Man }, Map.Land); } }
        for (int phase = 0; phase < 6; phase++)
        {
            met |= InLine(at);
            o.Met = met || attacks > 0; // Steer.Bias
            bool attack = met && attacks == 0 && tu >= SHOT && !Holds(at);
            if (attack) AttackMoods++;
            stuck = false; // Steer.PickBegins
            Turn();
            bool burns = Fire != null && Fire.Contains(at); if (Ours && !Forgets && o.Role == Role.Runner) o.Burns |= burns; // Steer.Bias
            var costs = Map.Land.Costs(new[] { at }, Math.Max(0, tu - CROUCH));
            Tile goal = at; double most = double.MinValue; float here = 0, there = 0; Spot spot = default;
            foreach (var t in costs)
            {
                if (!t.Key.Equals(at) && Taken.Contains(t.Key)) continue;
                bool shot = InLine(t.Key) && tu - t.Value - CROUCH >= SHOT, seen = Watched(t.Key) > 0; float cover = Map.Cover(t.Key, (IEnumerable<Tile>)Men ?? new[] { Man });
                var s = new Spot { At = t.Key, Seen = Watched(t.Key), Cover = cover, Shot = shot, Hazard = burns || Fire != null && Fire.Contains(t.Key) };
                double ours = Ours ? Bias.Of(d, o, attack, s, S) : 0; if (t.Key.Equals(at)) here = (float)ours;
                double v = (Fire != null && Fire.Contains(t.Key) ? -80 : 0) + 10 - 3.3 * Taken.Count(x => x.To(t.Key) < 2) + ours
                    + (attack ? (shot ? 24 : 0) + 6 * cover + (Near(t.Key) > 5 ? 2 : 0) : 20 * cover - (shot ? 7 : 0) - (seen ? 2 : 0) - 5 * Math.Max(0, 1 - Near(t.Key) / 18)) - 2.5 * Math.Min(4, Math.Max(0, s.Seen - 1));
                if (v > most) { most = v; goal = t.Key; spot = s; there = (float)ours; Points = ours; Cover = 20 * cover; }
            }
            if (Ours && goal.Equals(at) && o.Role == Role.Flanker) o.Left = null; // Steer.Picked: he does not get on, so he shoots
            bool goalShot = InLine(goal) && tu - costs[goal] - CROUCH >= SHOT, fired = false;
            bool passes = Ours && o.Role == Role.Bait && !o.Shown && d.Stage != null && d.Stage.Show.Contains(goal) || Ours && o.Role == Role.Flanker && Rules.WorthTheWay(d, o, at, spot, there, here);
            foreach (var step in Way(costs, goal).Skip(1))
            {
                tu -= step.Cost; at = step.At; met |= InLine(at);
                if (!at.Equals(goal) && InLine(at) && !goalShot && !passes && tu >= SHOT && !Holds(at) && !Taken.Contains(at)) break; // stops for a shot
            }
            Stops.Add(at); Left = tu;
            stuck = o.Role == Role.Runner && at.Equals(goal) && (Silent ? at.Equals(o.Unit.At) : !Rules.GotAway(d, o, at)); // Steer.Attacks
            if (InLine(at) && tu >= SHOT && !Holds(at))
            {
                int home = 0; bool stage = Ours && o.Role == Role.Bait && d.Stage != null && d.Stage.Back.TryGetValue(at, out home) && home > 0; // Steer.BackFirst
                if (!stage || tu - SHOT >= home + CROUCH) { fired = true; attacks++; Shots++; ShotFrom.Add(at); var from = at; ShotAt.Add(Men == null ? Man : Ours && Prefer is Tile p && InLine(p, from) && !Spent(p, o.Unit.Id) ? p : Men.Where(m => InLine(m, from)).OrderBy(m => Spent(m, o.Unit.Id)).ThenBy(m => m.To(from)).First()); Note(ShotAt.Last(), o.Unit.Id); tu -= SHOT; }
            }
            if (fired) { o.Shown |= o.Role == Role.Bait; continue; }
            if (Ours && o.Role == Role.Bait && !o.Shown && InLine(at)) { o.Shown = true; continue; } // Steer.AttackBegins
            break;
        }
        o.Unit.At = at;
        return at;
    }

    private List<(Tile At, int Cost)> Way(Dictionary<Tile, int> costs, Tile goal)
    {
        var way = new List<(Tile, int)>(); var t = goal;
        while (costs[t] > 0)
        {
            Tile? before = null;
            for (int dy = -1; dy <= 1 && before == null; dy++) for (int dx = -1; dx <= 1; dx++)
            {
                var n = new Tile(t.X + dx, t.Y + dy, t.Floor);
                if ((dx != 0 || dy != 0) && costs.TryGetValue(n, out int c) && c + (dx != 0 && dy != 0 ? 4 : 3) == costs[t] && Map.Land.Open(n, t)) { before = n; break; }
            }
            if (before == null) throw new InvalidOperationException("no way back");
            way.Add((t, costs[t] - costs[before.Value])); t = before.Value;
        }
        way.Add((t, 0)); way.Reverse();
        return way;
    }
}
