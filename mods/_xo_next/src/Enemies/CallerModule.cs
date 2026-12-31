using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Taxonomies;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;

namespace XoOverhaul.Enemies
{
    // The Psyon Caller. A crew with a Caller starts with some of its ordinary units missing; he brings them in, two at a
    // time, after a turn of channelling that the player gets to see. The crew files list everybody, so without this
    // module, or when anything here goes wrong at the start of a mission, the whole crew is on the map as usual.
    internal sealed class CallerModule : IModule
    {
        internal static CallerConfig Config;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            Config = CallerConfig.Load(Path.Combine(modPath, "assembly", "common", "caller.json"));
            if (CallerSystem.SpawnMethod == null) throw new MissingMethodException("ReinforcementsSystem.SpawnCombatant");
            // Before the other modules that touch this method: they should see the crew that is really placed. The count
            // first, so that a failure after it leaves no crew with units held back.
            harmony.Patch(Method(typeof(GroundCombatOutcome), "CalcGCStats"), postfix: new HarmonyMethod(typeof(CallerHooks), nameof(CallerHooks.CountAbsent)));
            harmony.Patch(Method(typeof(GroundCombatInitialization), "SpawnActorsForPlayer"),
                prefix: new HarmonyMethod(typeof(CallerHooks), nameof(CallerHooks.HoldBack)) { priority = Priority.First },
                postfix: new HarmonyMethod(typeof(CallerHooks), nameof(CallerHooks.Placed)) { priority = Priority.Last });
            return $"2/2 hooks, holds back up to {Config.Reserve} units";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<CallerSystem>();
        }

