using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.FSM.Systems;
using Common.Mechanics.Factions;
using Common.UI.Toasts;
using HarmonyLib;
using RSG;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Data;

namespace XoOverhaul.Enemies
{
    // Alien turn 2, 5, 8 ... : the Caller spends his turn channelling. The camera shows him.
    // Alien turn 3, 6, 9 ... : if he is still conscious, on the alien side and not suppressed, two units appear.
    // The game brings its own waves in at the end of RoundBegin. If the arrival fails in the alien turn, it is tried once
    // more at that point, and if that fails too, this Caller never calls again.
    // Whoever finds no free tile comes in a later round, at that same point (WAITING). Nothing waits for him: the units
    // that are not on the map are no objective, and the mission ends without them.
    public class CallerSystem : EventSystem
    {
        internal static readonly System.Reflection.MethodInfo SpawnMethod = AccessTools.DeclaredMethod(typeof(ReinforcementsSystem), "SpawnCombatant");

        private Family _combatants;
        private readonly HashSet<Entity> _suppressed = new HashSet<Entity>();
        private bool _spawnFailed;

        public override void OnInitialize()
        {
            base.OnInitialize();
            _combatants = World.RegisterFamily(Matcher.All<BodyIdentifierComponent, LifeStatusComponent, ControllerLink, AddressComponent>());
        }

