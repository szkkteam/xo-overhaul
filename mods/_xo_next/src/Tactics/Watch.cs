using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Text;
using Artitas;
using Common.AI.BehaviorTrees;
using Common.AI.General;
using Common.Boards;
using Common.Components;
using Common.Mechanics.Factions;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.UI;

namespace XoOverhaul.Tactics
{
    // Clock and notebook of one AI turn. Every hook only reads.
    public static class Watch
    {
        internal sealed class Tile3 { public Address At; public float Score, Bias; public string Parts = ""; }

        internal sealed class Choice
        {
            public string Mood, Outcome;
            public double Ms;
            public Address From;
            public Address? To;
            public int Reachable;
            public Address Vanilla; // what the game would have taken
            public List<Tile3> Best = new List<Tile3>();
        }

        internal sealed class Clock
        {
            public double Decide, Pick, Attack, Step, Start;                 // milliseconds of computing
            public int Decisions, Attacks, Steps;
            public double Normal;                                            // seconds the whole turn would take at normal speed
            public float Moving, Shooting, Waiting;                          // seconds in which something was played, or nothing
            public float Unseen, LongFrame; public int Frames;               // of Moving: while nothing of it is on the screen, in how many frames, the longest one. Few long frames = computing, many short ones = waiting
            public double LongestDecision;
            public readonly Dictionary<string, double> Layers = new Dictionary<string, double>();
            public double Computing => Decide + Pick + Attack + Step + Start;

            public void Add(Clock o)
            {
                Decide += o.Decide; Pick += o.Pick; Attack += o.Attack; Step += o.Step; Start += o.Start;
                Decisions += o.Decisions; Attacks += o.Attacks; Steps += o.Steps;
                Moving += o.Moving; Shooting += o.Shooting; Waiting += o.Waiting; Unseen += o.Unseen; Frames += o.Frames; LongFrame = Math.Max(LongFrame, o.LongFrame);
                LongestDecision = Math.Max(LongestDecision, o.LongestDecision);
                foreach (var l in o.Layers) Layers[l.Key] = (Layers.TryGetValue(l.Key, out double x) ? x : 0) + l.Value;
            }
        }

        internal static bool Trace;
        internal static double Own;                    // milliseconds this module has used in the running turn
        internal static Clock Last;                    // the last alien turn that ended
        internal static int LastUnits, LastGroups;

        private static readonly double MS = 1000.0 / Stopwatch.Frequency;
        private static Entity _unit;
        private static Clock _clock;                   // of the unit that acts, null = no AI turn
        private static Clock _turn;
        private static List<Choice> _choices = new List<Choice>();
        private static Choice _pick;                   // not null while the game picks the tile
        private static List<Position> _reach;
        internal static List<Position> Reach => _reach;
        private static int _units, _frame;
        private static double _msThis, _msBefore;      // computing in this frame and in the one before

        // Milliseconds the game itself has spent on tile decisions in this turn.
        internal static double Deciding => (_turn?.Decide ?? 0) + (_clock?.Decide ?? 0);

        internal static double Normal => _turn?.Normal ?? 0;

        internal static int Decisions => (_turn?.Decisions ?? 0) + (_clock?.Decisions ?? 0);

        internal static void Forget()
        {
            _unit = null; _clock = null; _turn = null; _pick = null; _reach = null; Last = null;
            _choices.Clear();
        }

        // ---- the clock ----

        public static void Begin(out long __state) => __state = Stopwatch.GetTimestamp();

        private static double Since(long start) => (Stopwatch.GetTimestamp() - start) * MS;

        private static double Count(long start)
        {
            double ms = Since(start);
            NewFrame();
            _msThis += ms;
            return ms;
        }

        private static void NewFrame()
        {
            int now = Time.frameCount;
            if (now == _frame) return;
            _msBefore = now == _frame + 1 ? _msThis : 0;
            _msThis = 0;
            _frame = now;
        }

        public static void Decided(Entity target, long __state)
        {
            if (_clock == null || !Equals(target, _unit)) return;
            double ms = Count(__state);
            _clock.Decide += ms; _clock.Decisions++;
            _clock.LongestDecision = Math.Max(_clock.LongestDecision, ms);
        }

        public static void Attacked(long __state) { if (_clock != null) { _clock.Attack += Count(__state); _clock.Attacks++; } }

        public static void Stepped(long __state) { if (_clock != null) { _clock.Step += Count(__state); _clock.Steps++; } }

        public static void Started(long __state) { if (_clock != null) _clock.Start += Count(__state); }

        // Part of a decision (or of the start of a unit), so it is not counted again.
        public static void Layer(KnowledgeLayer __instance, long __state)
        {
            if (_clock == null) return;
            string name = __instance.GetType().Name.Replace("Layer", "");
            _clock.Layers[name] = (_clock.Layers.TryGetValue(name, out double x) ? x : 0) + Since(__state);
        }

