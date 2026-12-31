using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Components;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components.Groups;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.Tactics
{
    // Smoke and flash grenades with a purpose (order of 2026-12-29). The game counts what a throw does to health and stun; it knows no reason for smoke, and none for a flash before others rush in.
    public static partial class Steer
    {
        internal enum Can { None, Smoke, Flash }
        internal static int Smokes, Flashes; // thrown since the mission began, for the checks
        private static readonly Dictionary<int, Can> _cans = new Dictionary<int, Can>(); // of this turn: the game gives the number of a used item to another one
        private static readonly List<Address> _clouds = new List<Address>(); // of this turn

        internal static bool IsSmoke(Entity item) => (XoOverhaul.Strikes.Strike.FileOf(item) ?? "").IndexOf("smoke", StringComparison.OrdinalIgnoreCase) >= 0;

        private static Can KindOf(BaseConflict c)
        {
            var item = c.AbilitySource; if (item == null) return Can.None;
            if (_cans.TryGetValue(item.ID, out var k)) return k;
            string file = XoOverhaul.Strikes.Strike.FileOf(item) ?? "";
            return _cans[item.ID] = file.IndexOf("smoke", StringComparison.OrdinalIgnoreCase) >= 0 ? Can.Smoke : file.IndexOf("flash", StringComparison.OrdinalIgnoreCase) >= 0 ? Can.Flash : Can.None;
        }

        // The worth of a throw, asked for every tile he could throw from.
        public static void Throw(ThrowingConflict __instance, ref float __result)
        {
            if (_broken || __result <= 0) return;
            try
            {
                var kind = KindOf(__instance); if (kind == Can.None) return;
                var unit = __instance.Attacker; if (unit == null || !TacticsSystem.IsAlien(unit.Controller()?.Value)) return;
                bool planned = Orders.TryGetValue(unit.ID, out var o);
                if (kind == Can.Smoke) __result *= Rules.Smoke(planned ? o.Plan : null, planned ? o.Order : null, unit.HitPoints().Value < unit.HitPoints().Maximum, _clouds.Any(a => a.EuclidTileDistanceTo(__instance.TargetAddress) <= 5));
                else __result *= Rules.Flash(planned ? o.Plan : null, planned ? o.Order : null, __instance.Target != null && __instance.Target.Has<SuppressedGroup>());
            }
            catch (Exception e) { Broken("Throw", e); }
        }

        private static void Thrown(BaseConflict attack)
        {
            if (!(attack is ThrowingConflict)) return;
            var kind = KindOf(attack);
            if (kind == Can.Smoke) { Smokes++; _clouds.Add(attack.TargetAddress); } else if (kind == Can.Flash) Flashes++;
            Overhaul.Log.Error($"[xo] tactics: #{attack.Attacker?.ID} throws {(kind == Can.Smoke ? "smoke" : kind == Can.Flash ? "a flash" : XoOverhaul.Strikes.Strike.FileOf(attack.AbilitySource) ?? "something")} at {TacticsSystem.TileOf(attack.TargetAddress)}{(Orders.TryGetValue(attack.Attacker?.ID ?? -1, out var o) ? $" ({o.Plan.Plan}, {o.Order.Role})" : "")}");
        }
    }
}
