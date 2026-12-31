using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using Artitas;
using Common;
using Artitas.Components;
using Artitas.Utils;
using Common.AI.Pathfinding;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.DataStructures;
using HarmonyLib;
using Xenonauts.GroundCombat.Abilities;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Factories;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.BigMachines
{
    // A unit on 3x3 tiles. The board already knows larger footprints; missing are pathfinding, reach, crushing and claims.
    // Every hook asks Machines.IsBig first and leaves all other units to the game.
    internal sealed class SizeModule : Part
    {
        public override string Name => "size";

        protected override string Start(Harmony h)
        {
            Type t = typeof(SizeHooks);
            HarmonyMethod Hook(string name) => new HarmonyMethod(t, name);
            h.Patch(Method(typeof(BoardSystem), "CreateAndAttachFootprint"), prefix: Hook(nameof(SizeHooks.FootprintPrefix)));
            foreach (string search in new[] { "PathPosition", "PathAddress", "Reachable" })
                h.Patch(Method(typeof(PathingSystem), search), prefix: Hook(nameof(SizeHooks.SearchPrefix)), finalizer: Hook(nameof(SizeHooks.SearchFinalizer)));
            h.Patch(Method(typeof(PathingSystem), "PositionContext"), prefix: Hook(nameof(SizeHooks.ContextPrefix)), postfix: Hook(nameof(SizeHooks.PositionContextPostfix)));
            h.Patch(Method(typeof(PathingSystem), "AddressContext"), prefix: Hook(nameof(SizeHooks.ContextPrefix)), postfix: Hook(nameof(SizeHooks.AddressContextPostfix)));
            h.Patch(Method(typeof(MeleeConflict), "ComputeTargetIsWithinRange"), postfix: Hook(nameof(SizeHooks.MeleeRangePostfix)));
            h.Patch(Method(typeof(MoveAnimationAct), "TryRequestNewResources"), postfix: Hook(nameof(SizeHooks.ClaimPostfix)));
            SizeHooks.Check();
            return "3x3 tiles, straight moves only";
        }

        public override void OnMission(World world)
        {
            SizeHooks.OffBoard.Clear();
            Violations = 0; Crushed = 0; Stops = 0; LastViolation = null;
        }

        // Counted for the log and for whoever asks.
        internal static int Violations, Crushed, Stops;
        internal static string LastViolation;

        // Can a big machine stand with its middle here? Its own tiles must be off the board. seen: null = all is known.
        // squad: our own standing soldiers do not count, they can step aside. Another big machine does, it may have no room to.
        // later: nor do shut doors and other people, enemies too: the squad opens and clears the way for him.
        internal static bool Fits(Board board, Address middle, bool crush, FieldOfViewAccumulatorComponent seen = null, bool squad = false, bool later = false)
        {
            foreach (Address a in Machines.Square(middle))
            {
                if (!a.isValid) return false;
                if (seen != null && !seen.GetValue(a)) continue;
                if (board.IsAnySet(a, Pathing.BlockingIfNotCrushable) && !(crush && CanCrush(board, a)) && !((squad || later) && OnlyUnits(board, a, squad, later)) && !(later && IsShutDoor(board, a))) return false;
                if (board.IsAnySet(a, Pathing.Teleporter | Pathing.Staircase | Pathing.FloorTransition)) return false;
                if (a.addressType == AddressType.Centre && !board.IsAnySet(a, Pathing.Walkable)) return false;
            }
            return true;
        }

        // The rule of PathingSystem.HasObstructingDoor.
        internal static bool IsShutDoor(Board board, Address a) =>
            board.IsAllSet(a, Pathing.Impassable | Pathing.Interactable) &&
            board.GetSlot(a).GetEntity(e => e.HasPathing() && e.Pathing().Has(Pathing.Impassable) && !e.HasDoorState()) == null;

        // Only people who can walk away or be shot: of the squad, of anybody else. Never a machine of nine tiles.
        private static bool OnlyUnits(Board board, Address a, bool squad, bool others)
        {
            var solid = board.GetSlot(a).GetEntities(e => e.HasPathing() && e.Pathing().Overlaps(Pathing.BlockingIfNotCrushable)).ToList();
            return solid.Count > 0 && solid.All(e => e.IsMemberOfCombatants() && !Machines.HasMark(e) && e.IsCombatantConscious() && e.HasController() && (e.Controller().Value.Equals(Machines.Player) ? squad : others));
        }

        // The rule of PathingSystem.CanCrushOnSlot for the units of the player.
        private static bool CanCrush(Board board, Address a) =>
            board.IsAnySet(a, GameLogic.Crushable) &&
            board.GetSlot(a).GetEntities(e => e.HasPathing() && e.Pathing().Overlaps(Pathing.BlockingIfNotCrushable)).All(e => e.GameLogic()?.Overlaps(GameLogic.Crushable) ?? false);

        // The game crushes what lies under the middle. This does the same for the whole new square, by the same rules (DamageSystem).
        internal void Crush(MovingToReport report)
        {
            if (!Live || !Machines.IsBig(report.Actor) || report.Current.Equals(report.Next)) return;
            try
            {
                var board = Machines.Board;
                bool crush = report.Actor.GCCombatantMeta().CanCrush(report.Actor);
                var hit = new List<Entity>();
                var fragile = new List<Entity>();
                foreach (Address a in Machines.Square(report.Next))
                {
                    if (!a.isValid || Machines.InSquare(report.Current, a)) continue;
                    foreach (Entity e in board.GetSlot(a).GetEntities())
                    {
                        if (e.Equals(report.Actor) || !e.HasHitPoints() || !e.HasGameLogic()) continue;
                        if (e.GameLogic().Overlaps(crush ? GameLogic.Crushable | GameLogic.DestroyOnInteract : GameLogic.DestroyOnInteract)) { if (!e.HitPoints().AtMinimum() && !hit.Contains(e)) hit.Add(e); }
                        else if (e.GameLogic().IsFragile && e.HitPoints().AtMaximum() && !fragile.Contains(e)) fragile.Add(e);
                    }
                }
                foreach (Entity e in hit) e.HitPointsToMinimum();
                foreach (Entity e in fragile) e.DeltaHitPoints(-1f);
                Crushed += hit.Count;
                if (hit.Count == 0) return;
                Say($"crushed {hit.Count} things on the way to {report.Next.ToTileString()}");
                PuppetModule.Of(report.Actor)?.Clips?.Stomp(); // played when he stands again
            }
            catch (Exception e) { Fail("crush", e); }
        }

        // After every step: is he where he may be? Only counts, so that a test can ask.
        internal void Arrived(MovedToReport report)
        {
            if (!Live || !Machines.IsBig(report.Actor)) return;
            try
            {
                bool known = report.Actor.HasFootprint();
                if (!known || SizeHooks.OffBoard.Contains(report.Actor)) return;
                var board = Machines.Board;
                foreach (Address a in Machines.Square(report.Next))
                {
                    if (!a.isValid) { Violate($"{a.ToTileString()} is off the map"); continue; }
                    foreach (Entity e in board.GetSlot(a).GetEntities())
                    {
                        if (e.Equals(report.Actor) || !e.HasPathing() || !e.Pathing().Overlaps(Pathing.BlockingIfNotCrushable)) continue;
                        if (e.HasGameLogic() && e.GameLogic().Overlaps(GameLogic.Crushable)) continue;
                        if (e.IsMemberOfCombatants() && !e.IsCombatantConscious()) continue;
                        Violate($"{Machines.NameOf(e)} at {a.ToTileString()}");
                    }
                }
            }
            catch (Exception e) { Fail("arrived", e); }
        }

        private void Violate(string text)
        {
            Violations++;
            LastViolation = text;
            SayOnce("violation" + Violations / 10, "he stands in something solid: " + text);
        }
    }

    internal static class SizeHooks
    {
        internal static readonly HashSet<Entity> OffBoard = new HashSet<Entity>();
        private static readonly AccessTools.FieldRef<BoardSystem, List<TTuple<Type, int>>> Natures =
            AccessTools.FieldRefAccess<BoardSystem, List<TTuple<Type, int>>>("_registeredNatureComponents");
        private static readonly System.Reflection.MethodInfo ResourcesOf = AccessTools.PropertyGetter(typeof(Act), "Resources");
        private static readonly ConditionalWeakTable<MoveAnimationAct, HashSet<Address>> Claims = new ConditionalWeakTable<MoveAnimationAct, HashSet<Address>>();

        private static SizeModule Mod => MachinesModule.Size;

        internal static void Check()
        {
            if (Natures == null || ResourcesOf == null) throw new MissingMemberException("BoardSystem._registeredNatureComponents or Act.Resources");
        }

        // The game turns the profile with the unit, which makes a ragged square at 45 degrees. Ours never turns.
        // Asks for the mark itself: this may run before the unit is in Machines.Live.
        public static bool FootprintPrefix(BoardSystem __instance, Entity entity)
        {
            if (!Mod.Live || __instance.Board == null) return true;
            try
            {
                if (!Machines.HasMark(entity)) return true;
                Address middle = entity.Address().value;
                var set = new HashSet<Address>(Machines.Square(middle));
                bool legal = set.All(a => a.isValid);
                var bounds = new Bounds();
                bounds.SetMinMax(new Vector3(middle.i - 2, middle.j - 2, middle.floor) - BoardSystem.FOOTPRINT_FAKE_VOLUME, new Vector3(middle.i + 2, middle.j + 2, middle.floor) + BoardSystem.FOOTPRINT_FAKE_VOLUME);
                entity.AddFootprint(legal, legal, bounds, set);
                Mod.SayOnce("footprint", $"{Machines.NameOf(entity)} stands on {set.Count(a => a.addressType == AddressType.Centre)} tiles around {middle.ToTileString()}");
                return false;
            }
            catch (Exception e) { Mod.Fail("footprint", e); return true; }
        }

        // ---- he must not block himself: off the board while a path for him is looked for ----

        public static void SearchPrefix(Entity subject, ref HashSet<Address> __state)
        {
            __state = null;
            if (!Mod.Live || !Machines.IsBig(subject)) return;
            try { __state = Lift(subject); }
            catch (Exception e) { Mod.Fail("lift", e); }
        }

        // Runs after an exception too, and also when the part has failed in between: he must come back.
        public static void SearchFinalizer(Entity subject, HashSet<Address> __state)
        {
            if (__state == null) return;
            try { Lower(subject, __state); }
            catch (Exception e) { Mod.Fail("lower", e); }
        }

        // No component changes, so nobody hears of it. Null = he was not on the board.
        internal static HashSet<Address> Lift(Entity machine)
        {
            var print = machine.Footprint();
            if (print == null || !print.isValid || !machine.IsMemberOfOnBoard() || !OffBoard.Add(machine)) return null;
            var system = machine.World.GetSystem<BoardSystem>();
            system.Board.StepOff(machine, print.value, Natures(system));
            return print.value;
        }

        internal static void Lower(Entity machine, HashSet<Address> tiles)
        {
            if (tiles == null || !OffBoard.Remove(machine)) return;
            var system = machine.World.GetSystem<BoardSystem>();
            system.Board.StepOn(machine, tiles, Natures(system));
        }

        // ---- the search itself ----

        public static void ContextPrefix(Entity subject, ref bool cardinalOnly)
        {
            if (Mod.Live && Machines.IsBig(subject)) cardinalOnly = true;
        }

        public static void PositionContextPostfix(SearchContext<Board, Position, PathAction, Entity, Path<Position>> __result, Entity subject, Address toIdx, bool adjacentTo, bool ignoreObstaclesInShroud, Optional<Direction> toDirection, Func<Address, Address, bool> adjacencyValid) =>
            Change(__result, subject, toIdx, adjacentTo, ignoreObstaclesInShroud, toDirection, adjacencyValid);

        public static void AddressContextPostfix(SearchContext<Board, Position, PathAction, Entity, Path<Address>> __result, Entity subject, Address toIdx, bool adjacentTo, bool ignoreObstaclesInShroud, Optional<Direction> toDirection) =>
            Change(__result, subject, toIdx, adjacentTo, ignoreObstaclesInShroud, toDirection, null);

        private static void Change<T>(SearchContext<Board, Position, PathAction, Entity, T> search, Entity subject, Address to, bool adjacent, bool shroud, Optional<Direction> toDirection, Func<Address, Address, bool> valid)
        {
            if (!Mod.Live || Machines.Live.Count == 0) return;
            try
            {
                if (Machines.IsBig(subject)) NeedSpace(search, subject, adjacent, shroud);
                else if (adjacent && !toDirection.IsSet) Reach(search, to, valid);
            }
            catch (Exception e) { Mod.Fail("search", e); }
        }

        private static void NeedSpace<T>(SearchContext<Board, Position, PathAction, Entity, T> search, Entity subject, bool adjacent, bool shroud)
        {
            Board board = search.domain;
            Address from = search.source.Address;
            var seen = shroud ? subject.Controller()?.Value.FieldOfViewAccumulator() : null;
            bool crush = subject.GCCombatantMeta().CanCrush(subject);
            var known = new Dictionary<int, bool>();
            var blocked = search.blocked;
            search.blocked = (context, position) =>
            {
                if (blocked(context, position)) return true;
                Address a = position.Address;
                if (a.Equals(from) || (adjacent && ReferenceEquals(position, context.target))) return false;
                if (known.TryGetValue(a.id, out bool fits)) return !fits;
                fits = SizeModule.Fits(board, a, crush, seen);
                known[a.id] = fits;
                return !fits;
            };
            var expansion = search.expansion;
            search.expansion = (context, position) => expansion(context, position).Where(Allowed);
        }

        private static bool Allowed(PathAction action)
        {
            if (action is TeleportAction || action is VaultAction || action is ClimbAction || action is FlyingAction) return false;
            return !(action is MovementAction move) || move.Variation == MovementAction.Type.Flat;
        }

        // Somebody walks up to a machine: any tile beside the square will do, not only one beside the middle.
        private static void Reach<T>(SearchContext<Board, Position, PathAction, Entity, T> search, Address to, Func<Address, Address, bool> valid)
        {
            Entity machine = Machines.At(to);
            if (machine == null) return;
            Address middle = machine.Address().value;
            search.goal = (context, position) =>
            {
                Address a = position.Address;
                if (position.Stance != Position.State.Standing || Machines.TilesFrom(middle, a) != 1) return false;
                if (!position.Direction.Equals(Direction.Construct((middle.position - a.position).normalized))) return false;
                return valid == null || valid(a, Machines.Nearest(middle, a));
            };
        }

        public static void MeleeRangePostfix(MeleeConflict __instance, ref bool __result)
        {
            if (__result || !Mod.Live || Machines.Live.Count == 0) return;
            try
            {
                if (!Machines.IsBig(__instance.Target)) return;
                if (Machines.TilesFrom(__instance.Target.Address().value, __instance.AttackerAddress) > 1) return;
                WithinRange?.Invoke(__instance, new object[] { true });
                __result = true;
            }
            catch (Exception e) { Mod.Fail("melee", e); }
        }

        private static readonly System.Reflection.MethodInfo WithinRange = AccessTools.PropertySetter(typeof(BaseConflict), "TargetIsWithinRange");

        // ---- his tiles belong to him while he moves ----

        public static void ClaimPostfix(MoveAnimationAct __instance, List<Position> path, ref bool __result)
        {
            if (!__result || !Mod.Live || !Machines.IsBig(__instance.Actor)) return;
            try
            {
                Entity actor = __instance.Actor;
                World world = actor.World;
                Board board = world.GetSystem<BoardSystem>().Board;
                var steps = path.Take(2).Select(p => p.Address).ToList();
                var tiles = new HashSet<Address>(steps.SelectMany(Machines.Tiles));

                var used = new CheckResourcesUsedByAnotherActorReport(actor, new HashSet<string>(tiles.Select(t => t.UniqueResourceName())));
                world.HandleEvent(used);
                if (used.Used) { Halt(__instance, StoppingReason.Suspend, false, "another unit has claimed a tile in front of him"); __result = false; return; }

                var others = steps.Skip(1).SelectMany(Machines.Square).Where(a => a.isValid && board.IsAnySet(a, Pathing.Occupied))
                    .SelectMany(a => board.GetSlot(a).GetEntities()).Where(e => !e.Equals(actor) && e.IsMemberOfCombatants() && e.IsCombatantConscious()).Distinct().ToList();
                if (others.Count > 0)
                {
                    var moving = new CheckResourcesUsedReport(new HashSet<string>(others.Select(e => e.UniqueResourceName())));
                    world.HandleEvent(moving);
                    Halt(__instance, moving.Used ? StoppingReason.Suspend : StoppingReason.Interrupt, !moving.Used, $"{Machines.NameOf(others[0])} stands in the way");
                    __result = false;
                    return;
                }

                var mine = (CommonResources)ResourcesOf.Invoke(__instance, null);
                var before = Claims.GetOrCreateValue(__instance);
                var middles = new HashSet<Address>(path.Select(p => p.Address)); // the game keeps the books for these
                foreach (Address old in before.Where(a => !tiles.Contains(a) && !middles.Contains(a)).ToList()) mine.RemoveResource(old);
                before.Clear();
                foreach (Address tile in tiles) { mine.AddResource(tile); before.Add(tile); }
                if (__instance.Status == ActStatus.Active) world.HandleEvent(new ForceImmediateResourceUpdateCommand(__instance.Root));
            }
            catch (Exception e) { Mod.Fail("claim", e); }
        }

        private static void Halt(MoveAnimationAct act, StoppingReason reason, bool force, string why)
        {
            SizeModule.Stops++;
            act.Stop(reason, false, why, force);
            Mod.SayOnce("halt" + why, "stopped on the way: " + why);
        }
    }
}