        // ---- the pick ----

        public static void PickBegins(Entity active, string mood, out long __state)
        {
            _reach = null;
            _pick = _clock != null && Equals(active, _unit) ? new Choice { Mood = mood, From = active.Address().value } : null;
            __state = Stopwatch.GetTimestamp();
        }

        public static void Reached(List<Position> __result) { if (_pick != null) _reach ??= __result; }

        public static void Going(MoveToActParameters moveParameters)
        {
            if (_pick != null && moveParameters.Target.IsX) _pick.To = moveParameters.Target.X.Destination;
        }

        public static void Picked(Entity active, string mood, DecisionLayer decision, Status __result, long __state)
        {
            var pick = _pick;
            _pick = null;
            if (pick == null || _clock == null) return;
            pick.Ms = Count(__state);
            _clock.Pick += pick.Ms;
            if (!Trace) { _reach = null; return; }
            long own = Stopwatch.GetTimestamp();
            try
            {
                if (_reach != null)
                {
                    pick.Reachable = _reach.Count;
                    var all = Candidates(active, mood, decision, _reach).ToList();
                    foreach (var t in all) t.Bias = Steer.Added(active, t.At);
                    pick.Best = all.Take(3).ToList();
                    pick.Vanilla = all.Count == 0 ? pick.From : all.Aggregate((a, b) => b.Score - b.Bias > a.Score - a.Bias ? b : a).At;
                }
                Address best = pick.Best.Count > 0 ? pick.Best[0].At : pick.From;
                pick.Outcome = __result == Status.Running ? "goes" : Steer.Holds(active) ? "holds" : pick.Best.Count == 0 ? "no tile" : best.Equals(pick.From) ? "stays" : pick.To.HasValue ? "no path" : "shoots first";
                foreach (var t in pick.Best) t.Parts = Parts(active, t);
                _choices.Add(pick);
            }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.Picked", e); }
            _reach = null;
            Own += Since(own);
        }

        // The tiles the game chooses from, best first, by its own rule (PerformMoveToBestTile): reachable, a whole tile, enough time units left to crouch.
        internal static IEnumerable<Tile3> Candidates(Entity unit, string mood, DecisionLayer decision, List<Position> reach) =>
            Tiles(unit, mood, decision, reach).OrderByDescending(t => t.Score); // stable, like the game's "greater than"

        internal static IEnumerable<Tile3> Tiles(Entity unit, string mood, DecisionLayer decision, List<Position> reach)
        {
            float reserve = AttackLayer.CalcReserveTUsForEndOfTurn(unit, mood);
            return reach.Where(p => p.Address.isValid && p.Address.addressType == AddressType.Centre && p.TimeUnitsLeft >= reserve)
                .Select(p => new Tile3 { At = p.Address, Score = decision.Data[p.Address.floor][p.Address.ComputeTileIDFloor0()] });
        }

        // What each weight of the game gave this tile.
        private static string Parts(Entity unit, Tile3 tile)
        {
            var ai = unit.World.GetSystem<AISystem>();
            var parts = new List<(string Name, float Value)>();
            int index = tile.At.ComputeTileIDFloor0(), floor = tile.At.floor;
            foreach (var f in unit.AILayerFunctions()["active"])
            {
                var layers = f.Value.GetLayerTypes().Select(t => ai.FindLayer(t) as TileKnowledgeLayer).ToList();
                parts.Add((f.Key, f.Value.CalcValue(layers.Select(l => l?.Data[floor].Get(index) ?? 0).ToArray(), layers.Select(l => l?.FindRange(floor) ?? default(Vector2)).ToArray(), 0)));
            }
            if (tile.Bias != 0) parts.Add(("PLAN", tile.Bias));
            float rest = tile.Score - parts.Sum(p => p.Value);
            if (Math.Abs(rest) > 0.05f) parts.Add((Math.Abs(rest + parts.Where(p => p.Name == "Ships").Sum(p => p.Value)) < 0.05f ? "Ships taken back" : "not explained", rest));
            return string.Join(" ", parts.Where(p => Math.Abs(p.Value) >= 0.05f).OrderByDescending(p => Math.Abs(p.Value)).Select(p => $"{p.Name} {S(p.Value)}"));
        }

        // ---- the turn ----

        internal static void TurnBegins()
        {
            _turn = new Clock(); _units = 0; Own = 0; _clock = null; _choices.Clear();
        }

        internal static void UnitBegins(Entity unit)
        {
            if (_turn == null) return;
            _unit = unit; _clock = new Clock(); _choices.Clear(); _units++;
        }

