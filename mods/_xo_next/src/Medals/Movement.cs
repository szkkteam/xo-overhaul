using System;
using Artitas;
using Common.AI.Pathfinding;
using Common.Boards;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Medals
{
    // Run For Your Life. The drawn path, the movement itself and "move and attack" all search through
    // PositionContext, and the time units left at every step come from PathAction.Cost. So the steps are made cheaper where the search creates them
    // and everything the player sees agrees with what he pays.
    internal static class Movement
    {
        private const uint PRICED = 0x80000000; // in MoveFlags, with the price in bits 16 to 23. The game uses bits 0 to 2.

        // All that covers ground. Two of them have a constant price, so the new one is put where all four have room.
        public static readonly Type[] Actions = { typeof(MovementAction), typeof(FlyingAction), typeof(VaultAction), typeof(ClimbAction) };

        public static void AddressContextPostfix(Entity subject, SearchContext<Board, Position, PathAction, Entity, Path<Address>> __result) => Reprice(subject, __result);
        public static void PositionContextPostfix(Entity subject, SearchContext<Board, Position, PathAction, Entity, Path<Position>> __result) => Reprice(subject, __result);

        private static void Reprice<T>(Entity subject, SearchContext<Board, Position, PathAction, Entity, T> context)
        {
            try
            {
                if (!MedalAbilitySystem.IsOurs(subject)) return;
                float run = RunFactor(subject);
                if (run >= 1) return;
                var expansion = context.expansion;
                context.expansion = (searchContext, position) =>
                {
                    var actions = expansion(searchContext, position);
                    foreach (var action in actions)
                        if (action is IMovementAction move) move.MoveFlags |= PRICED | (uint)Price(action.Cost, run) << 16;
                    return actions;
                };
                // The guess of the way still to go must shrink too, or the search would miss the cheapest path.
                var estimation = context.estimation;
                context.estimation = (searchContext, from, action, to) => estimation(searchContext, from, action, to) * run;
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Movement", e); }
        }

        // Whole time units, rounded up: never more than promised.
        internal static float Price(float cost, float factor) => cost <= 0 ? cost : Math.Max(1, (float)Math.Ceiling(cost * factor - 0.01f));

        // Together with everything that already raises his time units, he never gets further than limitPercent.
        private static float RunFactor(Entity soldier)
        {
            if (!MedalAbilitySystem.Can(soldier, MedalConfig.RUN) || MedalAbilitySystem.HasAttacked(soldier) || !soldier.HasUnmodifiedTimeUnits()) return 1;
            var run = MedalsModule.Config.Abilities[MedalConfig.RUN];
            return RunFactor(run["fasterPercent"], run["limitPercent"], soldier.TimeUnits().Maximum, soldier.UnmodifiedTimeUnits().Maximum);
        }

        internal static float RunFactor(int faster, int limit, float now, float normal) =>
            normal <= 0 ? 1 : Math.Min(1, Math.Max(100f / (100 + faster), now / (normal * (100 + limit) / 100f)));

        public static void CostPostfix(PathAction __instance, ref float __result)
        {
            uint flags = ((IMovementAction)__instance).MoveFlags;
            if ((flags & PRICED) != 0) __result = flags >> 16 & 0xFF;
        }
    }
}