        // The game lifts the suppression of a side in the last step of this phase, so it is looked up in the first.
        [Subscriber]
        public void OnTurnBegin(PhaseStepReport<GCPhases.TurnBegin, Steps.Begin> report)
        {
            try
            {
                _suppressed.Clear();
                if (IsAlien(Owner(report))) _suppressed.UnionWith(Callers().Where(c => c.IsMemberOfSuppressed()));
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.OnTurnBegin", e); }
        }

        [Subscriber]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report)
        {
            try
            {
                if (!IsAlien(Owner(report))) return;
                foreach (var caller in Callers()) report.AddPromise(() => Guarded("turn", () => TakeTurn(caller)));
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.OnTurnReady", e); }
        }

        [Subscriber]
        public void OnRound(PhaseStepReport<GCPhases.RoundBegin, Steps.End> report)
        {
            try
            {
                foreach (var caller in WithUnits().Where(c => CallerStore.Read(c, CallerStore.LATE) > 0 || CallerStore.Read(c, CallerStore.WAITING) > 0))
                    report.AddPromise(() => Guarded("late", () => ArriveLate(caller)));
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.OnRound", e); }
        }

        private static Entity Owner(IPhaseStepReport report) => report.GetParameter0<GCTurnParameters>().TurnOwner;

        private static bool IsAlien(Entity player) => player.Name().Equals(XenonautsConstants.Players.ALIEN);

        private List<Entity> Callers() => WithUnits().Where(c => CallerStore.Read(c, CallerStore.CALLS) < CallerModule.Config.MaxCalls).ToList();

        private List<Entity> WithUnits() => _combatants.Where(c => CanCall(c) && CallerHooks.IsKind(c, CallerModule.Config.Caller)
            && CallerStore.Left(c.HasHistory() ? c.History() : null) > 0).ToList();

        // Dead, stunned, or controlled by the player: no.
        private static bool CanCall(Entity caller) => caller.IsAlive() && caller.IsCombatantConsciousOnBoard() && caller.IsLinkedToController(XenonautsConstants.Players.ALIEN);

        // A failed step must never hold up the turn.
        private static IPromise Guarded(string site, Func<IPromise> step)
        {
            try { return step() ?? Promise.Resolved(); }
            catch (Exception e) { Overhaul.ErrorOnce("caller." + site, e); return Promise.Resolved(); }
        }

        private static IPromise Sequence(string site, params Func<IPromise>[] steps) =>
            Promise.Sequence(steps.Select((s, i) => (Func<IPromise>)(() => Guarded(site + "." + i, s))));

        private IPromise TakeTurn(Entity caller)
        {
            if (!CanCall(caller)) return null;
            int round = (int)Math.Round(World.GetMission().Rounds().Value), every = CallerModule.Config.Every;
            int channelled = CallerStore.Read(caller, CallerStore.CHANNEL);
            bool suppressed = _suppressed.Contains(caller);
            if (channelled > 0)
            {
                CallerStore.Write(caller, (CallerStore.CHANNEL, 0));
                if (channelled == round - 1) return suppressed ? Broken(caller) : Arrive(caller, true);
            }
            return !suppressed && round % every == every - 1 ? Channel(caller, round) : null;
        }

        // ---- the turn before ----

        private IPromise Channel(Entity caller, int round)
        {
            caller.TimeUnitsToMinimum(); // he does nothing else, and has nothing left for reaction fire
            CallerStore.Write(caller, (CallerStore.CHANNEL, round));
            return Sequence("channel",
                () => Pan(caller.Address().value),
                () =>
                {
                    Reveal(new List<Entity> { caller });
                    World.HandleEvent(new MessageTickerCommand(caller, "<color=\"purple\">Channelling</color>"));
                    Toast($"{caller.Name().value} is calling for help. Kill, stun or suppress it before its next turn.");
                    return World.WaitFor(2.5f);
                });
        }

        private IPromise Broken(Entity caller)
        {
            World.HandleEvent(new MessageTickerCommand(caller, "<color=\"white\">Call broken</color>"));
            Toast($"{caller.Name().value} is suppressed. Nobody answers its call.");
            return null;
        }

        // ---- the arrival ----

        private IPromise ArriveLate(Entity caller)
        {
            bool again = CallerStore.Read(caller, CallerStore.LATE) > 0;
            if (again) CallerStore.Write(caller, (CallerStore.LATE, 0));
            if (!CanCall(caller)) return null;
            var shown = Arrive(caller, again);
            if (_spawnFailed) CallerStore.Write(caller, (CallerStore.LATE, 0), (CallerStore.WAITING, 0), (CallerStore.CALLS, CallerModule.Config.MaxCalls));
            return shown;
        }

        // called: those of a call, and whoever still waits. Else only the waiting ones.
        private IPromise Arrive(Entity caller, bool called)
        {
            _spawnFailed = false;
            var cfg = CallerModule.Config;
            int waited = CallerStore.Read(caller, CallerStore.WAITING);
            int wanted = Math.Min(waited + (called ? cfg.PerCall : 0), CallerStore.Left(caller.History()));
            var arrived = BringIn(wanted, () => FreeTiles(caller.Address().value, cfg.Within), tile => SpawnNext(caller, tile), out int waiting);
            bool late = arrived.Count == 0 && _spawnFailed;
            if (late) waiting = waited; // LATE makes the whole call again, so its own men do not wait as well
            if (waiting != waited) CallerStore.Write(caller, (CallerStore.WAITING, waiting));
            if (waiting > waited) Overhaul.Log.Error($"[xo] caller: no free tile for {waiting} of {wanted} units, they come in a later round");
            if (late) CallerStore.Write(caller, (CallerStore.LATE, 1));
            else if (called && arrived.Count + waiting > 0) CallerStore.Write(caller, (CallerStore.CALLS, CallerStore.Read(caller, CallerStore.CALLS) + 1));
            if (arrived.Count == 0)
            {
                if (late || waiting == 0) Overhaul.Log.Error("[xo] caller: nobody could be brought in");
                return null;
            }
            // From here on they are on the map. If one of the steps fails, only the show is missing.
            var places = arrived.Select(u => u.Address().value).ToList();
            foreach (var unit in arrived) ReinforcementsSystem.ShowActor(unit, false);
            return Sequence("arrive",
                () => Pan(places[0]),
                () =>
                {
                    SightSystem.RevealAddressesToPlayer(World, Player(), places, 1f);
                    World.HandleEvent(new SpawnFXEvent(FXTrigger.FXType.Teleport, places));
                    return World.WaitFor(0.4f);
                },
                () =>
                {
                    Reveal(arrived);
                    foreach (var unit in arrived) if (unit.HasHistory()) unit.History().StartReinforcementMoveCount(); // their first step is seen
                    Toast(arrived.Count == 1 ? "An alien answers the call." : arrived.Count + " aliens answer the call.");
                    return World.WaitFor(1.5f);
                });
        }

        // One after the other, and the free tiles are looked up again for each: the one before him stands on one now. No tile is
        // used twice, whatever the list says. waiting: so many found no tile, or the game did not put them on theirs.
        internal static List<Entity> BringIn(int wanted, Func<List<Address>> free, Func<Address, Entity> spawn, out int waiting)
        {
            waiting = 0;
            var arrived = new List<Entity>();
            var used = new HashSet<Address>();
            while (arrived.Count < wanted)
            {
                var tiles = free().Where(a => !used.Contains(a)).ToList();
                if (tiles.Count == 0) { waiting = wanted - arrived.Count; break; }
                used.Add(tiles[0]);
                var unit = spawn(tiles[0]);
                if (unit == null) { waiting = wanted - arrived.Count; break; }
                arrived.Add(unit);
            }
            return arrived;
        }

        // The first kind that still has somebody and can be brought in.
        private Entity SpawnNext(Entity caller, Address tile)
        {
            foreach (var kind in CallerModule.Config.From)
            {
                int left = CallerStore.Read(caller, CallerStore.LEFT + kind.Key);
                var unit = left > 0 ? Spawn(caller, kind, tile) : null;
                if (unit == null) continue;
                CallerStore.Write(caller, (CallerStore.LEFT + kind.Key, left - 1));
                return unit;
            }
            return null;
        }

        // The game's own way to bring in one reinforcement (equipment, half of the time units), on a tile of our choice.
        private Entity Spawn(Entity caller, UnitKind kind, Address tile)
        {
            var region = caller.OriginalSpawnPoint()?.SpawnRegion ?? World.FindGroup<SpawnPointsGroup>().First();
            var target = (SpawnTarget)CallerModule.Config.SpawnTarget;
            var producer = new CombatantProducer
            {
                species = Species.Find(kind.Species),
                rank = Rank.Find(kind.Rank),
                spawnRegionTarget = target,
                loadout = new Optional<IReference<ITemplateProducer>>(Reference.Live<ITemplateProducer>(new SingleTemplateProducer
                {
                    value = AssetReference.Asset<Template>(kind.Loadout, GameScreens.Strategy),
                })),
            };
            var allotment = new GroundCombatInitialization.SpawnRegionAllotment
            {
                SpawnPoint = new SpawnPointComponent { Number = 1, Player = XenonautsConstants.Players.ALIEN, Target = SpawnTarget.ANY },
                SpawnRegion = region,
                RemainingOptions = new List<Address> { tile },
            };
            GroundCombatInitialization.GenerateSpawnPointRestrictions anywhere = (player, unit, template) => new[] { new SpawnPointComponent() };
            Optional<Entity> campaign = World.GetSystem<CampaignLogicSystem>().Campaign;
            var config = AssetReference.ContentManager.GetConfig();
            var rule = config.loadingRule;
            var before = new HashSet<Entity>(Units());
            try
            {
                config.loadingRule = LoadingRule.Immediate;
                return ((List<Entity>)SpawnMethod.Invoke(World.GetSystem<ReinforcementsSystem>(), new object[]
                {
                    Reference.Live<ITemplateProducer>(producer), World.GetMission(), World.GetPlayer(XenonautsConstants.Players.ALIEN), campaign,
                    new List<GroundCombatInitialization.SpawnRegionAllotment> { allotment }, anywhere, false,
                })).FirstOrDefault();
            }
            catch (Exception e)
            {
                Overhaul.ErrorOnce("caller.Spawn " + kind.Key, e);
                _spawnFailed = true;
                // It broke off half way. A unit that already stands on the map counts as arrived; it is not brought in twice.
                return CleanUp(before);
            }
            finally { config.loadingRule = rule; }
        }

        // Combatants, and the temporary strategy actors the game makes them from.
        private IEnumerable<Entity> Units() => World.FindAllEntitiesMatching(Matcher.All<BodyIdentifierComponent>())
            .Concat(World.FindAllEntitiesMatching(Matcher.All<CombatantsGroup>())).Distinct();

        // Nothing half finished may stay: at the end of the mission the game looks for the owner of every combatant, and
        // for the soldier behind every GUIDReference. Returns the unit that is complete enough to stay, if there is one.
        private Entity CleanUp(HashSet<Entity> before)
        {
            Entity arrived = null;
            foreach (var unit in Units().Where(u => !before.Contains(u)).ToList())
            {
                try
                {
                    if (unit.HasGUIDReference()) unit.RemoveGUIDReference();
                    if (arrived == null && unit.IsMemberOfCombatants() && unit.Owner()?.Value != null && unit.Controller()?.Value != null
                        && unit.GameObject()?.value != null && unit.HasAddress() && unit.IsCombatantConsciousOnBoard()) arrived = unit;
                    else InventorySystem.DeleteInventory(unit); // no death: LifeStatusSystem ignores units that are being deleted
                }
                catch (Exception e) { Overhaul.ErrorOnce("caller.CleanUp", e); }
            }
            return arrived;
        }

        // Tiles he can see come first, so that nobody appears behind the wall next to him.
        private List<Address> FreeTiles(Address centre, int radius)
        {
            var board = World.GetSystem<BoardSystem>().Board;
            var sight = new LineOfSight(World.GetSystem<GCBoardSystem>().Probe);
            return Tiles(centre, radius, a => BigMachines.Machines.TileIsFree(board, a) && GCFallingSystem.IsWalkableFloor(board, a), a => sight.CanSee(centre, a, 360f));
        }

        // Distinct, because the game's circle names every tile of the row through its centre twice: until 1.17.10 the two men of
        // a call mostly got the same one, the tile next to him in that row.
        internal static List<Address> Tiles(Address centre, int radius, Func<Address, bool> free, Func<Address, bool> seen) =>
            centre.ConstructTileFilledCircleInt(radius).Distinct().Where(a => !a.Equals(centre) && free(a))
                .OrderBy(a => seen(a) ? 0 : 1).ThenBy(a => a.EuclidTileDistanceTo(centre)).ToList();

        // ---- what the player sees ----

        private Entity Player() => World.GetPlayer(XenonautsConstants.Players.XENONAUT);

        private IPromise Pan(Address to)
        {
            World.HandleEvent(new MoveToCameraCommand(to.position, 0.5f));
            return World.WaitFor(0.5f);
        }

        private void Toast(string text) => World.QueueEvent(new ShowToastCommand(text, Constants.DEFAULT_TOAST_LIFETIME));

        // As a vanilla reinforcement wave does it. Units out of sight disappear again when the player's turn begins.
        private void Reveal(List<Entity> units)
        {
            var player = Player();
            SightSystem.RevealAddressesToPlayer(World, player, units.Select(u => u.Address().value).ToList(), 1f);
            foreach (var unit in units) ReinforcementsSystem.ShowActor(unit, true);
            var visible = new HashSet<Entity>(player.HasVisibleCombatants() ? player.VisibleCombatants() : Enumerable.Empty<Entity>());
            visible.UnionWith(units);
            player.AddVisibleCombatants(visible);
            player.AddVisibleCombatantsAccumulator(new HashSet<Entity>(visible));
        }
    }
}
