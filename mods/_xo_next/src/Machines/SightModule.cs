using System;
using System.Collections;
using System.Reflection;
using Artitas;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using HarmonyLib;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.BigMachines
{
    // What a big machine sees around itself. The game marks as seen what lies in the cone of the unit, plus the one tile it stands
    // on, and darkens everything else, also parts of a body. So the rear of a machine was dark. Here its nine tiles always count
    // as seen, and of the 16 around them those with an open line to it: who touches it is noticed, from any side. Farther off
    // nothing changes. The body is higher than one floor of the map (the URSA 3.75 units), and the game darkens by the floor at
    // that height: so the open air above counts as seen too. Works by the mark, not by Machines.Live, because the game looks round before the mission has begun.
    internal sealed class SightModule : Part
    {
        public override string Name => "sight";

        private static readonly FieldInfo Queue = AccessTools.DeclaredField(typeof(SightSystem), "_unitToUpdateFOV");
        private static MethodInfo _actorOf;
        internal const int HIGH = 2; // floors above his own that a body reaches into
        private static bool _machine; // the view now being worked out is that of a big machine

        protected override string Start(Harmony h)
        {
            HarmonyMethod Hook(string name) => new HarmonyMethod(typeof(SightModule), name);
            _actorOf = Queue == null ? null : AccessTools.PropertyGetter(Queue.FieldType.GetGenericArguments()[0], "Actor");
            if (_actorOf == null) throw new MissingFieldException("SightSystem", "_unitToUpdateFOV");
            h.Patch(Method(typeof(SightSystem), "CalculateNextQueuedFOV"), prefix: Hook(nameof(NextPrefix)), finalizer: Hook(nameof(NextFinalizer)));
            h.Patch(Method(typeof(SightSystem), "CalculateFieldOfView"), postfix: Hook(nameof(ViewPostfix)));
            h.Patch(Method(typeof(SightSystem), "CalculateIsAddressVisibleFor", new[] { typeof(Entity), typeof(Address), typeof(Direction), typeof(float), typeof(float), typeof(Address) }), postfix: Hook(nameof(SeesPostfix)));
            return "sees its own tiles and the ones around them";
        }

        public override void OnMission(World world) => _machine = false;

        // Whose view is next? CalculateFieldOfView itself is not told, and the light of lamps comes through it too.
        public static void NextPrefix(SightSystem __instance)
        {
            _machine = false;
            if (!MachinesModule.Sight.Live) return;
            try
            {
                var queue = (IList)Queue.GetValue(__instance);
                _machine = queue.Count > 0 && _actorOf.Invoke(queue[0], null) is Entity actor && actor.IsAlive() && Machines.HasMark(actor);
            }
            catch (Exception e) { MachinesModule.Sight.Fail("queue", e); }
        }

        public static void NextFinalizer() => _machine = false;

        public static void ViewPostfix(SightSystem __instance, FieldOfViewBase fov, Address sourceAddress)
        {
            if (!_machine) return;
            try
            {
                Address middle = Address.GetNearestCentre(sourceAddress);
                if (!middle.isValid) return;
                foreach (Address a in Machines.Around(middle, 2)) if (Notices(__instance, middle, a)) fov.OrValue(a, true);
                Above(__instance, __instance.World.GetSystem<BoardSystem>()?.Board, fov, middle);
            }
            catch (Exception e) { MachinesModule.Sight.Fail("view", e); }
        }

        // Only the picture: nobody can stand there, so nobody is noticed by it. A roof or a storey ends it, else the room above would show.
        // His arms and barrels reach over the tiles around him, there with an open line at that height.
        private static void Above(SightSystem sight, Board board, FieldOfViewBase fov, Address middle)
        {
            if (board == null) return;
            foreach (Address a in Machines.Around(middle, 2))
            {
                Address from = Machines.Nearest(middle, a);
                for (int up = 1; up <= HIGH; up++)
                {
                    Address air = new Address(a.floor + up, a.i, a.j, a.boardParam), own = new Address(a.floor + up, from.i, from.j, a.boardParam);
                    if (!IsAir(board, air) || !IsAir(board, own) || !own.Equals(air) && !sight.LineOfSight.CanSee(own, air)) break;
                    fov.OrValue(air, true);
                }
            }
        }

        internal static bool IsAir(Board board, Address a) => a.isValid && a.addressType == AddressType.Centre && !board.IsAnySet(a, Pathing.Walkable) && !board.IsAnySet(a, Sight.FloorOpaque);

        // The same answer for one tile. The game asks this while a view is out of date and for places he has not reached yet.
        public static void SeesPostfix(SightSystem __instance, bool ____active, Entity combatant, Address source, Direction direction, float visionAngle, Address target, ref bool __result)
        {
            if (__result || !____active || target.floor != source.floor || Math.Abs(target.i - source.i) > 4 || Math.Abs(target.j - source.j) > 4) return;
            if (!MachinesModule.Sight.Live) return;
            try
            {
                // Suppression asks with him as the one who looks, all round, but from a point on the path of his shot: he does not stand there.
                if (visionAngle >= 360 && !source.Equals(combatant.Address().value)) return;
                if (!Machines.HasMark(combatant) || !source.isValid || !combatant.IsCombatantConscious() || !Notices(__instance, Address.GetNearestCentre(source), target)) return;
                // By night the tile needs light, from anywhere or by his own night vision, which has no blind side here either.
                __result = __instance.World.GetSystem<LightSystem>().IsInRangeOfAnyLightSource(combatant, source, direction, combatant.NightVisionRange(), 180, target);
            }
            catch (Exception e) { MachinesModule.Sight.Fail("sees", e); }
        }

        private static bool Notices(SightSystem sight, Address middle, Address a)
        {
            if (!a.isValid || a.addressType != AddressType.Centre) return false;
            if (Machines.InSquare(middle, a)) return true;
            return Machines.TilesFrom(middle, a) == 1 && sight.LineOfSight.CanSee(Machines.Nearest(middle, a), a);
        }
    }
}