        // Seconds of the frame before this one, without its computing.
        internal static void Frame(World world)
        {
            NewFrame();
            if (_turn != null) _turn.Normal += Math.Min(Time.unscaledDeltaTime, _msBefore / 1000) + Math.Max(0, Time.unscaledDeltaTime - _msBefore / 1000) * Math.Max(1, Time.timeScale);
            if (_clock == null) return;
            float seconds = Mathf.Max(0, Time.unscaledDeltaTime - (float)(_msBefore / 1000));
            var acts = world.GetSystem<ActionSystem>().AllActs.Where(a => a.X == ActManager.ActManagerStatus.Running).Select(a => a.Z.GetType().Name).Where(n => !n.StartsWith("CameraTracking") && n != "WaitAct").ToList();
            if (acts.Any(n => Shooting.Any(n.StartsWith))) _clock.Shooting += seconds;
            else if (acts.Count > 0)
            {
                _clock.Moving += seconds;
                if (!world.GetSystem<GroundCombatUIStateSystem>().TryState(out var state) || state != GroundCombatUIState.EnemyPlayingScreenBlocked) return;
                _clock.Unseen += seconds; _clock.Frames++; _clock.LongFrame = Math.Max(_clock.LongFrame, seconds);
            }
            else _clock.Waiting += seconds;
        }
        private static readonly string[] Shooting = { "Ability", "Overwatch", "ResolveConflict", "Reload", "SwitchItem", "InteractItem", "FocusMind", "Berserk", "LifeStatus", "Death" };

        internal static void UnitEnds(Entity unit, int round, string order)
        {
            if (_clock == null || !Equals(unit, _unit)) return;
            _turn.Add(_clock);
            if (Trace)
            {
                var b = new StringBuilder($"[xo] tactics r{round} {NameOf(unit)} {order}");
                int n = 0;
                foreach (var c in _choices)
                {
                    b.Append($" | {++n} {c.Mood}, {c.Reachable} tiles: {T(c.From)} {c.Outcome}{(c.Outcome == "goes" && c.To.HasValue ? " to " + T(c.To.Value) : "")}, best ");
                    if (c.Best.Count > 0 && !c.Vanilla.Equals(c.Best[0].At)) b.Append($"(the game alone: {T(c.Vanilla)}) ");
                    b.Append(string.Join("; ", c.Best.Select(t => $"{T(t.At)} {S(t.Score)} = {t.Parts}")));
                }
                if (n == 0) b.Append(" | no tile decision (patrol, or nothing to do)");
                b.Append(Steer.Note);
                b.Append($" | {Times(_clock)}");
                Overhaul.Log.Error(b.ToString());
            }
            _clock = null; _unit = null;
        }

        internal static void TurnEnds(int round, int groups)
        {
            if (_turn == null) return;
            Last = _turn; LastUnits = _units; LastGroups = groups;
            if (Trace)
            {
                var t = _turn;
                Overhaul.Log.Error($"[xo] tactics r{round} TURN: {_units} units, {t.Decisions} tile decisions, {S(t.Decisions > 0 ? t.Decide / t.Decisions : 0)} ms each, longest {S(t.LongestDecision)} ms | {Times(t)} | planning {S(Steer.Planning)} ms, steering {S(Steer.Ms)} ms, {Steer.Steered} decisions, {Steer.Kept} kept from patrolling, {Steer.Spared} decisions spared, {Steer.Passed} shots passed up, {Steer.Preferred} units with a shared target; writing this {S(Own)} ms");
            }
            _turn = null; _clock = null; _unit = null;
        }

        private static string Times(Clock c) =>
            $"deciding {S(c.Computing)} ms (tiles {S(c.Decide)}, pick {S(c.Pick)}, {c.Attacks} attack searches {S(c.Attack)}, {c.Steps} steps {S(c.Step)}, start {S(c.Start)}), moving {S(c.Moving)} s (unseen {S(c.Unseen)} s in {c.Frames} frames, longest {S(c.LongFrame * 1000)} ms), shooting {S(c.Shooting)} s, waiting {S(c.Waiting)} s" +
            (c.Layers.Count == 0 ? "" : "; layers in ms: " + string.Join(", ", c.Layers.Where(l => l.Value >= 1).OrderByDescending(l => l.Value).Take(8).Select(l => $"{l.Key} {S(l.Value)}")));

        internal static string S(double x) => x.ToString("0.#", CultureInfo.InvariantCulture);

        internal static string T(Address a) => $"({BoardParam.SlotsToTiles(a.i)},{BoardParam.SlotsToTiles(a.j)},{a.floor})";

        internal static string NameOf(Entity unit) => $"{unit.BodyIdentifier()?.species?.value}.{unit.Rank()?.value}#{unit.ID}";
    }
}
