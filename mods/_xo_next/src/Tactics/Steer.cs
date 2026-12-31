using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Artitas;
using Common.AI.General;
using Common.AI.BehaviorTrees;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Mechanics.Factions;
using UnityEngine;
using Xenonauts.Combat.Data.AI;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Combat.Data.AI.Behaviors;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.Tactics
{
    // The one place where a plan touches the game. Points on the finished tile values of the unit that acts, and "do not patrol now".
    // It reads only what the game has just worked out for this unit; no search, no line of sight, no layer is computed again.
    // From code 1.15.0 on also: the order within a group, a mover who does not stop for a poor shot, and a little more value for the man the group has picked.
    public static partial class Steer
    {
        internal static readonly Dictionary<int, (Decision Plan, Order Order)> Orders = new Dictionary<int, (Decision, Order)>(); // this turn, by entity id
        internal static double Ms, Planning;   // of this turn: points, order and ways; groups and plans at its start
        internal static int Steered, Kept, Passed, Preferred, Spared; // decisions with points; patrols refused; poor shots passed up; units that had a shared target; decisions not made because nothing could come of them
        internal static string Note = "";       // of the unit that acts, for the trace
        internal static bool Late;             // over the budget: the game alone for the rest of this turn
        private static bool _broken;           // an exception: the game alone until the next start
        private const double SHARE = 0.15, FREE = 1000, EACH = 15, PLAN = 250; // only to stop what runs away: the first decision also compiles the code, on a busy machine
        // of the game's own deciding time so far; milliseconds on top; at least so many for each tile decision (315 in the game alone, much less with aispeed); for the planning
        private static bool _failed;           // no plans in this turn, because the planning threw
        private static bool _planned;          // the first planning after a start is compiled while it runs and may take longer
        internal static int Vanilla;           // turns the game has played on its own because of one of these two, since the start

        private static Entity _unit;           // what was added last, for the trace
        private static readonly Dictionary<(int, int), float> _added = new Dictionary<(int, int), float>();

        internal static void Begin() { Orders.Clear(); Ms = Planning = 0; Steered = Kept = Passed = Preferred = Spared = 0; _attackers.Clear(); _spent.Clear(); _clouds.Clear(); _cans.Clear(); _spared = null; Baits = Shown = Back = Ambush = Raiders = Unseen = 0; Noticed.Clear(); Rest = 0; Scene = default; Late = _failed = false; _unit = null; Tally.Forget(); _added.Clear(); _men.Clear(); UnitBegins(null); }

        internal static void Forget() { Begin(); }

        internal static void Failed() { Orders.Clear(); _failed = Late = true; }

        internal static float Added(Entity unit, Address at) => Equals(unit, _unit) && _added.TryGetValue((at.floor, at.ComputeTileIDFloor0()), out float x) ? x : 0;

        private static void Broken(string where, Exception e)
        {
            _broken = true;
            Orders.Clear();
            Overhaul.ErrorOnce("tactics." + where + ", the aliens act on their own from now on", e);
        }

        public static void Bias(DecisionLayer __instance, Entity target, string mood)
        {
            if (_broken || Late || Orders.Count == 0) return;
            long start = Stopwatch.GetTimestamp();
            try
            {
                _unit = null;
                if (mood != "attack" && mood != "retreat" || !Orders.TryGetValue(target.ID, out var order)) return;
                if (!TacticsSystem.IsAlien(target.Controller()?.Value) || !Equals((target.World.GetSystem<AISystem>() as GCAISystem)?.GetActiveCombatant(), target)) return;
                var ground = Ground.Read(target.World.GetSystem<AISystem>());
                if (ground == null || Rules.MovesFirst(order.Order.Role) && target.Has<SuppressedGroup>()) return; // pinned on his way: the game alone
                var history = target.HasHistory() ? target.History() : null;
                order.Order.Met = history != null && (history.AttackCountThisRound() > 0 || history.RoundsSincePCSpotted() <= GroundCombatConstants.AI_ROUNDS_BEFORE_GOING_BACK_TO_PATROL_AFTER_PC);
                order.Plan.Look();
                if (order.Order.Role == Role.Runner) order.Order.Burns |= Burns(target.World.GetSystem<AISystem>(), target.Address().value);
                order.Order.Shown |= history != null && history.AttackCountThisRound() > 0;
                if (order.Order.Role == Role.Bait) Notice(target);
                if (order.Order.Role == Role.Bait && order.Order.Shown && order.Plan.Stage != null && !_turned)
                {
                    _turned = true;
                    Planner.Turn(order.Plan.Stage, TacticsSystem.TileOf(target.Address().value), target.TimeUnits().Value, Standing(), Scene.Land);
                }
                if (order.Order.Role == Role.Bait && order.Order.Shown && order.Plan.Stage?.Reach is List<Tile> reach && Watch.Trace) WayBack(target, order.Plan.Stage, reach, ground);
                Add(__instance, target, mood == "attack", order.Plan, order.Order, ground);
                Steered++;
            }
            catch (Exception e) { Broken("Bias", e); }
            finally { Spent(start); }
        }

        // How many of the tiles he can go to fail which test.
        private static void WayBack(Entity unit, Stage stage, List<Tile> reach, Ground ground)
        {
            if (Note.Length > 400) return;
            var spots = reach.Select(t => ground.At(new Address(t.Floor, 2 * t.X + 1, 2 * t.Y + 1, unit.Address().value.boardParam))).ToList();
            Note += $" | way back: {spots.Count} tiles, {spots.Count(s => !stage.Back.ContainsKey(s.At))} in somebody's line, {spots.Count(s => s.Seen > 0)} seen now, {spots.Count(s => s.Shot)} with an attack, {spots.Count(s => s.Seen == 0 && stage.Back.ContainsKey(s.At))} good";
        }

        private static void Spent(long start)
        {
            Ms += (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;
            // Before the first decision there is nothing to compare it with.
            if (Watch.Deciding > 0 && Ms > FREE + Math.Max(Watch.Deciding * SHARE, Watch.Decisions * EACH)) Late = true;
        }

        internal static void Planned(double ms)
        {
            Planning = ms;
            if (_planned && ms > PLAN) Late = true;
            _planned = true;
        }

        // Said even without the trace.
        internal static void TurnEnds(int round)
        {
            Tally.End(round);
            if (!Late && !_broken) return;
            Vanilla++;
            Overhaul.Log.Error($"[xo] tactics r{round} VANILLA TURN: {(_broken ? "after the error above, for good" : _failed ? "the planning failed" : $"too slow, planning {Watch.S(Planning)} ms, steering {Watch.S(Ms)} ms against {Watch.S(Watch.Deciding)} ms of the game in {Watch.Decisions} decisions; from then on")} the aliens acted without plans ({Vanilla} such turns so far)");
        }

        // The layers the game has just filled for this unit.
        private sealed class Ground
        {
            private TileKnowledgeLayer _hazard, _seen, _path, _cover, _shot;

            public static Ground Read(AISystem ai)
            {
                var g = new Ground { _hazard = Fresh(ai.FindLayer<HazardLayer>()), _seen = Fresh(ai.FindLayer<EnemyLOSLayer>()), _path = Fresh(ai.FindLayer<HazardPathLayer>()), _cover = Fresh(ai.FindLayer<CoverLayer>()), _shot = Fresh(ai.FindLayer<AttackLayer>()) };
                // Some archetypes do not ask for these two: what is there belongs to somebody else.
                return g._hazard == null || g._seen == null ? null : g;
            }

            private static TileKnowledgeLayer Fresh(TileKnowledgeLayer layer) => layer.IsDirty() ? null : layer;

            public Spot At(int x, int y, int floor, int i) => new Spot
            {
                At = new Tile(x, y, floor),
                Seen = (int)Math.Round(_seen.Data[floor].Matrix[i]),
                Cover = _cover == null ? 0 : Math.Min(1, _cover.Data[floor].Matrix[i]),
                Shot = _shot != null && _shot.Data[floor].Matrix[i] > 0,
                Hazard = _hazard.Data[floor].Matrix[i] > 0 || _path != null && _path.Data[floor].Matrix[i] > 0,
            };

            public Spot At(Address a) => At(BoardParam.SlotsToTiles(a.i), BoardParam.SlotsToTiles(a.j), a.floor, a.ComputeTileIDFloor0());
        }

        private static void Add(DecisionLayer decision, Entity unit, bool attack, Decision plan, Order order, Ground ground)
        {
            Address at = unit.Address().value;
            int x0 = BoardParam.SlotsToTiles(at.i), y0 = BoardParam.SlotsToTiles(at.j), width = at.boardParam.widthInTiles, depth = at.boardParam.depthInTiles;
            int reach = (int)(unit.TimeUnits().Value / GroundCombatConstants.TIME_UNIT_CARDINAL_MOVEMENT) + 1;
            var settings = TacticsModule.Settings;
            _unit = unit; _added.Clear();
            // On the retreat the game draws everybody into his own ship with 25 points, more than a plan has: not who has an order, unless it is to wait and he waits there.
            var inside = attack || plan.AtHome || order.Role == Role.Free ? null : unit.World.GetSystem<AISystem>().FindLayer<ShipInteriorLayer>();
            var ships = inside == null || inside.IsDirty() ? null : unit.AILayerFunctions()["active"].Where(f => f.Key == "Ships").Select(f => f.Value).FirstOrDefault();
            for (int floor = 0; floor < decision.Data.Count; floor++)
            {
                float[] values = decision.Data[floor].Matrix;
                for (int y = Math.Max(0, y0 - reach); y <= Math.Min(depth - 1, y0 + reach); y++)
                    for (int x = Math.Max(0, x0 - reach); x <= Math.Min(width - 1, x0 + reach); x++)
                    {
                        int i = y * width + x;
                        float points = Plan.Bias.Of(plan, order, attack, ground.At(x, y, floor, i), settings);
                        if (ships != null && inside.Data[floor].Matrix[i] > 0) values[i] -= Math.Max(0, ships.CalcValue(new[] { inside.Data[floor].Matrix[i] }, new[] { inside.FindRange(floor) }, 0));
                        if (points == 0) continue;
                        values[i] += points;
                        _added[(floor, i)] = points;
                    }
            }
        }

        // ---- the turn order ----

        // The game asks for its next unit here and nowhere else. Members of a group swap places; whoever has a place of his own from the game keeps it.
        public static void Sequence(ref IEnumerable<Entity> __result)
        {
            if (_broken || Orders.Count == 0) return;
            long start = Stopwatch.GetTimestamp();
            try
            {
                var game = __result.ToList();
                var ours = Rules.Sequence(game, u => Orders.TryGetValue(u.ID, out var o) && Rules.HasOrder(o.Plan) && (u.Priority()?.value ?? GCAISystem.AI_COMBATANT_PRIORITY_DEFAULT) == GCAISystem.AI_COMBATANT_PRIORITY_DEFAULT
                    ? Rules.Place(o.Plan, o.Order, TacticsModule.Settings) : ((int, int)?)null);
                Tally.Sequence(game, ours);
                __result = ours;
            }
            catch (Exception e) { Broken("Sequence", e); }
            finally { Spent(start); }
        }

        // ---- move first, shoot then ----
        // Vanilla does not start a move when the best shot from here is worth more than the one from the goal, and stops on the way for any shot of 30 %.
        // Both ask GCAISystem.FindAllAttacks. For a mover whose way is worth it that search returns only the shots that very likely take a man out.

        private static Entity _picking, _walking, _stepping;
        private static string _mood;
        private static DecisionLayer _decision;
        private static bool? _worth;
        private static Address? _set;          // where the last walk of _setter began
        private static Entity _setter;
        private static int _blocked;           // walks that did not get him off that tile

        internal static void UnitBegins(Entity unit)
        {
            _picking = _walking = _stepping = _holding = _asking = _stuck = null; _step = _sure = _turned = false; _stayed = -1; _stays = 0; _worth = null; _decision = null; _tree = null; Note = ""; _set = null; _blocked = 0;
            Aim(unit);
        }

        public static void PickBegins(Entity active, string mood, DecisionLayer decision)
        {
            _walking = _picking = _holding = _stuck = null; _worth = null; _cut = false; // a new way, a new judgement
            if (_broken || Late || Orders.Count == 0 || mood != "attack" && mood != "retreat" || !Orders.TryGetValue(active.ID, out var o) || !Rules.MovesFirst(o.Order.Role)) return;
            if (active.Has<SuppressedGroup>()) return; // nobody pinned goes round anybody
            _picking = active; _mood = mood; _decision = decision;
        }

        // Runs before Watch.Picked, which forgets the reachable tiles.
        public static void Picked(Entity active, string mood, DecisionLayer decision, Status __result)
        {
            Compare(active, mood, decision);
            if (_picking == null) return;
            var unit = _picking;
            if (__result == Status.Running) { _set = unit.Address().value; _setter = unit; if (WorthTheWay(unit)) _walking = unit; }
            else if (_holding == null && Orders.TryGetValue(unit.ID, out var stays) && stays.Order.Role == Role.Flanker) stays.Order.Left = null; // he does not get on: no reason to hold his fire any more
            _picking = null; _decision = null;
        }

        // Would the game alone have taken another tile?
        private static void Compare(Entity unit, string mood, DecisionLayer decision)
        {
            if (_broken || _added.Count == 0 || Watch.Reach == null || !Equals(unit, _unit)) return;
            long start = Stopwatch.GetTimestamp();
            try
            {
                Address? with = null, without = null; float top = float.MinValue, alone = float.MinValue;
                foreach (var t in Watch.Tiles(unit, mood, decision, Watch.Reach))
                {
                    float game = t.Score - Added(unit, t.At);
                    if (t.Score > top) { top = t.Score; with = t.At; }
                    if (game > alone + 0.001f) { alone = game; without = t.At; }
                }
                if (with.HasValue && !with.Value.Equals(without.Value)) Tally.Mark(unit.ID, Tally.TILE);
            }
            catch (Exception e) { Broken("Compare", e); }
            finally { Spent(start); }
        }

        // ---- no thinking about nothing ----
        // The game works out all tiles again before every step of a unit, also when it has no time units left for a step. A decision takes about half a second.

        private static Entity _spared;
        private const int FEW = 2; // steps; after an attack nobody has ever used so little for anything (log of 2026-12-23: 1 of 47)

        // The prefix of the decision: false = no tile is worked out, and Hold says that he stays.
        public static bool Needed(Entity active, string mood)
        {
            _spared = null;
            if (_broken || Late || Orders.Count == 0 || mood != "attack" && mood != "retreat") return true;
            long start = Stopwatch.GetTimestamp();
            try
            {
                if (!TacticsSystem.IsAlien(active.Controller()?.Value) || !active.HasAddress()) return true;
                float left = active.TimeUnits().Value - AttackLayer.CalcReserveTUsForEndOfTurn(active, mood);
                bool can = left >= GroundCombatConstants.TIME_UNIT_CARDINAL_MOVEMENT;
                if (can)
                {
                    // The board itself is asked too: the layer still shows what the last one who decided would suffer, and stun gas does not count as a hit.
                    if (Burns(active.World.GetSystem<AISystem>(), active.Address().value) || active.World.GetSystem<BoardSystem>().Board.IsAnySet(active.Address().value, GameLogic.EnvironmentEffect) || active.Has<SuppressedGroup>()) return true;
                    Orders.TryGetValue(active.ID, out var o);
                    bool few = Made(active) > 0 && left < (FEW + 1) * GroundCombatConstants.TIME_UNIT_CARDINAL_MOVEMENT && o.Order?.Role != Role.Bait && o.Order?.Role != Role.Runner;
                    // He has found his place last round, and nobody has come.
                    bool waits = o.Order != null && o.Order.Role == Role.Watcher && o.Plan.Plan == PlanKind.HoldQuiet && (o.Plan.Rounds > 1 || o.Order.Unit.Settled) && !o.Plan.Closer && mood == "retreat" && !o.Order.Unit.Hit && !InSight(active);
                    if (!few && !waits) return true;
                }
                _spared = active; Spared++; _unit = null; _added.Clear();
                if (Note.Length < 200) Note += can ? " | stays without a decision" : " | no time units for a step";
                return false;
            }
            catch (Exception e) { Broken("Needed", e); return true; }
            finally { Spent(start); }
        }

        // ---- nobody gives up a shot that kills ----
        // The game asks "shoot first?" only for shots he could still pay for after the whole way, and stops nobody on the way whose goal has a shot too.
        // So whoever follows a plan is asked before he goes and at every step: a man who very likely goes down now is shot now.

        private static Entity _holding, _asking; // stays or stops for such a shot, until his next pick; asks for his shots himself just now
        private static bool _step, _sure;      // the game asks whether he stops at this step; its search has found one
        private const int STAYS = 4;          // shots for which one unit stays or stops in one turn, so that nothing can go round in circles
        private static int _stays;
        private static bool _turned;           // the bait has looked for his way back
        private static int _stayed;            // attacks he had made when he last stayed for one: if none came of it, he goes

        internal static bool Holds(Entity unit) => _holding != null && Equals(unit, _holding);

        private static bool Obeys(Entity unit) => !_broken && Orders.TryGetValue(unit.ID, out var o) && o.Order.Role != Role.Free && !unit.Has<SuppressedGroup>();

        private static int Made(Entity unit) => unit.HasHistory() ? unit.History().AttackCountThisRound() : 0;

        private static bool Burns(AISystem ai, Address at) => ai.FindLayer<HazardLayer>().Data[at.floor].Matrix[at.ComputeTileIDFloor0()] > 0;

        // The last prefix of the pick: false = he does not go, and the game lets him attack.
        public static bool Hold(Entity active, string mood, ref Status __result)
        {
            if (_spared != null) { _spared = null; __result = Status.Failed; return false; } // no tile was worked out for him: he stays, and may attack
            if (Late || mood != "attack" && mood != "retreat" || !Obeys(active) || _stays >= STAYS || _stayed == Made(active)) return true;
            long start = Stopwatch.GetTimestamp();
            try
            {
                Address at = active.Address().value;
                var ai = active.World.GetSystem<AISystem>();
                if (Burns(ai, at)) return true;
                var men = CombatantAttackAIBehavior.CalcKnownEnemies(active, ai.FindLayer<ContextLayer>().Enemies).ToList();
                if (men.Count == 0) return true;
                _asking = active;
                var shots = GCAISystem.FindAllAttacks(active, at, men, active.World.GetSystem<SightSystem>());
                var best = Kills(active, shots, men).OrderByDescending(Kill).FirstOrDefault();
                if (best == null) return true;
                _stayed = Made(active); _stays++; _holding = active;
                __result = Status.Failed;
                if (Note.Length < 200) Note += $" | stays for a shot that kills ({best.AbilityKey}, {Watch.S(Kill(best) * 100)} %)";
                return false;
            }
            catch (Exception e) { Broken("Hold", e); return true; }
            finally { _asking = null; Spent(start); }
        }

        // What he can pay for now and very likely takes the man out. Not what the game itself counts as a loss, because friends stand there too.
        private static List<BaseConflict> Kills(Entity unit, IEnumerable<BaseConflict> shots, IEnumerable<Entity> men)
        {
            var kills = shots.Where(c => Harms(c) && c.TimeUnits <= unit.TimeUnits().Value && Kill(c) >= TacticsModule.Settings.KeepShot).ToList();
            if (kills.Count == 0) return kills;
            var all = men as List<Entity> ?? men.ToList();
            return kills.Where(c => c is IAIDecisionConflict d && d.ComputeProbableWorth(all) > 0).ToList();
        }

        public static void StepBegins(MovedToReport @event)
        {
            _step = true; _sure = false;
            _stepping = _walking != null && Equals(@event.Actor, _walking) && !_walking.Has<SuppressedGroup>() ? _walking : null;
        }

        public static void Stepped(MovedToReport @event, ref bool __result, ref bool shouldAttack)
        {
            _stepping = null; _step = false; _cut = __result;
            if (!_sure) return;
            _sure = false;
            try
            {
                var unit = @event.Actor;
                if (!__result && !Burns(unit.World.GetSystem<AISystem>(), @event.Next) && _stays < STAYS && _stayed != Made(unit))
                {
                    __result = shouldAttack = true; _stayed = Made(unit); _stays++;
                    if (Note.Length < 200) Note += " | stops for a shot that kills";
                }
                if (__result) _holding = unit;
            }
            catch (Exception e) { Broken("Stepped", e); }
        }

        // Is the tile the game is about to pick one that the plan wants, and one that is worth a shot?
        private static bool WorthTheWay(Entity unit)
        {
            if (_worth.HasValue) return _worth.Value;
            long start = Stopwatch.GetTimestamp();
            _worth = false;
            try
            {
                var best = Watch.Reach == null ? null : Watch.Candidates(unit, _mood, _decision, Watch.Reach).FirstOrDefault();
                var ground = Ground.Read(unit.World.GetSystem<AISystem>());
                if (best == null || ground == null || !Orders.TryGetValue(unit.ID, out var o)) return false;
                _worth = Worth(unit, o.Plan, o.Order, _mood == "attack", best.At, ground);
                return _worth.Value;
            }
            catch (Exception e) { Broken("WorthTheWay", e); return false; }
            finally { Spent(start); }
        }

        internal static bool Worth(Entity unit, Decision plan, Order order, bool attack, Address to) => Ground.Read(unit.World.GetSystem<AISystem>()) is Ground ground && Worth(unit, plan, order, attack, to, ground);

        private static bool Worth(Entity unit, Decision plan, Order order, bool attack, Address to, Ground ground)
        {
            Spot goal = ground.At(to), here = ground.At(unit.Address().value);
            var s = TacticsModule.Settings;
            return !goal.At.Equals(here.At) && Rules.WorthTheWay(plan, order, here.At, goal, Plan.Bias.Of(plan, order, attack, goal, s), Plan.Bias.Of(plan, order, attack, here, s));
        }

        public static void Shots(Entity attacker, Address attackerAddress, IEnumerable<Entity> targets, ref IEnumerable<BaseConflict> __result)
        {
            if (_broken || Orders.Count == 0 || _asking != null) return;
            if (_holding != null && Equals(attacker, _holding))
            {
                // He has stayed for that one shot: not another one now.
                var shots = __result.ToList();
                __result = shots;
                try { var kills = Kills(attacker, shots, targets); if (kills.Count > 0) __result = shots.Where(c => !Harms(c) || kills.Contains(c)).ToList(); }
                catch (Exception e) { Broken("Shots", e); }
                return;
            }
            if (_step && !Late && _stays < STAYS && Obeys(attacker))
            {
                long start = Stopwatch.GetTimestamp();
                var shots = __result.ToList();
                __result = shots;
                try { _sure = Kills(attacker, shots, targets).Count > 0; } // Stepped looks what the game makes of it
                catch (Exception e) { Broken("Shots", e); }
                finally { Spent(start); }
            }
            if (HoldsFire(attacker)) { OnlyKills(attacker, ref __result); return; }
            if (attacker.HasAddress() && attacker.Address().value.Equals(attackerAddress)) BackFirst(attacker, ref __result); // not when he only asks what he could do elsewhere
            if (_picking == null && _stepping == null) return;
            if (!(_stepping != null ? Equals(attacker, _stepping) : Equals(attacker, _picking) && WorthTheWay(attacker))) return;
            var all = __result.ToList(); // the game's own search, it would run through it anyway
            __result = all;
            try
            {
                var kept = all.Where(c => !Harms(c) || Kill(c) >= TacticsModule.Settings.KeepShot).ToList();
                if (kept.Count == all.Count) return;
                __result = kept;
                if (kept.Count > 0) { if (Note.Length < 200) Note += $" | keeps {(kept.Any(Harms) ? "a shot that kills" : "what is no shot")} ({kept[0].AbilityKey}, {Watch.S(kept.Max(Kill) * 100)} %)"; return; }
                Passed++; Tally.Mark(attacker.ID, Tally.SHOT);
                if (Note.Length < 200) Note += $" | passes up a shot (kills with {Watch.S(all.Max(Kill) * 100)} %){(_stepping != null ? " on the way" : "")}";
            }
            catch (Exception e) { __result = all; Broken("Shots", e); }
        }

        // ---- who hides does not shoot ----
        // The game gives everybody who has seen a man lately the mood "attack": tiles to shoot from are worth 20 points and hiding none.
        // Whoever has to stay unseen gets the other mood, in which the plan and cover decide, and his shots are taken from him also at every step on the way.

        private const string HOLDS = " | holds his fire";

        private static Entity _stuck; // from his attack to his next pick
        private static bool _cut;     // his walk has been stopped on the way

        // The game attacks when the pick has left him where he is and when he has come to the end of his walk, without another pick.
        // Who should fall back and has not got away by then shoots after all; not who has stayed or stopped only for a shot that kills.
        public static void AttackComes(GroundCombatBehaviorContext context) { try { Attacks(context.Active); } catch (Exception e) { Broken("AttackComes", e); } }

        private static void Attacks(Entity unit)
        {
            _stuck = null;
            if (_broken || _cut || _holding != null || !Orders.TryGetValue(unit.ID, out var o) || o.Order.Role != Role.Runner || !unit.HasAddress()) return;
            if (!Rules.GotAway(o.Plan, o.Order, TacticsSystem.TileOf(unit.Address().value))) _stuck = unit;
        }

        private static bool HoldsFire(Entity unit)
        {
            if (_broken || Late || _stuck != null && Equals(unit, _stuck) || !Orders.TryGetValue(unit.ID, out var o) || o.Plan.Plan != PlanKind.BaitAndAmbush && o.Plan.Plan != PlanKind.StrikeRear && o.Plan.Plan != PlanKind.FallBack && o.Order.Role != Role.Flanker) return false;
            long start = Stopwatch.GetTimestamp();
            try
            {
                if (!unit.HasAddress() || unit.Has<SuppressedGroup>()) return false;
                IEnumerable<Tile> men = Standing();
                if (unit.HasVisibleCombatants()) // the game leaves bodies in this list
                    men = men.Concat(unit.VisibleCombatants().value.Where(c => c.IsCombatantConscious() && c.HasAddress() && unit.IsHostileTo(c) && !(c.HasRank() && c.Rank().Equals(Rank.Civilian()))).Select(c => TacticsSystem.TileOf(c.Address().value)));
                return Rules.HoldsFire(o.Plan, o.Order, TacticsSystem.TileOf(unit.Address().value), men, o.Order.Unit.Hit || unit.HitPoints().Value < o.Order.Unit.Health, TacticsModule.Settings);
            }
            catch (Exception e) { Broken("HoldsFire", e); return false; }
            finally { Spent(start); }
        }

        public static void Mood(Entity actor, ref string __result)
        {
            _stuck = null; // the mood is asked for the next way: judged anew
            if (__result != "attack" || !HoldsFire(actor)) return;
            try
            {
                if (!actor.HasAILayerFunctions() || !actor.AILayerFunctions().Keys.Any(k => k.Equals("retreat", StringComparison.OrdinalIgnoreCase))) return;
                __result = "retreat";
                if (Note.Length < 200 && !Note.Contains(HOLDS)) Note += HOLDS;
            }
            catch (Exception e) { Broken("Mood", e); }
        }

        private static void OnlyKills(Entity unit, ref IEnumerable<BaseConflict> shots)
        {
            var all = shots.ToList();
            shots = all;
            try
            {
                var kept = all.Where(c => !Harms(c) || Kill(c) >= TacticsModule.Settings.KeepShot).ToList();
                if (kept.Count == all.Count) return;
                shots = kept;
                if (kept.Count == 0) { Passed++; Tally.Mark(unit.ID, Tally.SHOT); }
            }
            catch (Exception e) { Broken("OnlyKills", e); }
        }

        // The bait keeps the time units for his way back; for a shot that kills he may stay.
        private static void BackFirst(Entity unit, ref IEnumerable<BaseConflict> shots)
        {
            if (!Orders.TryGetValue(unit.ID, out var o) || o.Order.Role != Role.Bait || o.Plan.Stage == null || !unit.HasAddress()) return;
            if (!o.Plan.Stage.Back.TryGetValue(TacticsSystem.TileOf(unit.Address().value), out int home) || home == 0) return;
            var all = shots.ToList();
            shots = all;
            try
            {
                float left = unit.TimeUnits().Value - home - Planner.CROUCH; // the game walks nowhere without these
                var kept = all.Where(c => c.TimeUnits <= left || Harms(c) && Kill(c) >= TacticsModule.Settings.KeepShot).ToList();
                if (kept.Count == all.Count) return;
                shots = kept;
                if (Note.Length < 200) Note += $" | keeps {home} TU for the way back";
            }
            catch (Exception e) { Broken("BackFirst", e); }
        }

        // Mind control, a beacon, smoke: what does no damage by itself cannot be judged by it.
        private static bool Harms(BaseConflict c) => (c is FirearmConflict || c is MeleeConflict || c is ThrowingConflict) && c.CalculateDirectDamage() + c.CalculateStunDamage() > 0;

        // By the game's own numbers: chance and count of the shots, damage behind resistance and armour. Death or unconsciousness.
        internal static float Kill(BaseConflict c)
        {
            Entity man = c.Target;
            if (man == null || !man.HasHitPoints()) return 0;
            float direct = SingleTargetDamage.CalculatePostResistanceDamage(c.DamageType, c.CalculateDirectDamage(), man), stun = SingleTargetDamage.CalculatePostResistanceDamage(c.DamageType, c.CalculateStunDamage(), man);
            Entity armour = man.Wearing()?.Value;
            if (armour != null && armour.HasHitPoints())
            {
                float stops = Math.Max(0, armour.HitPoints().Value - Math.Max(0, (c.AbilitySource.ArmourPenetration()?.Value ?? 0) - (armour.ArmourPenetrationReduction()?.Value ?? 0)));
                direct = Math.Max(0, direct - stops); stun = Math.Max(0, stun - stops);
            }
            int shots = c is FirearmConflict ? Math.Max(1, c.Ability.GetNumberOfShots() * Math.Max(1, (int)(c.AbilitySource.Pellets()?.Value ?? 1))) : 1;
            return Rules.KillChance(c.TrueChanceToHit / 100, shots, direct + stun, man.HitPoints().Value - (man.HasStun() ? man.Stun().Value : 0));
        }

        // ---- the bait goes back ----
        // The game ends a unit's turn when it has walked and finds nothing to shoot at. The bait would then stand in the open; so once a turn he is asked anew.

        private static readonly HarmonyLib.AccessTools.FieldRef<CombatantAttackAIBehavior, bool> Again = HarmonyLib.AccessTools.FieldRefAccess<CombatantAttackAIBehavior, bool>("reset");
        private static CombatantAttackAIBehavior _tree;

        public static void Ticks(CombatantAttackAIBehavior __instance) => _tree = __instance;

        public static void AttackBegins(GroundCombatBehaviorContext context, Status __result)
        {
            if (_broken || Orders.Count == 0 || __result != Status.Failed || _tree == null) return;
            try
            {
                var unit = context.Active;
                if (!Orders.TryGetValue(unit.ID, out var o) || o.Order.Role != Role.Bait || o.Order.Shown || !InSight(unit)) return;
                o.Order.Shown = true;
                Notice(unit);
                Again(_tree) = true;
                if (Note.Length < 200) Note += " | has shown himself, goes back";
            }
            catch (Exception e) { Broken("AttackBegins", e); }
        }

        // For the checks: what came of baits, ambushes and ways round in this turn.
        internal static (List<Known> Men, Land Land, List<Entity> Watchers) Scene; // Men: soldiers seen in this round or the last, as the turn began
        internal static int Baits, Shown, Back, Ambush, Raiders, Unseen;
        internal static readonly HashSet<int> Noticed = new HashSet<int>(); // baits whom a man of the other side has really had in his view, for the checks only

        private static void Notice(Entity unit)
        {
            if (Scene.Watchers != null && Scene.Watchers.Any(m => m.HasVisibleCombatants() && m.VisibleCombatants().value.Contains(unit))) Noticed.Add(unit.ID);
        }
        internal static float Rest; // degrees the raiders still have to go, on average

        // Without those who have gone down in this turn.
        private static List<Tile> Standing() => Scene.Men == null ? new List<Tile>() : Scene.Men.Where(k => k.Man.IsCombatantConscious()).Select(k => TacticsSystem.TileOf(k.At)).ToList();

        private static bool InSight(Entity unit)
        {
            Tile at = TacticsSystem.TileOf(unit.Address().value);
            return Scene.Land != null && Standing().Any(m => m.To(at) <= Rules.SIGHT && Scene.Land.Line(m, at));
        }

        internal static void UnitEnds(Entity unit)
        {
            if (!unit.HasAddress() || !Orders.TryGetValue(unit.ID, out var o)) return;
            Tile at = TacticsSystem.TileOf(unit.Address().value);
            switch (o.Order.Role)
            {
                case Role.Bait: Baits++; if (o.Order.Shown) { Shown++; if (!InSight(unit)) Back++; } break;
                case Role.Hidden: if (o.Plan.Way != null && o.Plan.Way.Watched.Contains(at) && !InSight(unit)) Ambush++; break;
                case Role.Flanker when o.Plan.Anchor != null: Note += $" | {Watch.S(Plan.Bias.Angle(o.Plan.Anchor.Value, o.Plan.Looks ?? o.Plan.Base, at))} degrees round #{o.Plan.Target}{(o.Order.Left == null ? "" : o.Order.Left.TryGetValue(at, out int left) ? $", {left} TU to go" : ", off the way")}"; break;
                case Role.Raider: Raiders++; if (!InSight(unit)) Unseen++; Rest += o.Plan.Goal == null ? 0 : (Plan.Bias.Angle(o.Plan.Anchor.Value, o.Plan.Goal.Value, at) - Rest) / Raiders; break;
            }
        }

        // ---- the man they agree on ----

        private static readonly Dictionary<int, List<Known>> _men = new Dictionary<int, List<Known>>(); // by number of the group, best first
        private static Entity _shooter, _man;
        private static float _value;

        internal static bool HasTarget => _man != null;
        internal static bool IsShared(Entity man) => ReferenceEquals(man, _man);

        // What the side knew of him at the start of the turn, not what is true.
        internal sealed class Known { public Entity Man; public Address At; public bool Hurt, Pinned; }

        internal static void Agree(int group, IEnumerable<Known> men) => _men[group] = men.ToList();

        private static readonly Dictionary<int, HashSet<int>> _attackers = new Dictionary<int, HashSet<int>>(); // who has attacked whom in this turn
        private static readonly HashSet<int> _spent = new HashSet<int>(); // men on whom enough others have been already, for the one who decides now

        // Every attack of the computer, just before it happens.
        public static void Strikes(Entity actor, BaseConflict attack)
        {
            try
            {
                if (attack != null && !_broken) Thrown(attack);
                Entity man = attack?.Target;
                if (_broken || Orders.Count == 0 || man == null || actor == null || !TacticsSystem.IsAlien(actor.Controller()?.Value)) return;
                if (!_attackers.TryGetValue(man.ID, out var by)) _attackers[man.ID] = by = new HashSet<int>();
                by.Add(actor.ID);
            }
            catch (Exception e) { Broken("Strikes", e); }
        }

        // Before each decision: who is down makes room for the next, and so does a man whom three others have attacked in this turn.
        public static void Aim(Entity target)
        {
            _shooter = _man = null; _spent.Clear();
            if (_set.HasValue && Equals(target, _setter))
            {
                if (target.HasAddress() && _set.Value.Equals(target.Address().value) && ++_blocked >= 2)
                {
                    Orders.Remove(target.ID); // something stops him at the first step: the game alone, for this turn
                    Note += " | GIVES UP: two walks blocked at the first step";
                }
                _set = null;
            }
            if (_broken || target == null || Orders.Count == 0 || !Orders.TryGetValue(target.ID, out var o) || !_men.TryGetValue(o.Plan.Group.Number, out var men)) return;
            try
            {
                foreach (var a in _attackers) if (a.Value.Count >= Rules.CROWD && Rules.Spent(a.Value.Count - (a.Value.Contains(target.ID) ? 1 : 0), men.Any(m => m.Man.ID == a.Key && TacticsSystem.IsMachine(m.Man)))) _spent.Add(a.Key);
                _shooter = target;
                men = men.Where(m => !_spent.Contains(m.Man.ID)).ToList();
                // Who goes round one of them shoots at him.
                var man = (o.Order.Role == Role.Flanker ? men.FirstOrDefault(m => m.Man.ID == o.Plan.Target && m.Man.IsCombatantConscious()) : null) ?? men.FirstOrDefault(m => m.Man.IsCombatantConscious()); // the game too forgets who is down
                if (man == null) return;
                _value = Rules.Preference(man.Hurt, man.Pinned, Open(man.At, target.Address().value.position, target.World.GetSystem<BoardSystem>().Board), TacticsModule.Settings.Shared);
                _man = man.Man;
            }
            catch (Exception e) { Broken("Aim", e); }
        }

        // No cover on the side from which the shot would come, as CoverLayer looks at it.
        internal static bool Open(Entity man, Entity shooter)
        {
            return Open(man.Address().value, shooter.Address().value.position, man.World.GetSystem<BoardSystem>().Board);
        }

        internal static bool Open(Address at, Vector3 shooter, Board board)
        {
            Vector3 to = shooter - at.position;
            if (to.sqrMagnitude < 0.01f) return true;
            var side = at + Direction.Construct(to.normalized).ToBoardSpace();
            return !side.isValid || (board.AccessRawNatureCacheSegment<Cover>()[side.id] & (int)(Cover.HalfCover | Cover.FullCover)) == 0; // Obstruction lies on nearly every slot: until 1.19.0 nobody was ever without cover
        }

        // Asked for every tile and every enemy, so it only compares.
        public static void Value(Entity attacker, Entity target, ref float __result)
        {
            if (_shooter == null || __result <= 0 || !ReferenceEquals(attacker, _shooter)) return;
            if (ReferenceEquals(target, _man)) __result *= _value;
            else if (_spent.Count > 0 && _spent.Contains(target.ID)) __result *= Rules.SPENT;
        }

        // ---- no patrol ----

        // The game asks this before a unit goes on patrol. Who follows a plan that says where to be decides on a tile instead; without a plan the game goes on as always.
        public static void Patrol(GroundCombatBehaviorContext ctx, ref bool __result)
        {
            if (!__result || _broken || Late || Orders.Count == 0) return;
            try
            {
                if (!Orders.TryGetValue(ctx.Active.ID, out var o) || !TacticsSystem.IsAlien(ctx.Active.Controller()?.Value)) return;
                // Perhaps only one of them has seen the man, the others would walk their patrol beside the fight (seen in the log of s10_1_door). In the opening rounds Poke says nothing about the way there.
                if (o.Order.Role == Role.Free || o.Plan.Plan == PlanKind.Poke && !(o.Plan.Advance && o.Order.Role == Role.Shooter)) return;
                __result = false;
                Kept++; Tally.Mark(ctx.Active.ID, Tally.PATROL);
            }
            catch (Exception e) { Broken("Patrol", e); }
        }
    }
}
