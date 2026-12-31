using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    public sealed class Order
    {
        public Unit Unit;
        public Role Role;
        public int Turn; // place in the order of the group
        public bool Met; // he has attacked in this turn, or has seen an enemy himself lately; kept up to date by the one who asks for points
        public bool Shown; // the bait: he has been seen or has shot in this turn; the same
        public bool Burns; // he began his turn, or stood in it, in fire or gas; kept up to date by the one who asks for points
        public Dictionary<Tile, int> Left; // the flanker: time units from a tile to the nearest place beside the man; null = not looked for
        public bool Flees; // the runner: one move takes him away from every man; else he holds his place and shoots
    }

    public sealed class Decision
    {
        public Group Group;
        public PlanKind? Plan;  // null = none fits, everybody does what the game says
        public float Weight;    // of the plan that was drawn, as a share of all that fitted
        public int Fitting, Rounds; // how many plans fitted; for how many rounds the plan has been followed
        public string Why = "";
        public Tile? Anchor;
        public WayIn Way; // bait and ambush: round which corner they come
        public Unit Bait; // who goes out, and where; Stage = null: nobody has to any more, because they are coming
        public Stage Stage;
        public Tile? Goal; // strike the rear: the place behind them
        public int Side; // and on which side of them the group goes round: 1 or -1
        public Tile Base; // middle of the pinners, or of the group
        public List<Order> Orders = new List<Order>();
        public List<Enemy> Targets = new List<Enemy>(); // whom the group prefers to shoot, best first; the next one when he is down
        public int Target; // the enemy at the anchor, 0 = none
        public Tile? Looks; // a place far off in the direction in which that enemy looks; null = nobody sees him now. Kept up to date by the one who asks for points
        public Func<(float X, float Y)?> Front;
        public List<Tile> Men = new List<Tile>(); // where they know somebody to be, seen in this round or the last
        public bool AtHome; // they hold quiet inside their own ship: it is not left empty for a rumour
        public bool Closer; // hold quiet, but come nearer in cover: they have known of us for two rounds, and nobody comes
        public bool Going; // gather and rush: the rush is on
        public bool Advance; // an enemy is known near them and the opening is over: nobody goes on patrol, who cannot shoot goes nearer
        public bool Careful; // Settings.Careful
        public bool Outgunned; // more of them near than we are: who has shot does not stay in their view
        public Dictionary<Tile, int> Path; // muster: time units from a tile to the place where they gather. In every other plan: where to go after the shot, null = nowhere
        internal WayRound? Round; // pin and flank: whom, by whom, and how
        public void Look() => Looks = Anchor is Tile a && Front?.Invoke() is (float X, float Y) f ? new Tile(a.X + (int)Math.Round(100 * f.X), a.Y + (int)Math.Round(100 * f.Y), a.Floor) : (Tile?)null;
        public float Nearest = float.MaxValue; // tiles from the nearest member to an enemy seen this round or the last
    }

    // A way round one man. Left = time units from every tile on it to the nearest place beside or behind him from which he can be seen.
    internal struct WayRound { public Enemy Man; public List<Unit> Who; public Dictionary<Tile, int> Left; }

    // Lives as long as the running mission. Nothing of it is saved: after loading every group chooses again.
    public sealed class Memory
    {
        // Plan = null: the group did what the game says. Went = rounds since the rush began; Lost = members who fell since the group last ran away.
        internal sealed class Held { public PlanKind? Plan; public int Rounds, Size, Target, Went, Lost, Dead, Kills, Side; public int Vain; public bool Going, Shown, Judged; public Decision Last; public List<int> Members, Flankers; public WayIn Way; public Tile? Goal, Anchor; public Tile Middle; public float Angle; }
        internal readonly Dictionary<int, Held> ByLeader = new Dictionary<int, Held>();
        internal readonly Dictionary<int, float> Health = new Dictionary<int, float>();
        internal readonly Dictionary<int, Tile> Stood = new Dictionary<int, Tile>(); // where each of us was at the end of our last turn
        internal readonly Dictionary<int, int> Quiet = new Dictionary<int, int>(); // rounds a unit has held quiet since it last followed another plan
        internal readonly Dictionary<(int Unit, PlanKind Plan), int> Rest = new Dictionary<(int, PlanKind), int>(); // the round in which a bait or a strike of his group ended
        // What this mission has taught them. Shown = how often the enemy has seen a plan begin; Worth = 1.5 after a kill, a third after heavy losses for nothing.
        internal readonly Dictionary<PlanKind, int> Shown = new Dictionary<PlanKind, int>();
        internal readonly Dictionary<PlanKind, float> Worth = new Dictionary<PlanKind, float>();
        internal readonly Dictionary<int, Tile> Men = new Dictionary<int, Tile>(); // where each enemy was believed to be last turn
        public readonly HashSet<int> Fallen = new HashSet<int>(); // enemies who went down since the last turn and whom the side had in sight; filled by the one who asks
        internal readonly Dictionary<int, int> Tired = new Dictionary<int, int>(); // the round in which a unit's group gave up gathering
        internal List<(Tile At, int Round)> Last = new List<(Tile, int)>();        // where they were seen last, until somebody has been there

        internal readonly Dictionary<int, int> Party = new Dictionary<int, int>(); // who has left for an enemy out of sight, and with which group
        internal int Looked; // tiles looked at for ways out in this turn
        // Where those gather who are not in the fight yet. Kept from turn to turn until they are together, or somebody comes.
        internal sealed class Rally { public Tile At; public Dictionary<Tile, int> Path; public HashSet<int> Units = new HashSet<int>(); }
        internal readonly List<Rally> Rallies = new List<Rally>();
        internal readonly Dictionary<int, int> Gathered = new Dictionary<int, int>(); // the round in which a unit had gathered: now it fights, and does not gather again at once
        internal readonly HashSet<int> Strikes = new HashSet<int>(); // who strikes in this turn, together with others
        internal bool Alarm; // the shooting has begun
        internal int Since; // rounds in a row in which somebody of the enemy was known
        internal int Parties, Sent; // how many so far, and the round of the last one

        public int Quietest => Quiet.Count == 0 ? 0 : Quiet.Values.Max();
    }

    public static class Planner
    {
        public const float NEAR = 20; // tiles from the nearest member: enemies who count against a group
        public const float FAR = 30;     // and those it can do something about: further away it waits, patrols or comes to look
        private const int REST = 4;    // rounds until they gather again after having given it up
        private const int SEARCH = 12; // rounds a last sighting is worth going to
        private const float TOGETHER = 12; // men so near to each other fight together
        private const float LURE = 24; // so far a bait can still go to be seen at 18
        private const float HAND = 10; // so near a man takes the place from them
        private const int STRIKE = 3, TREK = 130, AGAIN = 2, SHOT = 24, AIMS = 4; // so many strike in one turn; the longest way to the place; rounds until who has struck may wait again; time units of a shot; men looked at
        private const float ROUND = 30; // so far a flanker may be from the others and still belong to them

        // One alien turn. `units` = the whole side, the bound ones too.
        public static List<Decision> Plan(List<Unit> units, List<Enemy> enemies, int round, Memory memory, Settings s, Random dice, Land land = null)
        {
            if (s.Intensity <= 0) return new List<Decision>(); // no orders at all: the game alone
            var civilians = enemies.Where(e => e.Harmless && e.Age < 2).ToList();
            enemies = enemies.Where(e => !e.Harmless).ToList();
            if (land != null) foreach (var u in units)
                u.Seen = u.Pinned || memory.Health.TryGetValue(u.Id, out float had) && u.Health < had || enemies.Any(e => e.Age < 2 && e.At.To(u.At) <= Rules.SIGHT && land.Line(e.At, u.At));
            var byId = units.ToDictionary(u => u.Id);
            Tile Stands(Unit man)
            {
                foreach (var h in memory.ByLeader)
                {
                    // Who goes behind them goes with the leader, also when a wall is between for a turn.
                    if (h.Value.Plan == PlanKind.StrikeRear && h.Value.Members.Contains(man.Id) && byId.TryGetValue(h.Key, out var leads) && leads.Bound == null && leads.At.To(man.At) <= ROUND) return leads.At;
                    if (h.Value.Plan != PlanKind.PinAndFlank || !h.Value.Flankers.Contains(man.Id)) continue;
                    // The leader may be the one who goes round; then those who stayed keep the place.
                    int home = !h.Value.Flankers.Contains(h.Key) ? h.Key : h.Value.Members.Where(m => !h.Value.Flankers.Contains(m) && byId.ContainsKey(m)).DefaultIfEmpty(h.Key).First();
                    if (byId.TryGetValue(home, out var stayed) && stayed.Bound == null && stayed.At.To(man.At) <= ROUND) return stayed.At;
                }
                return man.At;
            }
            var was = memory.ByLeader.SelectMany(h => h.Value.Members.Select(m => (Man: m, Leader: h.Key))).GroupBy(m => m.Man).ToDictionary(m => m.Key, m => m.First().Leader);
            var groups = Groups.Build(units, s, Stands, (a, b) => was.TryGetValue(a.Id, out int x) && was.TryGetValue(b.Id, out int y) && x == y);
            var alive = new HashSet<int>(units.Select(u => u.Id));
            var next = new Dictionary<int, Memory.Held>();
            foreach (var u in units) u.Hit = memory.Health.TryGetValue(u.Id, out float had) && u.Health < had;
            var decisions = new List<Decision>();
            var goingOn = new HashSet<Memory.Held>();
            Remember(memory, units, enemies, round);
            // Nobody has seen them, but the shots were heard: to where one of us has fallen or was hit.
            if (s.Help && enemies.Count == 0)
                foreach (var had in memory.Stood) if (!alive.Contains(had.Key) || byId[had.Key].Hit) memory.Last.Add((alive.Contains(had.Key) ? byId[had.Key].At : had.Value, round));
            Learn(memory, alive, enemies);
            memory.Looked = 0;
            memory.Since = enemies.Any(e => e.Age < 2) ? memory.Since + 1 : 0;
            var leaders = new HashSet<int>(groups.Select(g => g.Leader.Id));
            // Only so many groups (Settings.Parties) leave for an enemy out of sight, the nearest first, and the next one when nobody of these is left.
            foreach (int id in memory.Party.Keys.Where(id => !alive.Contains(id)).ToList()) memory.Party.Remove(id);
            bool Left(Group g) => g.Members.Count(u => memory.Party.ContainsKey(u.Id)) * 2 >= g.Members.Count;
            int fighting = groups.Count(g => !Left(g) && Nearest(g, enemies.Where(e => e.Age < 2)) <= NEAR); // they have come upon him by themselves
            var rallies = Rallies(units, enemies, round, fighting >= s.Parties, memory, land, s);
            foreach (var g in groups.OrderBy(g => !Left(g))
                .ThenBy(g => memory.Last.Select(l => g.Members.Min(u => u.At.To(l.At))).DefaultIfEmpty(0).Min()).ThenBy(g => g.Number))
            {
                bool shotAt = g.Members.Any(u => u.Pinned || memory.Health.TryGetValue(u.Id, out float before) && u.Health < before);
                int Ours(Memory.Held h) => h.Members.Count(m => g.Members.Any(u => u.Id == m));
                memory.ByLeader.TryGetValue(g.Leader.Id, out var held);
                // The leader they had is dead: this turn they only hold or fall back.
                bool leaderless = held == null && memory.ByLeader.Any(h => !alive.Contains(h.Key) && Ours(h.Value) * 2 >= g.Members.Count);
                // A higher one has joined, or the old leader follows now: the plan goes on.
                if (held == null && !leaderless)
                    held = memory.ByLeader.Where(h => alive.Contains(h.Key) && !leaders.Contains(h.Key) && Ours(h.Value) * 2 >= Math.Max(g.Members.Count, h.Value.Members.Count)).OrderByDescending(h => Ours(h.Value)).ThenBy(h => h.Key).Select(h => h.Value).FirstOrDefault();
                int lost = held == null ? 0 : held.Lost + held.Members.Count(m => !alive.Contains(m));
                bool rested = g.Members.Max(u => memory.Quiet.TryGetValue(u.Id, out int q) ? q : 0) >= s.HoldRounds;
                bool tired = g.Members.Count(u => memory.Tired.TryGetValue(u.Id, out int r) && round - r < REST) * 2 >= g.Members.Count;
                // Only civilians near them: the game hunts them by itself, whatever is known at the other end of the map.
                bool prey = Nearest(g, civilians) <= FAR && Nearest(g, enemies.Where(e => e.Age < 2)) > FAR;
                bool engaged = Nearest(g, enemies.Where(e => e.Age < 2)) <= NEAR; // then it is itself one of the two, and may go round them
                bool full = !shotAt && !Left(g) && !engaged && (memory.Party.Values.Distinct().Count() + fighting >= s.Parties || memory.Parties > 0 && round - memory.Sent < s.Apart); // who is under fire does not wait for the others
                var rally = prey || shotAt || Left(g) || g.Members.Any(u => memory.Quiet.TryGetValue(u.Id, out int waited) && waited > s.HoldRounds) ? null : rallies.FirstOrDefault(p => g.Members.Count(u => p.Units.Contains(u.Id)) * 2 > g.Members.Count);
                var d = rally != null ? Muster(g, rally, enemies, held, s) : prey ? new Decision { Group = g, Why = "only civilians about" } : Choose(g, groups, units, enemies, round, held, ref lost, shotAt, leaderless, rested, tired, !full, memory, land, s, dice, decisions);
                if ((Leaves(d.Plan) || d.Plan != null && d.Plan != PlanKind.Muster && d.Plan != PlanKind.HoldQuiet && d.Plan != PlanKind.FallBack && Nearest(g, enemies.Where(e => e.Age < 2)) > NEAR) && !Left(g)) { int party = ++memory.Parties; memory.Sent = round; foreach (var u in g.Members) memory.Party[u.Id] = party; }
                d.Nearest = Nearest(g, enemies.Where(e => e.Age < 2));
                if (rally == null) d.Path = Refuge(g.Members, memory);
                d.Outgunned = (s.Careful || s.Active.Contains(PlanKind.Muster)) && enemies.Count(e => e.Age < 2 && Far(g, e) <= NEAR) * 2 >= g.Members.Count * 3;
                d.Careful = s.Careful;
                d.Advance = d.Plan != null && d.Plan != PlanKind.Muster && d.Nearest <= FAR && (round > s.OpeningRounds || shotAt || Searching(g) || g.Members.Any(u => memory.Strikes.Contains(u.Id)));
                if (held?.Plan == PlanKind.GatherAndRush && !held.Going && (d.Plan != PlanKind.GatherAndRush || d.Rounds == 1)) foreach (var u in g.Members) memory.Tired[u.Id] = round;
                bool goesOn = d.Plan != null && d.Rounds > 1;
                if (goesOn) goingOn.Add(held);
                if (held?.Plan != null && !goesOn)
                {
                    Judge(memory, held);
                    if (held.Plan == PlanKind.BaitAndAmbush || held.Plan == PlanKind.StrikeRear) foreach (int m in held.Members) memory.Rest[(m, held.Plan.Value)] = round;
                }
                bool shown = goesOn && held.Shown;
                if (!shown && d.Plan != null && d.Plan != PlanKind.HoldQuiet && d.Plan != PlanKind.Muster && d.Plan != PlanKind.Search && g.Members.Any(u => u.Seen)) { shown = true; memory.Shown[d.Plan.Value] = (memory.Shown.TryGetValue(d.Plan.Value, out int times) ? times : 0) + 1; }
                decisions.Add(d);
                next[g.Leader.Id] = new Memory.Held
                {
                    Plan = d.Plan, Rounds = d.Rounds, Size = d.Rounds > 1 ? held.Size : g.Members.Count, Members = g.Members.Select(u => u.Id).ToList(), Target = d.Target, Lost = lost,
                    Going = d.Going, Went = !d.Going ? 0 : d.Rounds > 1 && held.Going ? held.Went + 1 : 1, Flankers = d.Orders.Where(o => o.Role == Role.Flanker || o.Role == Role.Bait).Select(o => o.Unit.Id).ToList(),
                };
                var mine = next[g.Leader.Id];
                mine.Way = d.Way; mine.Goal = d.Goal; mine.Side = d.Side; mine.Anchor = d.Anchor; mine.Middle = Middle(g.Members.Select(u => u.At)); mine.Last = d; mine.Vain = goesOn ? held.Vain : 0; mine.Shown = shown; mine.Dead = goesOn ? held.Dead : 0; mine.Kills = goesOn ? held.Kills : 0;
                if (d.Goal != null) mine.Angle = Round(g, d.Anchor.Value, d.Goal.Value);
                foreach (var u in g.Members)
                    if (d.Plan == PlanKind.Muster) Waits(memory, u); // to gather is waiting too, and it ends
                    else if (d.Plan == PlanKind.HoldQuiet) memory.Quiet[u.Id] = shotAt ? 1 : (memory.Quiet.TryGetValue(u.Id, out int q) ? q : 0) + 1; // hit: they stay hidden for a full wait again, else they come out every other round
                    else if (d.Plan == PlanKind.BaitAndAmbush) memory.Quiet[u.Id] = Math.Min(s.HoldRounds, (memory.Quiet.TryGetValue(u.Id, out int q2) ? q2 : 0) + 1); // to lie in wait is waiting too
                    else if (d.Plan != null && d.Plan != PlanKind.Search || d.Plan == null && full && !prey) Goes(memory, u, round, s); // two groups are out there: the others patrol and wait by turns
            }
            foreach (var u in units.Where(u => u.Bound == null && s.IsHunter(u)))
                if (Hunt(u, enemies, round, memory, s) is Decision hunt) { hunt.Group.Number = groups.Count + 1 + decisions.Count(d => d.Group.Number > groups.Count); decisions.Add(hunt); }
            decisions.AddRange(Lone(units, enemies, round, decisions, rallies, memory, s));
            foreach (var h in memory.ByLeader.Values) if (h.Plan != null && !goingOn.Contains(h)) Judge(memory, h); // also whose group is gone
            memory.ByLeader.Clear();
            foreach (var h in next) memory.ByLeader[h.Key] = h.Value;
            memory.Health.Clear(); memory.Stood.Clear();
            foreach (var u in units) { memory.Health[u.Id] = u.Health; memory.Stood[u.Id] = u.At; }
            memory.Men.Clear(); memory.Fallen.Clear();
            foreach (var e in enemies) memory.Men[e.Id] = e.At;
            return decisions.OrderBy(d => d.Group.Number).ToList();
        }

        // Once the shooting has begun, whoever is not in it goes to one place out of our sight instead of walking in alone. They stay hidden until enough of them can shoot in the
        // same turn, strike together, and go back there. Empty = that plan is not released, or nobody is left to gather.
        private static List<Memory.Rally> Rallies(List<Unit> units, List<Enemy> enemies, int round, bool full, Memory memory, Land land, Settings s)
        {
            memory.Strikes.Clear();
            if (land == null || !s.Active.Contains(PlanKind.Muster)) return new List<Memory.Rally>();
            var alive = new HashSet<int>(units.Select(u => u.Id));
            memory.Alarm |= enemies.Any(e => e.Age < 2) || units.Any(u => u.Hit) || memory.ByLeader.Values.Any(h => h.Members.Any(m => !alive.Contains(m)));
            if (!memory.Alarm) return new List<Memory.Rally>();
            var men = enemies.Where(e => e.Age < 2).Select(e => e.At).ToList(); if (men.Count == 0) men = memory.Last.Select(l => l.At).ToList();
            bool Safe(Tile t, float least) => Rules.Nearest(men, t) > least && !men.Any(m => m.To(t) <= Rules.SIGHT && land.Line(m, t));
            bool May(Unit u) => u.Bound == null && !u.Searching && !u.Pinned && !u.Hit && !u.Seen && !u.Melee && u.Armed && !s.IsAlone(u) && !s.IsHunter(u) && Rules.Nearest(men, u.At) > Rules.SELF && Weight(u, PlanKind.Muster, s) > 0
                && !(memory.Quiet.TryGetValue(u.Id, out int waited) && waited > s.HoldRounds) && !(memory.Gathered.TryGetValue(u.Id, out int done) && round - done < AGAIN);
            var free = units.Where(May).OrderBy(u => u.Id).ToList();
            var ways = free.Count == 0 ? null : Ways(free, enemies.Where(e => e.Age < 2).ToList(), land);
            // Two groups at a time, as with every other plan: the next ones strike when there is room.
            bool Able(Unit u) => ways != null && (!full || Rules.Nearest(men, u.At) <= NEAR) && ways.TryGetValue(u.At, out int way) && way <= (int)u.TimeUnitsMax - CROUCH - SHOT;
            memory.Rallies.RemoveAll(p => !Safe(p.At, HAND)); // found: the next one is farther back
            foreach (var p in memory.Rallies.ToList())
            {
                p.Units.IntersectWith(free.Select(u => u.Id));
                foreach (var u in free) if (!memory.Rallies.Any(o => o.Units.Contains(u.Id)) && p.Path.ContainsKey(u.At)) p.Units.Add(u.Id);
            }
            var left = free.Where(u => !memory.Rallies.Any(p => p.Units.Contains(u.Id))).ToList();
            while (left.Count > 1 && memory.Rallies.Count < 3)
            {
                // Where one of them stands already, out of our sight, with most of them near.
                float Worth(Unit at) => left.Where(u => u.At.Floor == at.At.Floor).Sum(u => Math.Max(0, 28 - u.At.To(at.At))) - Math.Abs(Math.Min(Rules.Nearest(men, at.At), 60) - 22);
                var place = left.Where(u => Safe(u.At, NEAR + 1)).OrderByDescending(Worth).ThenBy(u => u.Id).FirstOrDefault(); if (place == null) break;
                var p = new Memory.Rally { At = place.At, Path = land.Costs(new[] { place.At }, TREK) };
                p.Units.UnionWith(left.Where(u => p.Path.ContainsKey(u.At)).Select(u => u.Id)); left.RemoveAll(u => p.Units.Contains(u.Id)); left.Remove(place);
                if (p.Units.Count > 1) memory.Rallies.Add(p);
            }
            foreach (var p in memory.Rallies)
            {
                var able = free.Where(u => p.Units.Contains(u.Id) && Able(u)).ToList(); int need = Math.Min(STRIKE, Math.Max(2, (p.Units.Count + 1) / 2));
                if (able.Count < need) continue; // who has waited too long is not asked any more (May), and his group makes its own plan
                foreach (var u in able) { memory.Gathered[u.Id] = round; p.Units.Remove(u.Id); memory.Strikes.Add(u.Id); }
            }
            return memory.Rallies.Where(p => p.Units.Count > 0).ToList();
        }

        // Time units from every tile to the nearest one from which one of the nearest men can be shot at.
        private static Dictionary<Tile, int> Ways(List<Unit> free, List<Enemy> enemies, Land land)
        {
            int limit = (int)free.Max(u => u.TimeUnitsMax) - CROUCH - SHOT, r = (int)Rules.SIGHT; var from = new HashSet<Tile>(); if (limit < 0) return null;
            foreach (var e in enemies.OrderBy(e => free.Min(u => u.At.To(e.At))).ThenBy(e => e.Id).Take(AIMS))
                for (int y = e.At.Y - r; y <= e.At.Y + r; y++) for (int x = e.At.X - r; x <= e.At.X + r; x++)
                {
                    var t = new Tile(x, y, e.At.Floor); // only ground somebody could reach in this turn, else thousands of lines for nothing
                    if (!from.Contains(t) && land.Has(t) && t.To(e.At) <= r && free.Any(u => Land.Straight(u.At, t) * Land.STRAIGHT <= limit) && land.Line(e.At, t) && land.Stands(t)) from.Add(t);
                }
            return from.Count == 0 ? null : land.Costs(from, limit);
        }

        private static float Weight(Unit u, PlanKind plan, Settings s) => (s.Weights.TryGetValue(plan, out float w) ? w : 1) * s.Likes(u, plan);

        // Who has shot falls back to the others, not into the next corner.
        private static Dictionary<Tile, int> Refuge(List<Unit> who, Memory memory) => memory.Rallies.Select(p => p.Path).Where(p => who.All(u => p.ContainsKey(u.At))).OrderBy(p => who.Min(u => p[u.At])).FirstOrDefault();

        // Whoever has waited as long as he may does something else for a while before he waits for the others again.
        private static void Goes(Memory memory, Unit u, int round, Settings s) { if (memory.Quiet.TryGetValue(u.Id, out int q) && q > s.HoldRounds) memory.Gathered[u.Id] = round + REST - AGAIN; memory.Quiet.Remove(u.Id); }

        private static void Waits(Memory memory, Unit u) => memory.Quiet[u.Id] = (memory.Quiet.TryGetValue(u.Id, out int q) ? q : 0) + 1;

        private static Decision Muster(Group g, Memory.Rally p, List<Enemy> enemies, Memory.Held held, Settings s)
        {
            var d = new Decision { Group = g, Plan = PlanKind.Muster, Why = "gathers", Weight = 1, Fitting = 1, Anchor = p.At, Path = p.Path, Base = p.At, Rounds = held?.Plan == PlanKind.Muster ? held.Rounds + 1 : 1 };
            d.Men = enemies.Where(e => e.Age < 2 && !e.Harmless).Select(e => e.At).ToList(); d.Nearest = Nearest(g, enemies.Where(e => e.Age < 2)); d.Targets = Rules.Targets(g, enemies);
            d.Orders = g.Members.Select((u, i) => new Order { Unit = u, Role = Role.Joiner, Turn = i + 1 }).ToList();
            return d;
        }

        // Who is in no group: he goes to the others, or shoots and then goes to them.
        private static List<Decision> Lone(List<Unit> units, List<Enemy> enemies, int round, List<Decision> decisions, List<Memory.Rally> rallies, Memory memory, Settings s)
        {
            var own = new List<Decision>(); var grouped = new HashSet<int>(decisions.SelectMany(d => d.Group.Members).Select(u => u.Id)); int number = decisions.Select(d => d.Group.Number).DefaultIfEmpty(0).Max();
            if (rallies.Count == 0) return own;
            foreach (var u in units.Where(u => u.Bound == null && !u.Searching && !u.Pinned && !grouped.Contains(u.Id) && !s.IsAlone(u) && !s.IsHunter(u) && Weight(u, PlanKind.Muster, s) > 0))
            {
                var g = new Group { Leader = u, Members = new List<Unit> { u }, Number = ++number }; var p = rallies.FirstOrDefault(r => r.Units.Contains(u.Id));
                if (p != null) { own.Add(Muster(g, p, enemies, null, s)); Waits(memory, u); continue; }
                Goes(memory, u, round, s);
                var path = Refuge(g.Members, memory); if (path == null || u.Melee || !u.Armed || Nearest(g, enemies.Where(e => e.Age < 2)) > NEAR) { number--; continue; }
                var d = Muster(g, rallies[0], enemies, null, s); d.Plan = PlanKind.Poke; d.Why = "alone"; d.Path = path; d.Orders[0].Role = Role.Shooter;
                if (enemies.OrderBy(e => e.At.To(u.At)).ThenBy(e => e.Id).FirstOrDefault() is Enemy near) { d.Anchor = near.At; d.Target = near.Id; }
                own.Add(d);
            }
            return own;
        }

        // He runs at the nearest machine they know of and leaves the men alone; without one he waits out of sight for a while. Null = the game alone.
        private static Decision Hunt(Unit u, List<Enemy> enemies, int round, Memory memory, Settings s)
        {
            var d = new Decision { Group = new Group { Leader = u, Members = new List<Unit> { u } }, Base = u.At, Rounds = 1, Weight = 1, Fitting = 1 };
            d.Nearest = Nearest(d.Group, enemies.Where(e => e.Age < 2));
            var machines = enemies.Where(e => e.Machine && e.Age < 2 && e.At.To(u.At) <= FAR).OrderBy(e => e.At.To(u.At)).ThenBy(e => e.Id).ToList();
            bool early = round <= s.OpeningRounds && !u.Searching && !u.Pinned && !(memory.Health.TryGetValue(u.Id, out float had) && u.Health < had);
            if (machines.Count > 0 && !early && s.Active.Contains(PlanKind.GatherAndRush))
            {
                memory.Quiet.Remove(u.Id);
                d.Plan = PlanKind.GatherAndRush; d.Why = "a machine"; d.Going = d.Advance = true; d.Anchor = machines[0].At; d.Target = machines[0].Id; d.Targets = machines;
            }
            else
            {
                int waited = memory.Quiet.TryGetValue(u.Id, out int q) ? q : 0;
                if (u.Searching || waited >= s.HoldRounds || !s.Active.Contains(PlanKind.HoldQuiet)) return null;
                memory.Quiet[u.Id] = waited + 1;
                d.Plan = PlanKind.HoldQuiet; d.Rounds = waited + 1; d.Why = "no machine known";
                d.Anchor = enemies.OrderBy(e => e.At.To(u.At)).ThenBy(e => e.Id).Select(e => (Tile?)e.At).FirstOrDefault();
            }
            d.Orders.Add(new Order { Unit = u, Turn = 1, Role = u.Pinned || d.Plan == PlanKind.HoldQuiet ? Role.Watcher : Role.Rusher });
            return d;
        }

        // Who fell near a group, on either side, counts for its plan.
        private static void Learn(Memory memory, HashSet<int> alive, List<Enemy> enemies)
        {
            foreach (var h in memory.ByLeader.Values)
            {
                if (h.Plan == null) continue;
                h.Dead += h.Members.Count(m => !alive.Contains(m));
                h.Kills += memory.Fallen.Count(f => memory.Men.TryGetValue(f, out var at) && at.To(h.Middle) <= NEAR);
            }
        }

        private static void Judge(Memory memory, Memory.Held h)
        {
            if (h.Judged) return;
            h.Judged = true;
            if (h.Dead * 2 >= h.Size && h.Kills == 0) memory.Worth[h.Plan.Value] = 1 / 3f;
            else if (h.Kills > 0 && h.Dead * 2 < h.Size) memory.Worth[h.Plan.Value] = 1.5f;
        }

        // What the draw remembers of this mission: what they have often shown surprises nobody; what has worked they do again, but not at once.
        internal static float Learned(Memory memory, PlanKind plan, PlanKind? before)
        {
            float x = memory.Shown.TryGetValue(plan, out int n) ? (float)Math.Pow(0.75, Math.Min(4, n)) : 1;
            return x * (!memory.Worth.TryGetValue(plan, out float w) || w > 1 && plan == before ? 1 : w);
        }

        // How far a group still is from the back of them, in degrees.
        private static float Round(Group g, Tile them, Tile goal) => g.Members.Average(u => Bias.Angle(them, goal, u.At));

        private static bool Leaves(PlanKind? p) => p == PlanKind.Search || p == PlanKind.StrikeRear;

        private static bool Searching(Group g) => g.Members.Any(u => u.Searching);

        private static float Nearest(Group g, IEnumerable<Enemy> enemies) => enemies.Select(e => Far(g, e)).DefaultIfEmpty(float.MaxValue).Min();

        private static float Far(Group g, Enemy e) => g.Members.Min(u => u.At.To(e.At));

        private static void Remember(Memory memory, List<Unit> units, List<Enemy> enemies, int round)
        {
            if (enemies.Count > 0) memory.Last = enemies.Select(e => (e.At, round - e.Age)).ToList();
            // He is not there any more.
            memory.Last.RemoveAll(l => round - l.Round > SEARCH || round - l.Round >= 2 && units.Any(u => u.At.Floor == l.At.Floor && u.At.To(l.At) <= 5));
        }

        private static Decision Choose(Group g, List<Group> all, List<Unit> side, List<Enemy> enemies, int round, Memory.Held held, ref int lost, bool shotAt, bool leaderless, bool rested, bool tired, bool mayLeave, Memory memory, Land land, Settings s, Random dice, List<Decision> others)
        {
            var last = memory.Last;
            bool given = held?.Plan != null && GivenUp(g, enemies, held, lost, s);
            // The bait of last turn has no place any more where he could show himself.
            var lure = held?.Plan == PlanKind.BaitAndAmbush && !given ? Lure(g.Members.Where(u => held.Flankers.Contains(u.Id)), enemies, land, s) : default;
            if (held?.Plan == PlanKind.BaitAndAmbush && !given && lure.Stage == null && !Comes(enemies, held)) given = true;
            // Nobody has got beside him in two rounds, or there is no way for those who go: over, and no second try soon.
            WayRound? round_ = null; bool stuck = false;
            // As he looked then: by now he may have turned to the one who shot him from there.
            if (held?.Plan == PlanKind.PinAndFlank && held.Last != null) held.Vain = g.Members.Any(u => held.Flankers.Contains(u.Id) && Rules.Beside(held.Last, u.At)) ? 0 : held.Vain + 1;
            if (held?.Plan == PlanKind.PinAndFlank && !given && land != null)
            {
                round_ = Round(g, enemies, held, land, s);
                stuck = held.Vain >= Rules.ROUNDS || round_ == null && held.Vain > 0;
                if (stuck) { given = true; round_ = null; foreach (var u in g.Members) memory.Rest[(u.Id, PlanKind.PinAndFlank)] = round; }
            }
            if (given && held.Plan == PlanKind.FallBack) { lost = 0; held = null; given = false; } // over and forgotten
            if (given && held.Plan == PlanKind.GatherAndRush && !held.Going) tired = true;
            float next = Nearest(g, enemies.Where(e => e.Age < 2));
            bool home = g.Members.Count(u => u.Home) * 2 >= g.Members.Count;
            bool closer = memory.Since > 2 && !home && next > FAR && next < float.MaxValue && !leaderless && !Searching(g) && s.Active.Contains(PlanKind.HoldQuiet);
            var fits = Fitting(g, enemies, round, given ? null : held, lost, shotAt, leaderless, rested, tired, last.Count > 0, s, mayLeave || Searching(g) ? FAR : NEAR);
            // The others fight, or somebody has been heard: who is too far off comes now, and does not wait until it is his turn. In the first round everybody gets ready.
            bool help = s.Help && mayLeave && round > s.OpeningRounds && !home && !leaderless && !Searching(g) && next > FAR && last.Count > 0 && !(memory.Since == 0 && enemies.Count == 0 && last.All(l => round - l.Round > 3));
            if (help) { closer = false; fits.Remove(PlanKind.HoldQuiet); fits[PlanKind.Search] = "comes to help"; }
            if (s.Help && home && !shotAt && !Searching(g) && next > FAR) { fits.Remove(PlanKind.Search); fits.Remove(PlanKind.StrikeRear); } // the crew stays with its ship
            bool strike = g.Members.Count(u => memory.Strikes.Contains(u.Id)) * 2 >= g.Members.Count && (fits.ContainsKey(PlanKind.Poke) || fits.ContainsKey(PlanKind.PinAndFlank));
            if (strike) foreach (var p in new[] { PlanKind.HoldQuiet, PlanKind.FallBack, PlanKind.Search }) fits.Remove(p); // now or never
            if (closer && !fits.ContainsKey(PlanKind.HoldQuiet) && !(mayLeave && fits.ContainsKey(PlanKind.Search) && s.Active.Contains(PlanKind.Search))) fits[PlanKind.HoldQuiet] = "nobody comes"; // to come nearer is no waiting
            foreach (var p in new[] { PlanKind.BaitAndAmbush, PlanKind.StrikeRear, PlanKind.PinAndFlank }) // no second one soon after
                if ((given || held?.Plan != p) && g.Members.Count(u => memory.Rest.TryGetValue((u.Id, p), out int r) && round - r < REST) * 2 >= g.Members.Count) fits.Remove(p);
            if (given && (held.Plan == PlanKind.BaitAndAmbush || held.Plan == PlanKind.StrikeRear)) fits.Remove(held.Plan.Value);
            if (given && held.Plan == PlanKind.StrikeRear && last.Count > 0 && !Searching(g)) fits[PlanKind.Search] = "behind them"; // they close in on where they were
            if (g.Members.Max(u => memory.Quiet.TryGetValue(u.Id, out int q) ? q : 0) > s.HoldRounds) fits.Remove(PlanKind.BaitAndAmbush); // they have waited for the others: no more waiting
            if (!mayLeave) { fits.Remove(PlanKind.Search); fits.Remove(PlanKind.StrikeRear); }
            // Under fire and nothing to do about it: out of sight, however long they have waited already.
            bool cover = shotAt && !Searching(g) && s.Active.Contains(PlanKind.HoldQuiet) && !fits.Keys.Any(p => !Leaves(p) && s.Active.Contains(p) && Weight(g, p, s) > 0); // a way round may turn out not to exist
            if (cover) fits[PlanKind.HoldQuiet] = "under fire";
            var d = new Decision { Group = g, Fitting = fits.Count };
            var weights = fits.Where(f => s.Active.Contains(f.Key)).ToDictionary(f => f.Key, f => Weight(g, f.Key, s) * Learned(memory, f.Key, held?.Plan)).Where(w => w.Value > 0).ToDictionary(w => w.Key, w => w.Value);
            // Another group has them under fire already: this one goes round them, and does not wait.
            if (s.Together && !shotAt && others.Any(o => (o.Plan == PlanKind.Poke || o.Plan == PlanKind.PinAndFlank) && o.Anchor is Tile there && enemies.Any(e => e.At.To(there) <= TOGETHER && Far(g, e) <= FAR)))
            {
                foreach (var p in new[] { PlanKind.PinAndFlank, PlanKind.StrikeRear, PlanKind.GatherAndRush }) if (weights.ContainsKey(p)) weights[p] *= 2;
                if (weights.Keys.Any(p => p != PlanKind.HoldQuiet)) weights.Remove(PlanKind.HoldQuiet);
            }
            // Nobody to be seen: some groups wait, the others patrol as in the game. Else nobody would ever come.
            float patrol = !closer && !leaderless && !(round <= 1 && g.Members.All(u => u.Settled) && weights.ContainsKey(PlanKind.HoldQuiet)) && !(shotAt && fits.ContainsKey(PlanKind.HoldQuiet)) && !weights.ContainsKey(PlanKind.Search) && Nearest(g, enemies.Where(e => e.Age < 2)) > (mayLeave || Searching(g) ? FAR : NEAR) ? s.Patrol : 0, sum = weights.Values.Sum() + patrol;
            d.Fitting = weights.Count;
            if (given && held.Plan == PlanKind.StrikeRear && land != null && weights.ContainsKey(PlanKind.PinAndFlank) && (round_ = Round(g, enemies, null, land, s)) == null) { sum -= weights[PlanKind.PinAndFlank]; weights.Remove(PlanKind.PinAndFlank); }
            if (weights.Count == 0 || sum <= 0) { d.Why = rested ? "waited long enough, patrols" : "no plan fits"; return d; }
            // Heavy losses are thought about once: they run, or draw what they do instead and stand.
            bool shaken = weights.ContainsKey(PlanKind.FallBack) && held?.Plan != null && held.Plan != PlanKind.FallBack && !leaderless;
            bool kept = held?.Plan != null && weights.ContainsKey(held.Plan.Value) && !given && !shaken;
            if (shaken) lost = 0;
            if (kept)
            {
                d.Plan = held.Plan; d.Rounds = held.Rounds + 1; d.Why = "kept"; d.Way = held.Way; d.Goal = held.Goal; d.Side = held.Side; d.Bait = lure.Bait; d.Stage = lure.Stage;
            }
            else if (given && !shaken && Instead(g, held, weights) is PlanKind instead)
            {
                d.Plan = instead; d.Rounds = 1; d.Why = Ended(g, enemies, held);
            }
            else if (!shaken && held?.Plan == PlanKind.PinAndFlank && (given ? stuck || FlankFailed(g, held) : !fits.ContainsKey(PlanKind.PinAndFlank)) && weights.ContainsKey(PlanKind.Poke))
            {
                d.Plan = PlanKind.Poke; d.Rounds = 1; d.Why = stuck ? "no way round him" : given ? "the flank failed" : "the pinner has no shot";
            }
            else
            {
                while (true)
                {
                    if (sum <= 0) { d.Plan = null; d.Why = "no plan fits"; return d; }
                    double throw_ = dice.NextDouble() * sum - patrol;
                    if (throw_ < 0) { d.Plan = null; d.Why = "patrols"; return d; }
                    foreach (var w in weights.OrderBy(w => w.Key)) { d.Plan = w.Key; if ((throw_ -= w.Value) < 0) break; }
                    // Only now it is worth looking for a corner or for a way behind them.
                    if (d.Plan == PlanKind.BaitAndAmbush && (d.Way = Corner(g, enemies, land)) != null)
                    {
                        (d.Bait, d.Stage) = Lure(Baits(g, d.Way, s), enemies, land, s);
                        if (d.Stage == null) d.Way = null; // an ambush without a bait is only waiting
                    }
                    if (d.Plan == PlanKind.StrikeRear) { d.Goal = Rear(g, side, enemies, last, land); if (d.Goal != null) { var us = Middle(g.Members.Select(u => u.At)); d.Side = Bias.SideOf(Them(enemies, last, us), d.Goal.Value, us); } }
                    if (d.Plan == PlanKind.PinAndFlank && land != null) round_ = Round(g, enemies, null, land, s);
                    if (d.Plan == PlanKind.BaitAndAmbush && d.Way == null || d.Plan == PlanKind.StrikeRear && d.Goal == null || d.Plan == PlanKind.PinAndFlank && land != null && round_ == null) { sum -= weights[d.Plan.Value]; weights.Remove(d.Plan.Value); if (weights.Count == 0) sum = patrol; continue; }
                    break;
                }
                d.Rounds = 1; d.Why = fits[d.Plan.Value];
            }
            d.Weight = weights[d.Plan.Value] / sum;
            d.AtHome = home && d.Plan == PlanKind.HoldQuiet;
            d.Closer = closer && d.Plan == PlanKind.HoldQuiet;
            if (d.Plan == PlanKind.PinAndFlank) d.Round = round_;
            Assign(d, all, side, enemies, kept ? held : null, last, s);
            // Whoever runs away and has no way that leads farther from all of them stays.
            foreach (var o in d.Orders) if (o.Role == Role.Runner) o.Flees = land == null || WayOut(o.Unit, d.Men, land, memory);
            return d;
        }

        // Whom they can get round, and who goes: who can be there in this turn with time units left for a shot, or in two when he has nobody in line now. To walk past a
        // good shot for a whole turn does not pay, because a man turns to whoever shoots at him. Only who can be there counts: in the log of 2026-12-23
        // most flankers had men in a plane before them, or no time units, and stood in front of them for the whole plan.
        private static WayRound? Round(Group g, List<Enemy> enemies, Memory.Held held, Land land, Settings s)
        {
            var middle = Middle(g.Members.Select(u => u.At));
            var men = enemies.Where(e => e.Age < 2).OrderBy(e => held != null && e.Id == held.Target ? 0 : 1).ThenBy(e => e.At.To(middle)).ThenBy(e => e.Id).ToList();
            var pairs = g.Members.Count == 2 ? Pairs(g, enemies, held, s).ToList() : null;
            var able = held != null ? g.Members.Where(u => held.Flankers.Contains(u.Id) && !u.Pinned).ToList() : Flankers(g, s).ToList();
            if (pairs != null) men = pairs.Select(p => p.Man).Distinct().ToList();
            foreach (var man in men.Take(MEN))
            {
                bool many = s.Active.Contains(PlanKind.Muster) && enemies.Count(e => e.Age < 2 && Planner.Far(g, e) <= NEAR) * 2 >= g.Members.Count * 3; // against so many a second turn on the way is his last
                int Far(Unit u) => (int)((many || u.At.To(man.At) <= Rules.SIGHT && land.Line(man.At, u.At) ? 0.55f : 1.5f) * u.TimeUnitsMax) - CROUCH;
                var who = able.Where(u => u.At.Floor == man.At.Floor && u.TimeUnits * 2 >= u.TimeUnitsMax && (pairs == null || pairs.Any(p => p.Man == man && p.Flanker == u))).ToList();
                // Who could not be there even over open ground is left out: the search would run to its end for him.
                who.RemoveAll(u => (Land.Straight(u.At, man.At) - (int)Rules.SIGHT) * Land.STRAIGHT > Far(u));
                if (who.Count == 0) continue;
                var stay = g.Members.Except(held != null ? able : who.Take(1).ToList()).Select(u => u.At).DefaultIfEmpty(middle);
                var left = Beside(man, Middle(stay), who, enemies.Where(e => e.Age < 2).Select(e => e.At).ToList(), who.Max(Far), land, Far);
                who = who.Where(u => left.TryGetValue(u.At, out int x) && x <= Far(u)).ToList();
                if (held == null) who = who.OrderByDescending(u => s.Likes(u, PlanKind.StrikeRear)).ThenBy(u => left[u.At]).ThenBy(u => u.Id).Take(g.Members.Count > 4 ? 2 : 1).ToList();
                if (who.Count > 0) return new WayRound { Man = man, Who = who, Left = left };
            }
            return null;
        }
        private const int MEN = 3; // so many of them are looked at

        internal static Dictionary<Tile, int> Beside(Enemy man, Tile pinners, List<Unit> who, List<Tile> men, int limit, Land land, Func<Unit, int> far_ = null)
        {
            var at = man.At; var f = man.Front?.Invoke();
            Tile looks = f is (float X, float Y) v ? new Tile(at.X + (int)Math.Round(100 * v.X), at.Y + (int)Math.Round(100 * v.Y), at.Floor) : pinners;
            int r = (int)Rules.SIGHT; var places = new List<Tile>();
            for (int y = at.Y - r; y <= at.Y + r; y++)
                for (int x = at.X - r; x <= at.X + r; x++)
                {
                    var t = new Tile(x, y, at.Floor);
                    float far = t.To(at);
                    if (far <= Rules.SELF || far > r || !land.Has(t) || Bias.Angle(at, looks, t) < Rules.SIDE || Rules.Nearest(men, t) <= Rules.SELF || !land.Stands(t) || !land.Line(at, t)) continue;
                    places.Add(t);
                }
            int open = who.Count; var goers = who.Select(u => (u.At, Has: far_?.Invoke(u) ?? limit)).ToArray();
            // Only ground from which one of them could still be there in time.
            bool Pays(Tile t, int cost) { foreach (var (from, has) in goers) if (cost + Land.STRAIGHT * Land.Straight(from, t) <= has) return true; return false; }
            return places.Count == 0 ? new Dictionary<Tile, int>() : land.Costs(places, limit, t => who.Any(u => u.At.Equals(t)) && --open <= 0, Pays);
        }

        // The search ends at the first such tile, mostly three steps away. Only who has none looks at all he could reach, and there are limits to that.
        private static bool WayOut(Unit u, List<Tile> men, Land land, Memory memory)
        {
            if (memory.Looked >= LOOKS) return true; // not known: he runs if he can; he never goes nearer either way
            bool found = false; float far = Rules.Nearest(men, u.At) + Rules.AWAY;
            land.Costs(new[] { u.At }, Math.Min(WAY, (int)u.TimeUnitsMax - CROUCH), t => { memory.Looked++; return found = t.To(u.At) >= Rules.AWAY && Rules.Nearest(men, t) >= far && !Rules.Nearer(men, u.At, t); });
            return found;
        }

        private static Enemy Nearest(IEnumerable<Enemy> enemies, Tile to) => enemies.OrderBy(e => e.At.To(to)).ThenBy(e => e.Id).FirstOrDefault();

        private static Tile Home(IEnumerable<Unit> group) { var units = group.ToList(); var middle = Middle(units.Select(u => u.At)); return units.OrderBy(u => u.At.To(middle)).ThenBy(u => u.Id).First().At; }

        internal static WayIn Corner(Group g, List<Enemy> enemies, Land land)
        {
            // Those who will lie in wait, not the one who has been seen.
            var home = Home(g.Members.Where(u => !u.Seen).DefaultIfEmpty(g.Leader));
            var man = Nearest(enemies.Where(e => e.Age < 2), home);
            return land == null || man == null ? null : land.Way(man.At, home);
        }

        private const int WAY = 45, LOOKS = 8000; // time units a way out may cost; tiles all runners of a turn may look at together
        internal const int CROUCH = 4;
        private const int CLOSE = 8, TRIES = 3; // tiles he keeps from every man; time units he needs at the end; so many of them are asked

        // The lowest rank, but one who can take a hit.
        private static IEnumerable<Unit> Baits(Group g, WayIn way, Settings s)
        {
            var middle = way?.Mouth ?? Middle(g.Members.Select(u => u.At));
            return g.Members.Where(u => CanBait(u, s)).OrderBy(u => !u.Seen).ThenBy(u => u == g.Leader).ThenByDescending(s.RankOf).ThenByDescending(u => u.Health / u.HealthMax).ThenBy(u => middle.To(u.At)).ThenBy(u => u.Id);
        }

        // The first of them who can step into somebody's view and be out of everybody's line again with the time units of one turn.
        internal static (Unit Bait, Stage Stage) Lure(IEnumerable<Unit> who, List<Enemy> enemies, Land land, Settings s)
        {
            if (land == null) return default;
            var men = enemies.Where(e => e.Age < 2 && !e.Harmless).ToList();
            var lines = new Dictionary<Tile, bool>();
            Func<Tile, bool> sees = t => men.Any(e => e.Sees != null && e.Sees(t)); // the question the game's points will ask him on his way back
            bool Exposed(Tile t) => lines.TryGetValue(t, out bool x) ? x : lines[t] = InView(t, men.Select(e => e.At), land) || sees(t);
            foreach (var u in who.Take(TRIES))
            {
                int all = (int)u.TimeUnitsMax - CROUCH;
                if (!men.Any(e => (e.At.To(u.At) - Rules.SIGHT) * 3 <= all)) continue;
                var there = land.Costs(new[] { u.At }, all * 2 / 3);
                var back = land.Costs(there.Keys.Where(t => !Exposed(t)), all / 2);
                var show = new HashSet<Tile>(there.Where(t => back.TryGetValue(t.Key, out int home) && home > 0 && t.Value + home <= all && men.All(e => e.At.To(t.Key) >= CLOSE)
                    && men.Count(e => e.At.To(t.Key) <= Rules.SIGHT && (e.Sees != null ? e.Sees(t.Key) : land.Line(e.At, t.Key))) is int by && by >= 1 && by <= 2).Select(t => t.Key));
                if (show.Count > 0) return (u, new Stage { Show = show, Back = back, Sees = sees });
            }
            return default;
        }

        private static bool InView(Tile t, IEnumerable<Tile> men, Land land) => men.Any(m => m.To(t) <= Rules.SIGHT && land.Line(m, t));

        // He has shown himself: where he is out of their line as the walls stand now, after the shots of the others.
        internal static void Turn(Stage stage, Tile at, float timeUnits, List<Tile> men, Land land) =>
            stage.Back = (stage.Reach = land.Costs(new[] { at }, Math.Max(0, (int)timeUnits - CROUCH)).Keys.ToList()).Where(t => !InView(t, men, land) && stage.Sees?.Invoke(t) != true).ToDictionary(t => t, _ => 0);

        // The men who stand together nearest to a place; without a sighting of these rounds the last ones there were.
        private static Tile Them(List<Enemy> enemies, List<(Tile At, int Round)> last, Tile to)
        {
            var men = (enemies.Count > 0 ? enemies.Select(e => e.At) : last.Select(l => l.At)).ToList();
            var first = men.OrderBy(m => m.To(to)).ThenBy(m => m.X).ThenBy(m => m.Y).First();
            return Middle(men.Where(m => m.To(first) <= 10));
        }

        private static Tile? Rear(Group g, List<Unit> side, List<Enemy> enemies, List<(Tile At, int Round)> last, Land land)
        {
            if (land == null) return null;
            var us = Middle(g.Members.Select(u => u.At)); var them = Them(enemies, last, us);
            var others = side.Where(u => !g.Members.Contains(u) && u.At.To(them) <= FAR).Select(u => u.At).ToList();
            return land.Behind(them, us, others.Count == 0 ? (Tile?)null : Middle(others));
        }

        // A bait nobody takes: they poke. A strike that has arrived, was seen or finds no way: they attack from where they are.
        private static PlanKind? Instead(Group g, Memory.Held held, Dictionary<PlanKind, float> weights)
        {
            bool seen = g.Members.Any(u => u.Seen && (held.Plan != PlanKind.BaitAndAmbush || !held.Flankers.Contains(u.Id)));
            var then = held.Plan == PlanKind.BaitAndAmbush && !seen ? new[] { PlanKind.Poke }
                : held.Plan != PlanKind.StrikeRear ? new PlanKind[0]
                : g.Members.Count(u => u.Melee) * 2 >= g.Members.Count ? new[] { PlanKind.GatherAndRush, PlanKind.Search } : new[] { PlanKind.PinAndFlank, PlanKind.Poke, PlanKind.GatherAndRush, PlanKind.Search };
            foreach (var p in then) if (weights.ContainsKey(p)) return p;
            return null;
        }

        private static string Ended(Group g, List<Enemy> enemies, Memory.Held held) =>
            held.Plan == PlanKind.BaitAndAmbush ? BaitLost(g, held) ? "the bait is hurt" : held.Rounds >= 2 ? "nobody came" : "no place to show himself" : g.Members.Any(u => u.Seen) ? "seen on the way" : Arrived(g, held) ? "behind them" : "no way round";

        private static bool BaitLost(Group g, Memory.Held held) => !g.Members.Any(u => held.Flankers.Contains(u.Id) && !u.Pinned && u.Health >= 0.5f * u.HealthMax);

        // Somebody is about to walk in.
        private static bool Comes(List<Enemy> enemies, Memory.Held held) => held.Way != null && enemies.Any(e => e.Age < 2 && e.At.To(held.Way.Mouth) <= 6 && e.At.To(held.Way.From) >= 2); // who stood there from the start does not come

        private static bool Arrived(Group g, Memory.Held held) => held.Goal != null && Round(g, held.Anchor.Value, held.Goal.Value) <= Rules.BEHIND && Middle(g.Members.Select(u => u.At)).To(held.Anchor.Value) <= 18;

        internal static bool CanBait(Unit u, Settings s) => !u.Pinned && !s.IsFront(u) && u.Armed && !u.Melee && !u.Beacon && !s.IsShy(u) && u.Health >= 0.6f * u.HealthMax;

        internal static Decision Rehearse(PlanKind plan, List<Unit> units, List<Enemy> enemies, Settings s)
        {
            var d = new Decision { Group = new Group { Leader = units[0], Members = units }, Plan = plan, Rounds = 1, Advance = true };
            Assign(d, new List<Group> { d.Group }, units, enemies, null, enemies.Select(e => (e.At, 1)).ToList(), s);
            return d;
        }

        public static float Weight(Group g, PlanKind plan, Settings s) =>
            (s.Weights.TryGetValue(plan, out float w) ? w : 1) * g.Members.Average(u => s.Likes(u, plan));

        // Which plans are possible, and why. Whether there is a corner to hide behind or cover to shoot from is only known tile by tile: that belongs to the bias (step 2 on).
        public static Dictionary<PlanKind, string> Fitting(Group g, List<Enemy> enemies, int round, bool shotAt, bool leaderless, Settings s) =>
            Fitting(g, enemies, round, null, 0, shotAt, leaderless, false, false, false, s);

        private static Dictionary<PlanKind, string> Fitting(Group g, List<Enemy> enemies, int round, Memory.Held held, int lost, bool shotAt, bool leaderless, bool rested, bool tired, bool trail, Settings s, float far = FAR)
        {
            var fits = new Dictionary<PlanKind, string>();
            float nearest = Nearest(g, enemies);
            int against = enemies.Count(e => Far(g, e) <= NEAR), n = g.Members.Count;
            int melee = g.Members.Count(u => u.Melee), guns = g.Members.Count(u => u.Armed && !u.Melee);
            // Known to this group: near enough to do something about it. What happens at the other end of the map is no reason to freeze.
            bool known = Nearest(g, enemies.Where(e => e.Age < 2)) <= far, seen = g.Members.Any(u => u.Seen), searching = Searching(g), opening = round <= s.OpeningRounds && !shotAt && !searching;

            if (leaderless && searching) return fits;
            if (leaderless) { if (!rested) fits[PlanKind.HoldQuiet] = "leader lost"; fits[PlanKind.FallBack] = "leader lost"; return fits; }
            if (!searching && (lost * Math.Max(1, g.Members.Average(u => s.Likes(u, PlanKind.FallBack))) >= n || held?.Plan == PlanKind.FallBack)) fits[PlanKind.FallBack] = "half lost";
            if (!known && !searching && rested && trail) fits[PlanKind.Search] = "waited long enough";
            if (!known && !searching && !rested) fits[PlanKind.HoldQuiet] = "nobody known";
            if (known && !searching && !rested && !seen && against >= n * 2 && nearest > 10) fits[PlanKind.HoldQuiet] = "outnumbered";
            if (known && opening && guns == 0 && !rested) fits[PlanKind.HoldQuiet] = "too early for a rush";
            if (known && guns > 0) fits[PlanKind.Poke] = "guns";
            if (known && n >= 3 && guns >= 2 && g.Members.Any(u => CanFlank(u, s))) fits[PlanKind.PinAndFlank] = "three or more";
            if (known && n == 2 && Pairs(g, enemies, held, s).Any()) fits[PlanKind.PinAndFlank] = "two, one of them has a shot";
            // The men they would come upon: those round the nearest one, not everybody on the map.
            var first = enemies.OrderBy(e => Far(g, e)).ThenBy(e => e.Id).FirstOrDefault();
            int farther = first == null ? 0 : enemies.Count(e => e.At.To(first.At) <= TOGETHER);
            if (known && !opening && !tired && (melee > 0 || n * 2 >= farther * 3)) fits[PlanKind.GatherAndRush] = melee > 0 ? "melee" : "majority";
            // Who gathers out of sight does not see them either: the rush goes for where they were.
            if (held?.Plan == PlanKind.GatherAndRush && enemies.Count > 0) fits[PlanKind.GatherAndRush] = "gathered";
            // Near them and yet out of their sight: there is a corner between. If they have seen only one, he is the bait and goes back.
            if (known && !searching && (held?.Plan == PlanKind.BaitAndAmbush || g.Members.Count(u => u.Seen) <= 1 && g.Members.All(u => !u.Seen || CanBait(u, s))) && guns >= 2 && nearest <= LURE && nearest > 6 && g.Members.Any(u => CanBait(u, s))) fits[PlanKind.BaitAndAmbush] = "unseen";
            // Who shows himself in no plan would stay behind alone. Who is on the way goes on when the last sighting gets old.
            if (!searching && round >= s.RearRound && !g.Members.Any(s.IsShy) && (held?.Plan == PlanKind.StrikeRear ? enemies.Count > 0 || trail : enemies.Count > 0 && !seen && nearest > 10)) fits[PlanKind.StrikeRear] = "no contact";
            return fits;
        }

        private static bool CanFlank(Unit u, Settings s) => !u.Pinned && !u.Beacon && u.Armed && !u.Melee && !s.IsShy(u) && !s.IsFront(u);

        // Two can do it when the one who stays can hold the man down at once. Who goes round, and whom the other one has before him: the nearest first, the one of last round before all.
        private static IEnumerable<(Unit Flanker, Enemy Man)> Pairs(Group g, List<Enemy> enemies, Memory.Held held, Settings s)
        {
            bool goesOn = held?.Plan == PlanKind.PinAndFlank;
            return from f in Flankers(g, s) where !goesOn || held.Flankers.Contains(f.Id)
                let p = g.Members.First(u => u != f)
                where p.Armed && !p.Melee && !p.Pinned && !s.IsShy(p) && p.Reaches != null
                from e in enemies.Where(e => e.Age <= 0 && !e.Harmless).OrderBy(e => goesOn && e.Id == held.Target ? 0 : 1).ThenBy(e => e.At.To(p.At)).ThenBy(e => e.Id)
                where p.Reaches(e.Id) select (f, e);
        }

        private static IEnumerable<Unit> Flankers(Group g, Settings s) => g.Members.Where(u => CanFlank(u, s)).OrderByDescending(u => s.Likes(u, PlanKind.StrikeRear)).ThenByDescending(u => u.TimeUnitsMax).ThenBy(u => u.Id);

        private static bool FlankFailed(Group g, Memory.Held held) => g.Members.Count * 2 <= held.Size || g.Members.Count < 2 || !held.Flankers.Any(f => g.Members.Any(u => u.Id == f && !u.Pinned)) || g.Members.All(u => u.Pinned || held.Flankers.Contains(u.Id)); // one down is no reason to break it off

        private static bool GivenUp(Group g, List<Enemy> enemies, Memory.Held held, int lost, Settings s)
        {
            int n = g.Members.Count;
            switch (held.Plan)
            {
                case PlanKind.HoldQuiet: return held.Rounds >= s.HoldRounds || enemies.Any(e => e.Age == 0 && g.Members.Any(u => e.At.To(u.At) <= 10));
                case PlanKind.Poke: return held.Rounds >= 3 || n * 3 <= held.Size * 2;
                case PlanKind.PinAndFlank: return held.Rounds >= 5 || FlankFailed(g, held);
                // Two rounds of rush. After three rounds of gathering they go anyway, or do something else if that is their character.
                case PlanKind.GatherAndRush: return lost >= n || (held.Going ? held.Went >= 2 : held.Rounds >= 3 && g.Members.Average(u => s.Likes(u, PlanKind.GatherAndRush)) < 1);
                case PlanKind.BaitAndAmbush: return held.Rounds >= 4 || held.Rounds >= 2 && !Comes(enemies, held) || BaitLost(g, held) || g.Members.Any(u => u.Seen && !held.Flankers.Contains(u.Id)); // that the bait is seen, or grazed, is what he is for
                case PlanKind.StrikeRear: return held.Rounds >= 6 || Arrived(g, held) || held.Rounds >= 2 && held.Goal != null && held.Angle > Rules.BEHIND && Round(g, held.Anchor.Value, held.Goal.Value) > held.Angle - 5 || g.Members.Any(u => u.Seen);
                case PlanKind.FallBack: return held.Rounds >= 3 || g.Members.Any(u => !held.Members.Contains(u.Id)); // they have found others
                case PlanKind.Search: return false; // until somebody has been there, or sees one
                default: return g.Members.Any(u => u.Seen);
            }
        }

        private static void Assign(Decision d, List<Group> all, List<Unit> side, List<Enemy> enemies, Memory.Held held, List<(Tile At, int Round)> last, Settings s)
        {
            var g = d.Group;
            var middle = Middle(g.Members.Select(u => u.At));
            var target = enemies.OrderBy(e => e.Age >= 2).ThenBy(e => e.At.To(middle)).ThenBy(e => e.Id).FirstOrDefault();
            // Who goes round a man goes on doing so when another one steps nearer.
            if (held != null && d.Plan == PlanKind.PinAndFlank) target = enemies.FirstOrDefault(e => e.Id == held.Target && e.Age < 2) ?? target;
            if (held != null && d.Plan == PlanKind.GatherAndRush) target = enemies.FirstOrDefault(e => e.Id == held.Target) ?? target;
            if (target != null) { d.Anchor = target.At; d.Target = target.Id; }
            var pair = d.Plan == PlanKind.PinAndFlank && g.Members.Count == 2 ? Pairs(g, enemies, held, s).FirstOrDefault() : default;
            if (d.Round != null) pair = default;
            if (pair.Man != null) { d.Anchor = pair.Man.At; d.Target = pair.Man.Id; }
            if (d.Round is WayRound way) { d.Anchor = way.Man.At; d.Target = way.Man.Id; }
            d.Targets = Rules.Targets(g, enemies);
            d.Men = enemies.Where(e => e.Age < 2 && !e.Harmless).Select(e => e.At).ToList();
            d.Base = middle;
            IEnumerable<Unit> order = g.Members.OrderBy(u => u.Id);
            Func<Unit, Role> role = u => Role.Watcher;
            switch (d.Plan)
            {
                case PlanKind.Poke:
                    order = g.Members.OrderBy(u => u.Health).ThenBy(u => u.Id);
                    role = u => u.Pinned ? Role.Watcher : u.Melee || !u.Armed ? Role.Free : Role.Shooter; // the game itself sends who has no gun
                    break;
                case PlanKind.PinAndFlank:
                    var flankers = d.Round != null ? d.Round.Value.Who : held != null ? g.Members.Where(u => held.Flankers.Contains(u.Id)).ToList() : pair.Flanker != null ? new List<Unit> { pair.Flanker } : Flankers(g, s).Take(g.Members.Count > 4 ? 2 : 1).ToList();
                    role = u => flankers.Contains(u) ? Role.Flanker : u.Melee ? Role.Free : Role.Pinner;
                    order = g.Members.OrderBy(flankers.Contains).ThenBy(u => u.Id);
                    if (flankers.Count > 0 && flankers.Count < g.Members.Count) d.Base = Middle(g.Members.Except(flankers).Select(u => u.At));
                    break;
                case PlanKind.GatherAndRush:
                    // A move is four time units per tile. Who has a gun needs half of them for the shot and ten tiles less; who has none a quarter for the blow. All at once or not at all.
                    var able = g.Members.Where(u => !u.Pinned && !s.IsShy(u)).ToList();
                    int ready = target == null ? 0 : able.Count(u => u.At.To(target.At) * 4 <= (u.Melee ? 0.75f * u.TimeUnitsMax : 0.5f * u.TimeUnitsMax + 10 * 4));
                    d.Going = held != null && held.Going || Searching(g) || able.Count > 0 && ready >= Math.Min(3, able.Count) || d.Rounds > 3;
                    role = u => u.Pinned ? Role.Watcher : d.Going ? Role.Rusher : Role.Gatherer;
                    order = g.Members.OrderByDescending(u => u.Health).ThenBy(u => u.Id);
                    break;
                case PlanKind.BaitAndAmbush:
                    // The same one every round.
                    var bait = d.Bait ?? (held != null ? g.Members.FirstOrDefault(u => held.Flankers.Contains(u.Id)) : Baits(g, d.Way, s).FirstOrDefault());
                    role = u => u == bait ? Role.Bait : Role.Hidden;
                    order = g.Members.OrderBy(u => u == bait).ThenBy(u => u.Id);
                    break;
                case PlanKind.FallBack:
                    var friends = all.Where(o => o != g).OrderBy(o => o.Leader.At.To(middle)).FirstOrDefault();
                    d.Anchor = friends?.Leader.At ?? side.Where(u => !g.Members.Contains(u)).OrderBy(u => u.At.To(middle)).ThenBy(u => u.Id).FirstOrDefault()?.At;
                    role = u => u.Pinned ? Role.Watcher : Role.Runner;
                    order = g.Members.OrderBy(u => u.Health / u.HealthMax).ThenBy(u => u.Id);
                    break;
                case PlanKind.Search:
                    d.Anchor = last.Count == 0 ? (Tile?)null : last.OrderBy(l => l.At.To(middle)).First().At;
                    role = u => u.Pinned ? Role.Watcher : Role.Seeker;
                    break;
                case PlanKind.StrikeRear:
                    if (enemies.Count > 0 || last.Count > 0) d.Anchor = Them(enemies, last, held?.Anchor ?? middle);
                    if (d.Anchor != null && held?.Anchor is Tile old && d.Goal is Tile goal) d.Goal = new Tile(goal.X + d.Anchor.Value.X - old.X, goal.Y + d.Anchor.Value.Y - old.Y, goal.Floor); // they have moved
                    role = u => u.Pinned ? Role.Watcher : Role.Raider;
                    break;
            }
            // The pinners shoot at the man who is gone round, so that he looks at them, and not at another one who is hurt.
            if (d.Plan == PlanKind.PinAndFlank) d.Targets = d.Targets.OrderBy(e => e.Id != d.Target).ToList();
            if (d.Target != 0) { d.Front = enemies.FirstOrDefault(e => e.Id == d.Target)?.Front; d.Look(); }
            d.Orders = order.OrderBy(u => !s.IsFront(u)).Select((u, i) => new Order { Unit = u, Role = role(u), Turn = i + 1 }).ToList();
            if (d.Round != null) foreach (var o in d.Orders) if (o.Role == Role.Flanker) o.Left = d.Round.Value.Left;
            foreach (var o in d.Orders) if (s.IsShy(o.Unit) && o.Role != Role.Runner && o.Role != Role.Hidden && o.Role != Role.Gatherer && o.Role != Role.Seeker) o.Role = Role.Watcher;
        }

        private static Tile Middle(IEnumerable<Tile> tiles)
        {
            var l = tiles.ToList();
            return new Tile((int)Math.Round(l.Average(t => t.X)), (int)Math.Round(l.Average(t => t.Y)), l.GroupBy(t => t.Floor).OrderByDescending(f => f.Count()).First().Key);
        }
    }
}