        public void Stop() => Config = null;
    }

    // Kept on the History component of the Caller, which is saved with him and survives his death.
    //   xo.caller.left.<species>.<rank>   units of this kind still to come
    //   xo.caller.calls                   calls that brought somebody
    //   xo.caller.channel                 round in which he channelled, 0 = he is not channelling
    //   xo.caller.waiting                 units already called for whom there was no free tile
    internal static class CallerStore
    {
        public const string LEFT = "xo.caller.left.", CALLS = "xo.caller.calls", CHANNEL = "xo.caller.channel", LATE = "xo.caller.late", WAITING = "xo.caller.waiting";

        public static int Left(HistoryComponent history) =>
            history == null ? 0 : (int)Math.Round(history.value.Where(p => p.Key.StartsWith(LEFT, StringComparison.Ordinal)).Sum(p => p.Value));

        public static int Read(Entity caller, string key) => caller.HasHistory() ? caller.History().Get(key, 0) : 0;

        public static void Write(Entity unit, params (string Key, float Value)[] entries)
        {
            var history = unit.HasHistory() ? unit.History() : new HistoryComponent();
            foreach (var entry in entries) history.Set(entry.Key, entry.Value);
            if (!unit.HasHistory()) unit.Add(history);
        }
    }

    internal static class CallerHooks
    {
        // Also runs for reinforcements, ours included: a list without a Caller is never touched.
        public static void HoldBack(World world, Entity player, ref IEnumerable<CombatantConfig> units, out List<CombatantConfig> __state)
        {
            __state = null;
            try
            {
                var cfg = CallerModule.Config;
                // Without the system nobody could ever bring them in.
                if (cfg == null || !player.Name().Equals(XenonautsConstants.Players.ALIEN) || world.GetSystem<CallerSystem>() == null) return;
                var list = units.ToList();
                if (!list.Any(u => IsKind(u.Combatant?.Get(), cfg.Caller))) return;
                var held = new List<CombatantConfig>();
                foreach (var kind in cfg.From)
                    held.AddRange(list.Where(u => !held.Contains(u) && u.quantity == 1 && IsKind(u.Combatant?.Get(), kind) && HasTarget(u, cfg.SpawnTarget) && HasUsualWeapon(u, kind))
                        .Take(cfg.Reserve - held.Count).ToList());
                if (held.Count == 0) return;
                units = list.Where(u => !held.Contains(u)).ToList();
                __state = held;
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.HoldBack", e); }
        }

        // The Caller now exists and takes the numbers. If the map had no room for him, or anything fails, his units are
        // placed at once.
        public static void Placed(World world, Entity player, Board board, List<GroundCombatInitialization.SpawnRegionAllotment> spawnRegions,
            GroundCombatInitialization.GenerateSpawnPointRestrictions spawnRequirements, GroundCombatInitialization.PickAddressInSpawnPointRegion addressPick,
            GroundCombatInitialization.SpawnCombatant spawnCombatant, Optional<Entity> requisition, List<Entity> __result, List<CombatantConfig> __state)
        {
            if (__state == null) return;
            try
            {
                var cfg = CallerModule.Config;
                var caller = __result.FirstOrDefault(e => IsKind(e, cfg.Caller));
                if (caller != null)
                {
                    var left = cfg.From.Select(k => (CallerStore.LEFT + k.Key, (float)__state.Count(u => IsKind(u.Combatant.Get(), k)))).Where(p => p.Item2 > 0).ToArray();
                    CallerStore.Write(caller, left);
                    Overhaul.Log.Error($"[xo] caller: {__state.Count} units of this crew are held back: {string.Join(", ", left.Select(p => p.Item2 + " " + p.Item1.Substring(CallerStore.LEFT.Length)))}");
                    return;
                }
                Overhaul.Log.Error("[xo] caller: no room for the Caller on this map, his units are placed at once");
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.Placed", e); }
            try { __result.AddRange(GroundCombatInitialization.SpawnActorsForPlayer(world, player, __state, board, spawnRegions, spawnRequirements, addressPick, spawnCombatant, requisition)); }
            catch (Exception e) { Overhaul.ErrorOnce("caller.PlaceAll", e); }
        }

        // "Aliens x / y" in the mission report: those who never came belong to y.
        public static void CountAbsent(World world, Dictionary<GroundCombatOutcome.GCStat, int> __result)
        {
            try
            {
                __result[GroundCombatOutcome.GCStat.TotalAliens] += world.FindAllEntitiesMatching(Matcher.All<CombatantsGroup, HistoryComponent>()).Sum(e => CallerStore.Left(e.History()));
            }
            catch (Exception e) { Overhaul.ErrorOnce("caller.CountAbsent", e); }
        }

        public static bool IsKind(IComposable unit, UnitKind kind) =>
            unit != null && Same(unit.Get<BodyIdentifierComponent>()?.species?.value, kind.Species) && Same(unit.Get<Rank>()?.value, kind.Rank);

        // The same precedence as the game: the template's own spawn point, else the one of the config.
        private static bool HasTarget(CombatantConfig unit, string target) =>
            Same((unit.Combatant.Get().Get<SpawnPointComponent>()?.Target ?? unit.spawnTarget)?.value, target);

        private static bool Same(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);

        // A unit that comes later gets the loadout of its kind. So a sniper or shotgun carrier stays on the map.
        private static bool HasUsualWeapon(CombatantConfig unit, UnitKind kind)
        {
            var loadout = AssetReference.Asset<Template>(kind.Loadout, GameScreens.Strategy, ruleOverride: LoadingRule.Lazy);
            if (!loadout.Exists()) return false;
            string weapon = PathOf(unit.Items?.FirstOrDefault(i => CombatantSlots.Primary().Equals(i.slot))?.itemTemplate?.Get()?.Get<TemplateReferenceComponent>()?.value);
            return weapon == null || ItemsIn(loadout.Get(), 0).Any(i => Same(i, weapon));
        }

        private static IEnumerable<string> ItemsIn(Template template, int depth)
        {
            if (template == null || depth > 8) yield break;
            string item = PathOf(template.Get<ItemIDComponent>()?.value);
            if (item != null) yield return item;
            foreach (var child in (template.Get<TemplateRelationshipsComponent>()?.ManyLinkTemplates.Values ?? Enumerable.Empty<List<IReference<Template>>>()).SelectMany(l => l))
                foreach (var found in ItemsIn(child.Get(), depth + 1)) yield return found;
        }

        private static string PathOf(IReference<Template> reference) => reference?.GetAssetDescriptor()?.GetRelativePathWithoutExtension().Replace('\\', '/');
    }
}
