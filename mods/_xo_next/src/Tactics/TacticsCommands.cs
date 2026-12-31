using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.AI.BehaviorTrees;
using Common.AI.General;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Combat.Data.AI.Behaviors;
using Xenonauts.Common.Components;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Tactics
{
    // Test commands of slice 10, only with the harness. They prove the way in for step 2: a postfix on the finished tile values moves one alien
    // to another tile, a postfix on GCAISystem.GetUnits changes who acts when. Their hooks are set by the commands and are not part of the module.
    internal static class TacticsCommands
    {
        private static Harmony _harmony;

        internal static void Bind(Dictionary<string, Delegate> all, IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<DoorWatch>();
            void C(string name, Action<World, string[]> run) => all[name] = run;
            void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;

            C("xo_opening", (w, a) => Overhaul.Log.Error("[xo] test: OPENING " + Opening.OpeningModule.Run(w, a.Length > 0 && a[0] == "look", a.Length > 1 ? int.Parse(a[1]) : 1) + "; placed: " + Opening.OpeningModule.Moves)); // look: only says who could be shot at in round 1; go [DICE]: puts them where the module would have, before the first turn
            C("xo_more", (w, a) => SpawnOrder.MoreEnemiesModule.Share = a[0] == "dice" ? (float?)null : float.Parse(a[0], System.Globalization.CultureInfo.InvariantCulture)); // before the mission: 0 = nobody more, 1 = 40 % more, dice = as in the game
            C("xo_tac_free", (w, a) => // off = the limits of 2.2.0, on = as tactics.json has them since 1.21.0; for pairs from one save
            {
                var t = TacticsModule.Settings; bool on = a[0] == "on";
                (t.LinkTiles, t.MaxSize, t.OpeningRounds, t.Parties, t.Apart, t.RearRound, t.HoldRounds, t.Help, t.Careful, t.Together) = on ? (14, 8, 1, 99, 0, 2, 2, true, true, true) : (11, 6, 2, 2, 3, 4, 3, false, false, false);
                if (a.Length > 1) t.Careful = a[1] == "careful";
            });
            C("xo_tac_trace", (w, a) => Watch.Trace = a[0] == "on");
            Q("xo_tac?", (w, a) => // of the last alien turn: units, groups, decisions, ms (of one decision), own (percent, without the planning), planning (ms), steered, kept (from patrolling), passed (shots), shared (units with a shared target), vanilla (turns without plans since the start); planned, grouped, changed (percent, of all alien turns since xo_tac_count or xo_tac_plans); then op n
            {
                var t = Watch.Last ?? throw new InvalidOperationException("no alien turn has been watched");
                double x = a[0] == "units" ? Watch.LastUnits : a[0] == "groups" ? Watch.LastGroups : a[0] == "decisions" ? t.Decisions : a[0] == "ms" ? t.Decide / Math.Max(1, t.Decisions)
                    : a[0] == "own" ? Steer.Ms / Math.Max(1, t.Computing) * 100 : a[0] == "steered" ? Steer.Steered : a[0] == "kept" ? Steer.Kept : a[0] == "passed" ? Steer.Passed : a[0] == "shared" ? Steer.Preferred : a[0] == "vanilla" ? Steer.Vanilla : a[0] == "planning" ? Steer.Planning
                    : a[0] == "planned" ? Steer.Tally.Planned : a[0] == "grouped" ? Steer.Tally.Grouped : a[0] == "changed" ? Steer.Tally.Changed
                    : throw new ArgumentException("units, groups, decisions, ms, own, steered, kept, passed, shared, vanilla, planning, planned, grouped or changed");
                if (a[0] == "planned" || a[0] == "grouped" || a[0] == "changed") Overhaul.Log.Error("[xo] test: " + Steer.Tally.All());
                Overhaul.Log.Error($"[xo] test: {a[0]} = {Watch.S(x)}");
                return TestHooks.Compare((float)x, a.Skip(1).ToArray(), 0);
            });
            C("xo_tac_plans", (w, a) => // only these may be drawn; none = the game alone
            {
                var active = TacticsModule.Settings.Active;
                active.Clear(); DoorWatch.Ever.Clear(); DoorWatch.Seen = default; Steer.Tally.Reset();
                foreach (string p in a.Where(p => p != "none")) active.Add((Plan.PlanKind)Enum.Parse(typeof(Plan.PlanKind), p, true));
            });
            C("xo_tac_count", (w, a) => Steer.Tally.Reset());                          // planned, grouped and changed count from here on
            Q("xo_tac_roles?", (w, a) => TestHooks.Compare(TacticsSystem.Last.Sum(d => d.Orders.Count(o => o.Role == RoleOf(a[0]))), a, 1)); // ROLE op n: units with it in the last alien turn
            Q("xo_tac_ever?", (w, a) => TestHooks.Compare(DoorWatch.Ever.TryGetValue(RoleOf(a[0]), out int n) ? n : 0, a, 1));          // the same, all turns since xo_tac_plans
            Q("xo_tac_rounds?", (w, a) =>                                               // PLAN op n: for how many rounds the plan has been followed, the longest; 0 = nobody follows it
            {
                var plan = (Plan.PlanKind)Enum.Parse(typeof(Plan.PlanKind), a[0], true);
                return TestHooks.Compare(TacticsSystem.Last.Where(d => d.Plan == plan).Select(d => d.Rounds).DefaultIfEmpty(0).Max(), a, 1);
            });
            Q("xo_tac_quiet?", (w, a) => TestHooks.Compare(TacticsSystem.Quietest, a, 0)); // the longest anybody has held quiet
            C("xo_tac_keep", (w, a) => TacticsModule.Set("keepShot", Number(a[0])));     // until the file changes or the game ends
            C("xo_tac_cap", (w, a) => TacticsModule.Set("capFlank", Number(a[0])));      // the same way
            C("xo_tac_set", (w, a) => { TacticsModule.Set(a[0], Number(a[1])); Overhaul.Log.Error($"[xo] test: {a[0]} = {a[1]}"); }); // PATH VALUE: intensity 0.5, sharedTarget 1, characters.sebillian.gatherAndRush 1.5; the same way
            C("xo_tac_run", (w, a) => { Hook(); Door.Run(a[0]); });                     // the next alien turns are written down under this name
            C("xo_tac_push", (w, a) => { Hook(); Door.Push(a[0], a.Length > 1 ? a[1] : "far"); }); // attack | retreat [far | near | flank]: the first alien that decides in this mood, once; off
            C("xo_tac_reverse", (w, a) => { Hook(); Door.Reverse = a[0] == "on"; });
            Q("xo_tac_pushed?", (w, a) => Door.Pushed());                               // did the game itself send him to our tile instead of its own?
            Q("xo_tac_stayed?", (w, a) => Door.Stayed());                               // somebody was pushed, and shot from where he stood
            Q("xo_tac_went?", (w, a) => Door.WentAlike(a[0], a[1]) == (a[2] == "same")); // RUN RUN same|other: where the game sent him, the first time in that mood
            Q("xo_tac_alike?", (w, a) => Door.Alike(a[0], a[1]));                       // up to and with him, everybody acted in the same order and ended in the same place
            Q("xo_tac_order?", (w, a) => Door.InOrder(a[0], a[1]));                     // RUN vanilla|reversed|planned
            C("xo_fight", (w, a) => { Hook(); Fight.Start(w, a[0]); });                 // count from now on under this name
            Q("xo_fight?", (w, a) => TestHooks.Compare(Fight.Of(a[0], a[1]), a, 2));     // NAME rounds|shots|side|covered|idle|aliens|men|passed|round op n; all of it goes into the log
            Q("xo_fight_than?", (w, a) =>                                               // NAME what op OTHER
            {
                float other = Fight.Of(a[3], a[1]);
                return TestHooks.Compare(Fight.Of(a[0], a[1]), new[] { a[2], other.ToString(System.Globalization.CultureInfo.InvariantCulture) }, 0);
            });
            C("xo_dig", (w, a) => Fight.Dig(w, int.Parse(a[0])));                       // n soldiers behind cover
            C("xo_squad", (w, a) => Fight.Leave(w, int.Parse(a[0])));                   // only the first n soldiers stay alive (a group rushes with three against two)
            C("xo_volley", (w, a) => Fight.Volley(w));                                  // everybody shoots once, then: until 60 xo_silent?
            C("xo_hunt", (w, a) => Fight.Hunt(w));                                      // everybody goes for the nearest alien and shoots as long as he can. Then: until 90 xo_silent?
            C("xo_bounds", (w, a) => Fight.Bounds(w));                                  // one half goes on to cover nearer to them, the other half shoots; the next time the other way round. Then: until 60 xo_silent?
            C("xo_corner", (w, a) => { if (a[0] == "come") Fight.Come(w); else Fight.Corner(w, float.Parse(a[1]), float.Parse(a[2]), a[0] == "round"); }); // round|far FROM TO: places the aliens, our first soldier and the last alien as a scout; come: our man steps round that corner
            C("xo_seed", (w, a) => Common.Constants.RNG.SetSeed(int.Parse(a[0])));      // the game's own dice; after a load
            Q("xo_land?", (w, a) =>                                                     // baits|shown|back|ambush|raiders|unseen|rest op n: of all alien turns since xo_tac_plans. back = shown and out of sight again at the end, ambush = hidden with the corner in sight, rest = degrees still to go (the last turn, on average)
            {
                var l = DoorWatch.Seen;
                float x = a[0] == "baits" ? l.Baits : a[0] == "shown" ? l.Shown : a[0] == "back" ? l.Back : a[0] == "noticed" ? l.Noticed : a[0] == "ambush" ? l.Ambush : a[0] == "raiders" ? l.Raiders : a[0] == "unseen" ? l.Unseen : a[0] == "rest" ? l.ToGo : throw new ArgumentException("baits, shown, back, ambush, raiders, unseen or rest");
                Overhaul.Log.Error($"[xo] test: baits {l.Baits}, shown {l.Shown}, back {l.Back}, really noticed {l.Noticed}; in ambush {l.Ambush}; raiders {l.Raiders}, unseen {l.Unseen}, {Watch.S(l.ToGo)} degrees to go in the last turn");
                return TestHooks.Compare(x, a, 1);
            });
            Q("xo_silent?", (w, a) => Fight.Silent(w));
        }

        private static float Number(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture);

        private static Plan.Role RoleOf(string name) => (Plan.Role)Enum.Parse(typeof(Plan.Role), name, true);

        private static void Hook()
        {
            if (_harmony != null) return;
            var h = new Harmony("xo.test.tactics");
            HarmonyMethod Own(string name) => new HarmonyMethod(typeof(Door), name);
            h.Patch(AccessTools.DeclaredMethod(typeof(DecisionLayer), nameof(DecisionLayer.CalculateValues)), postfix: Own(nameof(Door.Bias)));
            h.Patch(AccessTools.DeclaredMethod(typeof(CombatantAttackAIBehavior), "PerformMoveToBestTile"), prefix: Own(nameof(Door.PickBegins)), postfix: Own(nameof(Door.Picked)));
            h.Patch(AccessTools.DeclaredMethod(typeof(MovementAct), nameof(MovementAct.ConstructPath)), prefix: Own(nameof(Door.Going)));
            h.Patch(AccessTools.DeclaredMethod(typeof(GCAISystem), nameof(GCAISystem.GetUnits)), postfix: Own(nameof(Door.Order)));
            h.Patch(AccessTools.DeclaredMethod(typeof(GCMetricsSystem), nameof(GCMetricsSystem.RecordAIAttack)), prefix: new HarmonyMethod(typeof(Fight), nameof(Fight.Attacked)));
            _harmony = h;
        }
    }

    public static class Door
    {
        internal sealed class Turn
        {
            public readonly List<int> Acted = new List<int>();
            public readonly Dictionary<int, Address> End = new Dictionary<int, Address>();
            public readonly Dictionary<(int, string), Address> Sent = new Dictionary<(int, string), Address>(); // the first pick in each mood
            public readonly Dictionary<int, (float Priority, int ID)> Rank = new Dictionary<int, (float, int)>();
            public readonly Dictionary<int, (int Group, int Turn, Plan.Role Role)> Planned = new Dictionary<int, (int, int, Plan.Role)>();
        }

        private const float CAP = 20;
        internal static bool Reverse;
        private static readonly Dictionary<string, Turn> _runs = new Dictionary<string, Turn>();
        private static string _run, _mood, _kind;
        private static Entity _picking;
        private static Address _sent;
        // the one alien that was pushed
        private static Entity _unit;
        private static int _id;
        private static string _pushedIn;
        private static Address _own, _goal, _from;
        private static Address? _went;

        internal static void Run(string name) { _run = name; _runs[name] = new Turn(); }

        internal static void Push(string mood, string kind)
        {
            if (kind != "far" && kind != "near" && kind != "flank") throw new ArgumentException("far, near or flank");
            _kind = kind;
            if (mood != "attack" && mood != "retreat" && mood != "off") throw new ArgumentException("attack, retreat or off");
            _mood = mood == "off" ? null : mood;
            if (_mood != null) { _unit = null; _went = null; _id = 0; }
        }

        private static void Say(string text) => Overhaul.Log.Error("[xo] test: " + text);

        // The way in: the values are finished, the tile is not picked yet.
        public static void Bias(DecisionLayer __instance, Entity target, string mood)
        {
            if (_mood == null || mood != _mood) return;
            try
            {
                if (!TacticsSystem.IsAlien(target.Controller()?.Value) || !Equals((target.World.GetSystem<AISystem>() as GCAISystem)?.GetActiveCombatant(), target)) return;
                Address at = target.Address().value;
                var tiles = Watch.Candidates(target, mood, __instance, target.World.GetSystem<PathingSystem>().Reachable(target, at, lowEstimateFirst: false, cardinalOnly: false)).ToList();
                if (tiles.Count == 0) return;
                var legal = target.World.GetSystem<AISystem>().FindLayer<TUCostLayer>().GetReachable();
                var best = tiles[0];
                // Far from the game's choice, but within the cap of the design: so it also shows how far 20 points reach.
                var shots = target.World.GetSystem<AISystem>().FindLayer<AttackLayer>();
                float bestShot = shots.GetData(best.At);
                Plan.Decision plan = null;
                Func<Watch.Tile3, bool> fits = t => true;
                if (_kind == "near") fits = t => bestShot > 0 && shots.GetData(t.At) >= 0.85f * bestShot && shots.GetData(t.At) >= shots.GetData(at); // as good a shot from there
                if (_kind == "flank")
                {
                    // Made a flanker by hand: a tile further round our nearest man, with half the shot at most. Vanilla would never let him go.
                    var man = target.World.GetPlayer(XenonautsConstants.Players.XENONAUT).Controlling().Where(m => m.IsCombatantConscious() && m.HasAddress()).OrderBy(m => m.Address().value.EuclidTileSqrDistanceTo(at)).First();
                    var unit = new Plan.Unit { Id = target.ID, At = TacticsSystem.TileOf(at), TimeUnitsMax = target.TimeUnits().Maximum };
                    plan = new Plan.Decision { Plan = Plan.PlanKind.PinAndFlank, Rounds = 1, Why = "test", Group = new Plan.Group { Leader = unit, Members = { unit } }, Anchor = TacticsSystem.TileOf(man.Address().value), Base = unit.At };
                    plan.Orders.Add(new Plan.Order { Unit = unit, Role = Plan.Role.Flanker, Turn = 1 });
                    fits = t => shots.GetData(t.At) <= 0.5f * shots.GetData(at) && Steer.Worth(target, plan, plan.Orders[0], mood == "attack", t.At);
                }
                var goal = tiles.Where(t => t.Score > best.Score - CAP + 1 && !t.At.Equals(best.At) && !t.At.Equals(at) && legal.ContainsKey(t.At)).Where(fits).OrderByDescending(t => t.At.EuclidTileDistanceTo(best.At)).FirstOrDefault();
                int within = tiles.Count(t => t.Score > best.Score - CAP);
                if (goal == null) { Say($"{Watch.NameOf(target)}, {mood}: no other tile within {CAP} points of {tiles.Count}, the next alien is taken"); return; }
                __instance.Data[goal.At.floor][goal.At.ComputeTileIDFloor0()] += CAP;
                if (plan != null) Steer.Orders[target.ID] = (plan, plan.Orders[0]);
                _mood = null;
                _unit = target; _id = target.ID; _pushedIn = mood; _own = best.At; _goal = goal.At; _from = at; _went = null;
                Say($"{Watch.NameOf(target)} at {Watch.T(at)}, {mood}: the game wants {Watch.T(best.At)} with {Watch.S(best.Score)}; {Watch.T(goal.At)} with {Watch.S(goal.Score)} gets {CAP} more ({_kind}: shot worth {Watch.S(shots.GetData(goal.At))} there, {Watch.S(shots.GetData(at))} here, {Watch.S(bestShot)} at the best tile). {within} of {tiles.Count} tiles are within {CAP} points of the best");
            }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.Bias", e); }
        }

        public static void PickBegins(Entity active)
        {
            _picking = TacticsSystem.IsAlien(active.Controller()?.Value) ? active : null;
            if (_picking != null) _sent = active.Address().value;
        }

        public static void Going(MoveToActParameters moveParameters) { if (_picking != null && moveParameters.Target.IsX) _sent = moveParameters.Target.X.Destination; }

        public static void Picked(string mood, Status __result)
        {
            var unit = _picking;
            _picking = null;
            if (unit == null) return;
            int g = unit.ID;
            if (_run != null && !_runs[_run].Sent.ContainsKey((g, mood))) _runs[_run].Sent[(g, mood)] = _sent;
            if (_went.HasValue || !Equals(unit, _unit)) return;
            _went = _sent;
            Say($"{Watch.NameOf(unit)} is sent to {Watch.T(_sent)} ({__result}{(__result == Status.Running ? "" : ": he stays, the game shoots first or finds no path")})");
        }

        public static void Order(ref IEnumerable<Entity> __result) { if (Reverse) __result = __result.Reverse(); }

        internal static bool Pushed()
        {
            if (_unit == null) { Say("nobody was pushed"); return false; }
            return _went.HasValue && _went.Value.Equals(_goal) && !_goal.Equals(_own);
        }

        internal static bool Stayed() => _unit != null && _went.HasValue && _went.Value.Equals(_from);

        private static Turn Get(string name) => _runs.TryGetValue(name, out var t) && t.Acted.Count > 0 ? t : throw new InvalidOperationException("no alien turn under the name " + name);

        internal static bool WentAlike(string a, string b)
        {
            if (_unit == null) throw new InvalidOperationException("nobody was pushed");
            string Told(Turn t, out Address to) => t.Sent.TryGetValue((_id, _pushedIn), out to) ? Watch.T(to) : "nowhere";
            Turn x = Get(a), y = Get(b);
            Say($"in {_pushedIn} he was sent to {Told(x, out var p)} in {a}, to {Told(y, out var q)} in {b}; he ended at {(x.End.TryGetValue(_id, out var e) ? Watch.T(e) : "?")} and {(y.End.TryGetValue(_id, out var f) ? Watch.T(f) : "?")}");
            return p.Equals(q);
        }

        internal static bool Alike(string a, string b)
        {
            if (_unit == null) throw new InvalidOperationException("nobody was pushed");
            Turn x = Get(a), y = Get(b);
            int upTo = x.Acted.IndexOf(_id) + 1, same = x.Acted.Zip(y.Acted, (g, h) => g == h && x.End.TryGetValue(g, out var e) && y.End.TryGetValue(g, out var f) && e.Equals(f)).TakeWhile(ok => ok).Count();
            Say($"the first {same} of {x.Acted.Count} aliens did the same in {a} and {b}, he is number {upTo}");
            return upTo > 0 && same >= upTo;
        }

        internal static bool InOrder(string run, string how)
        {
            if (how != "vanilla" && how != "reversed" && how != "planned") throw new ArgumentException("vanilla, reversed or planned");
            bool reversed = how == "reversed";
            var t = Get(run);
            if (how == "planned")
            {
                var groups = t.Acted.Where(t.Planned.ContainsKey).Select(g => (Id: g, Is: t.Planned[g])).GroupBy(g => g.Is.Group).Where(g => g.Count() > 1).ToList();
                Say($"order in {run}: {string.Join("; ", groups.Select(g => $"g{g.Key} " + string.Join(" ", g.Select(m => $"{m.Id} {m.Is.Role} {m.Is.Turn}"))))}");
                return groups.Count > 0 && groups.All(g => g.Select(m => m.Is.Turn).SequenceEqual(g.Select(m => m.Is.Turn).OrderBy(x => x)));
            }
            var ranks = t.Acted.Select(g => t.Rank[g]).ToList();
            var sorted = ranks.OrderBy(r => r.Priority).ThenBy(r => r.ID).ToList();
            if (reversed) sorted.Reverse();
            Say($"order in {run}: {string.Join(" ", ranks.Select(r => r.ID))}");
            return ranks.Count > 1 && ranks.SequenceEqual(sorted);
        }

        internal static void Began(Entity unit)
        {
            if (_run == null) return;
            var t = _runs[_run];
            int g = unit.ID;
            t.Acted.Add(g);
            if (Steer.Orders.TryGetValue(g, out var o) && Plan.Rules.HasOrder(o.Plan)) t.Planned[g] = (o.Plan.Group.Number, o.Order.Turn, o.Order.Role);
            t.Rank[g] = (unit.Priority()?.value ?? GCAISystem.AI_COMBATANT_PRIORITY_DEFAULT, unit.ID);
        }

        internal static void Ended(Entity unit) { if (_run != null && unit.HasAddress()) _runs[_run].End[unit.ID] = unit.Address().value; }

        internal static void Over() => _run = null; // one turn only
    }

    public sealed class DoorWatch : EventSystem
    {
        private bool _aliens;
        internal static (int Baits, int Shown, int Back, int Noticed, int Ambush, int Raiders, int Unseen, float ToGo) Seen;
        internal static readonly Dictionary<Plan.Role, int> Ever = new Dictionary<Plan.Role, int>();

        [Subscriber]
        public void OnTurn(AITurnStartEvent start)
        {
            _aliens = TacticsSystem.IsAlien(start.Player);
            try { if (_aliens) Fight.TurnBegins(World); }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.TurnBegins", e); }
        }

        [Subscriber]
        public void Tick(DeltaTimeEvent time)
        {
            try { if (!_aliens) Fight.Frame(World); }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.Tick", e); }
        }

        [Subscriber]
        public void OnUnit(AICharacterStartedTurnEvent start)
        {
            try { if (_aliens) Door.Began(start.Target); }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.Began", e); }
        }

        [Subscriber]
        public void OnUnitDone(AICharacterEndedTurnEvent end)
        {
            try { if (_aliens) Door.Ended(end.Target); }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.Ended", e); }
        }

        [Subscriber(Priority = int.MaxValue)] // before TacticsSystem forgets the orders
        public void OnTurnDone(AITurnEndEvent end)
        {
            try { if (_aliens) 
                {
                    Door.Over();
                    if (TacticsModule.Settings != null) foreach (var o in TacticsSystem.Last.SelectMany(d => d.Orders)) Ever[o.Role] = (Ever.TryGetValue(o.Role, out int n) ? n : 0) + 1;
                    var s = Seen;
                    Seen = (s.Baits + Steer.Baits, s.Shown + Steer.Shown, s.Back + Steer.Back, s.Noticed + Steer.Noticed.Count, s.Ambush + Steer.Ambush, s.Raiders + Steer.Raiders, s.Unseen + Steer.Unseen, Steer.Raiders > 0 ? Steer.Rest : s.ToGo);
                    Fight.TurnEnds(World);
                } }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.TurnEnds", e); }
            _aliens = false;
        }
    }
}
