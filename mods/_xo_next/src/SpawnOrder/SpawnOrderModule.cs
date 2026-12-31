using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;

namespace XoOverhaul.SpawnOrder
{
    // GroundCombatInitialization.SpawnActorsForPlayer pushes the units on a Stack and pops them, so the LAST unit of
    // the sequence spawns first and the first one is skipped when the map runs out of spawn tiles. Crews list their
    // commander first. This module moves mission-critical units to the end, so that they get a tile before the rest.
    // Reinforcements (ReinforcementsSystem) use the same method.
    internal sealed class SpawnOrderModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var target = AccessTools.Method(typeof(GroundCombatInitialization), "SpawnActorsForPlayer");
            var parameters = target?.GetParameters();
            if (parameters == null
                || target.ReturnType != typeof(List<Entity>)
                || !parameters.Any(p => p.Name == "player" && p.ParameterType == typeof(Entity))
                || !parameters.Any(p => p.Name == "units" && p.ParameterType == typeof(IEnumerable<CombatantConfig>)))
            {
                Overhaul.Log.Error("[xo] spawnorder: SpawnActorsForPlayer not found in the expected form, vanilla order kept");
                return "0/1 hooks";
            }
            harmony.Patch(target,
                prefix: new HarmonyMethod(typeof(SpawnOrderHooks), nameof(SpawnOrderHooks.Prefix)),
                postfix: new HarmonyMethod(typeof(SpawnOrderHooks), nameof(SpawnOrderHooks.Postfix)));
            return "1/1 hooks";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() { }
    }

    internal static class SpawnOrderHooks
    {
        private static readonly HashSet<string> CriticalTargets = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "Commander", "CommanderNoncom", "VIP", "Rescuee" };
        private static readonly HashSet<string> CriticalRanks = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "commander", "leader", "archon", "vip" };

        // __state: how many units were asked for.
        public static void Prefix(Entity player, ref IEnumerable<CombatantConfig> units, out int __state)
        {
            __state = 0;
            try
            {
                var list = units.ToList();
                __state = list.Sum(u => u.quantity);
                // The player's own squad keeps its order: it belongs to the seats in the dropship.
                if (string.Equals(player.Name()?.value, XenonautsConstants.Players.XENONAUT.value, StringComparison.OrdinalIgnoreCase)) return;
                // OrderBy is stable: both groups keep vanilla's relative order.
                if (list.Any(u => IsCritical(u))) units = list.OrderBy(u => IsCritical(u) ? 1 : 0).ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("spawnorder.Prefix", e); }
        }

        public static void Postfix(Entity player, List<Entity> __result, int __state)
        {
            try
            {
                if (__result != null && __result.Count < __state)
                    Overhaul.Log.Error($"[xo] spawnorder: {__state - __result.Count} of {__state} units of {player.Name()?.value} skipped, no free spawn tile");
            }
            catch (Exception e) { Overhaul.ErrorOnce("spawnorder.Postfix", e); }
        }

        // spawners false: a wave comes out of spawners as a matter of course, so that makes nobody special.
        internal static bool IsCritical(CombatantConfig unit, bool spawners = true)
        {
            var template = unit.Combatant?.Get();
            if (template == null) return false;
            if (CriticalRanks.Contains(template.Get<Rank>()?.value ?? "")) return true;
            // Same precedence as the game: the template's own spawn point, else the one of the config.
            string targets = (template.Get<SpawnPointComponent>()?.Target ?? unit.spawnTarget)?.value;
            return targets != null && targets.Split(',').Select(t => t.Trim())
                .Any(t => CriticalTargets.Contains(t) || spawners && t.StartsWith("Spawner", StringComparison.OrdinalIgnoreCase));
        }
    }
}
