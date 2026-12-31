using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.AI.General;
using Common.Boards;
using Common.Components;
using Common.Mechanics.Factions;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Data.Missions;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.Tactics
{
    // Reads the side at the start of its turn, asks the plain library for groups and plans, and keeps them for this turn only.
    public sealed class TacticsSystem : EventSystem
    {
        private Memory _memory = new Memory();
        private readonly Dictionary<int, string> _orders = new Dictionary<int, string>(); // entity id -> words for the trace
        private int _round, _groups;
        private bool _base;
        internal static List<Decision> Last = new List<Decision>(); // of the last alien turn, for the test commands
        internal static int Quietest;
        private bool _aliens;

        internal static bool IsAlien(Entity player) => player != null && player.Name().Equals(XenonautsConstants.Players.ALIEN);

        [Subscriber]
        public void OnTurn(AITurnStartEvent start)
        {
            try
            {
                _aliens = IsAlien(start.Player);
                if (!_aliens || TacticsModule.Settings == null) return;
                Watch.TurnBegins();
                var clock = Stopwatch.StartNew();
                _round = (int)Math.Round(World.GetMission().Rounds().Value);
                _orders.Clear();
                Steer.Begin();
                _base = World.GetMission().GCStateConfiguration()?.value?.objectiveConfig is BaseAttackObjectiveConfig; // our base: also for those who come later
                var units = (start.Player.Controlling() ?? Enumerable.Empty<Entity>()).Where(u => u.IsCombatantConscious() && u.HasAddress() && u.IsMemberOfOnBoard()).OrderBy(u => u.ID).Select(Read).ToList();
                var enemies = Known(start.Player);
                var land = Terrain.Read(World);
                // Our own dice, so that the rolls of the game stay the same with the module on or off; and the same dice after loading.
                var decisions = Planner.Plan(units, enemies, _round, _memory, TacticsModule.Settings, new Random(units.Aggregate(_round, (h, u) => unchecked(((h * 397 ^ u.Id) * 397 ^ u.At.X) * 397 ^ u.At.Y))), land);
                _groups = decisions.Count;
                Last = decisions; Quietest = _memory.Quietest;
                var men = _known.ToDictionary(e => e.Man.ID);
                foreach (var d in decisions)
                {
                    if (d.Plan == null) continue;
                    foreach (var o in d.Orders) Steer.Orders[o.Unit.Id] = (d, o);
                    Steer.Agree(d.Group.Number, d.Targets.Select(e => men[e.Id]));
                }
                var lately = new HashSet<int>(enemies.Where(e => e.Age < 2 && !e.Harmless).Select(e => e.Id));
                Steer.Scene = (_known.Where(k => lately.Contains(k.Man.ID)).ToList(), land, _known.Select(k => k.Man).ToList());
                Steer.Tally.Begin(units, enemies, decisions);
                Steer.Planned(clock.Elapsed.TotalMilliseconds);
                Watch.Own += clock.Elapsed.TotalMilliseconds;
                if (Watch.Trace) Write(units, enemies, decisions, clock.Elapsed.TotalMilliseconds);
            }
            catch (Exception e) { _memory = new Memory(); Steer.Failed(); Overhaul.ErrorOnce("tactics.turn", e); }
        }

        private void Write(List<Unit> units, List<Enemy> enemies, List<Decision> decisions, double ms)
        {
            foreach (var u in units) _orders[u.Id] = u.Bound != null ? "bound: " + u.Bound : "alone";
            foreach (var d in decisions)
            {
                foreach (var m in d.Group.Members) _orders[m.Id] = $"g{d.Group.Number} no plan ({d.Why})";
                foreach (var o in d.Orders) _orders[o.Unit.Id] = $"g{d.Group.Number} {d.Plan} {o.Role}{(o.Role == Role.Runner && !o.Flees ? " (no way out)" : o.Role == Role.Joiner && d.Path.TryGetValue(o.Unit.At, out int off) ? $" ({off} TU to {d.Anchor})" : o.Left != null ? $" ({o.Left[o.Unit.At]} TU to go round #{d.Target})" : "")} turn {o.Turn}";
                Overhaul.Log.Error($"[xo] tactics r{_round} g{d.Group.Number} lead {d.Group.Leader.Kind}#{d.Group.Leader.Id} at {d.Group.Leader.At}, {d.Group.Members.Count} units: {(d.Plan == null ? $"no plan ({d.Why})" : $"{d.Plan} ({Watch.S(d.Weight * 100)} % of {d.Fitting}, {d.Why}, round {d.Rounds}{(d.Going ? ", RUSH" : "")}{(d.Closer ? ", comes nearer" : d.AtHome ? ", in their ship" : "")})")}, anchor {d.Anchor}{(d.Way != null ? $", corner {d.Way.Mouth} seen from {d.Way.Watched.Count} tiles" : "")}{(d.Goal != null ? $", behind them {d.Goal}" : "")}, shared target {(d.Plan == null || d.Targets.Count == 0 ? "none" : "#" + d.Targets[0].Id)}, {string.Join(", ", d.Orders.Select(o => $"#{o.Unit.Id} {o.Role}"))}");
            }
            Overhaul.Log.Error($"[xo] tactics r{_round} {units.Count} aliens, {units.Count(u => u.Bound != null)} bound, {decisions.Count} groups, {enemies.Count} enemies known (rounds ago: {string.Join(" ", enemies.Select(e => e.Age))}), {Watch.S(ms)} ms");
        }

        private Unit Read(Entity u)
        {
            Address at = u.Address().value;
            var body = u.BodyIdentifier();
            return new Unit
            {
                Id = u.ID,
                Species = body?.species?.value ?? "",
                Rank = u.Rank()?.value ?? "",
                At = TileOf(at),
                Health = u.HitPoints().Value,
                HealthMax = Math.Max(1, u.HitPoints().Maximum),
                TimeUnits = u.TimeUnits().Value,
                TimeUnitsMax = u.TimeUnits().Maximum,
                Machine = IsMachine(u),
                Melee = GCAISystem.IsMelee(u),
                Armed = u.WeaponsInHands().Any(),
                Pinned = u.Has<SuppressedGroup>(),
                Beacon = u.HasInventorySlots() && u.InventorySlots().GetInventory().Any(i => Strikes.Strike.Same(Strikes.Strike.FileOf(i), Strikes.Strike.BEACON)),
                Bound = _storm ? "storm" : Opening.OpeningModule.Busy(u) ? "story" : BoundBy(u),
                Reaches = Once(id => Reaches(u, id)),
                Home = Terrain.IsHome(World, TileOf(at)),
                Settled = _round <= 1 && Opening.OpeningModule.Placed.Contains(u.ID),
                Searching = _base || u.HasAITactics() && u.AITactics().Overlaps(AITacticsComponent.AI_SEARCH_BASE),
            };
        }

        private static Func<int, bool> Once(Func<int, bool> ask)
        {
            var known = new Dictionary<int, bool>();
            return id => known.TryGetValue(id, out bool yes) ? yes : known[id] = ask(id);
        }

        // A gun in his hands that he can fire now, at a man seen this round, in range and in his own line of sight. A poor chance is enough: it still suppresses.
        private bool Reaches(Entity u, int id)
        {
            var man = _known.FirstOrDefault(k => k.Man.ID == id);
            if (man == null || u.Has<SuppressedGroup>()) return false;
            float far = u.Address().value.EuclidTileDistanceTo(man.At);
            if (!World.GetSystem<SightSystem>().CalculateIsAddressVisibleFor(u, u.Address().value, Direction.North, u.HasVisionRange() ? u.VisionRange().Value : 0, 360, man.At)) return false;
            // The game fills an alien's magazine whenever it looks for his shots; here it is only a question, so what was in it is put back.
            var magazines = u.WeaponsInHands().Where(w => w.HasLoadedAmmo()).Select(w => ((Entity)w.LoadedAmmo()).Shots()).Where(x => x != null).Select(x => (Shots: x, Was: x.Value)).ToList();
            try { return u.FindAllCastableAttacks(silentReload: true, inHandItemsOnly: true).Any(c => c is FirearmConflict && (!c.AbilitySource.HasLongRange() || far <= c.AbilitySource.LongRange().Value)); }
            finally { foreach (var m in magazines) m.Shots.Value = m.Was; }
        }

        private static readonly string[] Machines = { "andron", "drone", "servitor", "mechanical", "mentarch" }; // as in andronx.json

        internal static bool IsMachine(Entity u) => u.BodyIdentifier()?.species is var s && s != null && Machines.Contains(s.value);

        // Units that have a task of their own.
        private static string BoundBy(Entity u)
        {
            if (u.HasOwner() && u.HasController() && !Equals(u.Owner().Value, u.Controller().Value)) return "controlled";
            if (!u.HasGCCombatantMeta() || !u.GCCombatantMeta().CanMove()) return "cannot move";
            if (u.HasAIObjectives() && u.AIObjectives().Count > 0) return "objective";
            if (u.HasAITactics() && (u.AITactics().IsGotoEnemySpawnZone() || u.AITactics().IsGotoEvacuationArea())) return "mission task";
            return Enemies.AndronxSystem.IsDown(u) ? "shut down" : null;
        }

        // Only what the side has seen itself, where it believes them to be.
        private readonly List<Steer.Known> _known = new List<Steer.Known>();

        private List<Enemy> Known(Entity player)
        {
            var board = World.GetSystem<AIBlackboardSystem>();
            _known.Clear();
            return board.GetKnownEnemies(player).Distinct().Where(e => e.HasAddress()).OrderBy(e => e.ID).Select(e =>
            {
                var at = board.GetBelievedAddressWithAge(player, e);
                bool fresh = at.Item2 <= 0;
                var known = new Steer.Known { Man = e, At = at.Item1, Hurt = fresh && e.HitPoints().Value < 0.7f * e.HitPoints().Maximum, Pinned = fresh && e.Has<SuppressedGroup>() };
                _known.Add(known);
                // Where a man looks whom they have in sight is plain to them; the game's own AI goes by the same view (EnemyLOSLayer).
                var view = fresh ? e.FieldOfView() : null;
                Func<Tile, bool> sees = null;
                if (view != null && !view.IsDirty && view.array != null) { var param = at.Item1.boardParam; sees = t => view.array[param.GetTileIndex(t.Floor, t.X, t.Y)]; }
                Func<(float, float)?> front = null;
                if (fresh) front = () => { if (!e.IsCombatantConscious() || !e.HasTransformation()) return null; var f = e.Transformation().rotation * UnityEngine.Vector3.forward; return (f.x, f.z); };
                return new Enemy { Sees = sees, Front = front, Id = e.ID, At = TileOf(at.Item1), Age = Math.Max(0, at.Item2), Machine = IsMachine(e), Harmless = e.HasRank() && e.Rank().Equals(Rank.Civilian()),
                    Hurt = known.Hurt, Pinned = known.Pinned };
            }).ToList();
        }

        internal static Tile TileOf(Address a) => new Tile(BoardParam.SlotsToTiles(a.i), BoardParam.SlotsToTiles(a.j), a.floor);

        // A kill counts for a plan only when one of them saw the man go down.
        [Subscriber]
        public void OnDeath(CombatantDeathReport report) => Down(report.Actor, false);

        [Subscriber]
        public void OnFall(CombatantLifecycleEvent report) { if (report.Status == LifeStatusComponent.Status.Unconscious) Down(report.Target, true); }

        // There is no word before he loses consciousness, and then nobody may have him in his list any more: the free line decides.
        private void Down(Entity man, bool line)
        {
            try
            {
                if (TacticsModule.Settings == null || man == null || TacticsSystem.IsAlien(man.Controller()?.Value)) return;
                var aliens = (World.GetPlayer(XenonautsConstants.Players.ALIEN)?.Controlling() ?? Enumerable.Empty<Entity>()).Where(a => a.IsCombatantConscious() && a.HasAddress()).ToList();
                if (line && man.HasAddress()) Terrain.Read(World);
                if (aliens.Any(a => a.HasVisibleCombatants() && a.VisibleCombatants().value.Contains(man)
                    || line && man.HasAddress() && TileOf(a.Address().value).To(TileOf(man.Address().value)) <= Rules.SIGHT && Terrain.Line(TileOf(a.Address().value), TileOf(man.Address().value)))) _memory.Fallen.Add(man.ID);
            }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.Down", e); }
        }

        // The storm on the mainframe (UOO-1 bridge): from this word on GCTeamCoordinatorSystem sends every alien there, so nobody holds, hides or falls back. It takes the word back in the same way.
        private bool _storm;

        [Subscriber]
        public void OnStorm(EntityProximityCommand command)
        {
            try
            {
                if (!IsAlien(command.AIPlayer)) return;
                bool storm = GCTeamCoordinatorSystem.CalcMinimumNumCombatantsToNotTriggerProx(command.NumberOfCombatants, command.CompOp).IsSet;
                if (storm == _storm) return;
                _storm = storm;
                if (storm) Steer.Orders.Clear(); // also in the middle of their turn
                if (Watch.Trace) Overhaul.Log.Error($"[xo] tactics: the game {(storm ? "sends all aliens to" : "calls them back from")} {command.EntityName}");
            }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.OnStorm", e); }
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnUnit(AICharacterStartedTurnEvent start) 
        {
            if (!_aliens) return;
            Watch.UnitBegins(start.Target);
            Steer.UnitBegins(start.Target);
            if (Steer.HasTarget) Steer.Preferred++;
        }

        [Subscriber]
        public void OnUnitDone(AICharacterEndedTurnEvent end)
        {
            try { if (_aliens) Steer.UnitEnds(end.Target); }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.unitEnds", e); }
            try { if (_aliens) Watch.UnitEnds(end.Target, _round, _orders.TryGetValue(end.Target.ID, out string order) ? order : "new"); }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.unit", e); }
        }

        [Subscriber]
        public void OnTurnDone(AITurnEndEvent end)
        {
            try { if (_aliens) foreach (var u in World.GetPlayer(XenonautsConstants.Players.ALIEN)?.Controlling() ?? Enumerable.Empty<Entity>()) if (u.IsCombatantConscious() && u.HasAddress() && _memory.Stood.ContainsKey(u.ID)) _memory.Stood[u.ID] = TileOf(u.Address().value); }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.stood", e); }
            try { if (_aliens) { Steer.TurnEnds(_round); Watch.TurnEnds(_round, _groups); } }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.end", e); }
            _aliens = false;
            Steer.Orders.Clear();
            Steer.UnitBegins(null);
        }

        [Subscriber]
        public void Tick(DeltaTimeEvent time)
        {
            try { if (_aliens) Watch.Frame(World); }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.tick", e); }
        }
    }
}
