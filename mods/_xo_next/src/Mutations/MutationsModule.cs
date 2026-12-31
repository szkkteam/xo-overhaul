using System;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.UI.Tooltips.Creators;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.Strategy.UI;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Mutations
{
    // A serum (item/xo_serum_<id>, made in the workshop) changes one soldier for good. The player opens the soldier,
    // clicks his portrait, and confirms. Nothing is ever asked without that click.
    internal sealed class MutationsModule : IModule
    {
        internal static MutationConfig Config; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var config = MutationConfig.Load(Path.Combine(modPath, "assembly", "common", "mutations.json"));
            // After the medals: both write into the portrait tooltip.
            harmony.Patch(Method(typeof(SoldierInfoPanelController), "SetStat"),
                postfix: new HarmonyMethod(typeof(MutationHooks), nameof(MutationHooks.SetStatPostfix)) { priority = Priority.Last });
            harmony.Patch(Method(typeof(StrategyToGCMissionStartParameters), "CreateCombatantBasedOnStrategyCombatantData"),
                postfix: new HarmonyMethod(typeof(MutationHooks), nameof(MutationHooks.CreateCombatantPostfix)));
            Config = config;
            Options.Choices.Drawbacks();
            return $"2/2 hooks, {config.Mutations.Count} mutations, drawbacks {(config.Drawbacks ? "on" : "OFF")}";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.Method(type, name) ?? throw new MissingMethodException(type.FullName, name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.Strategy) world.RegisterSystem<MutationSystem>();
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<RegenerationSystem>();
        }

        public void Stop() => Config = null;
    }

    internal static class MutationHooks
    {
        private static MutationConfig Config => MutationsModule.Config;

        // Vision and the closed mind are not part of what a mission copies back to the soldier, so they are
        // added to every mission anew. Everything else is copied back and is therefore written into the soldier once, by Inject.
        public static void CreateCombatantPostfix(Entity strategyHuman, CombatantConfig __result)
        {
            try
            {
                var history = strategyHuman.Get<HistoryComponent>();
                if (Config == null || !Options.Choices.Has(Options.Option.MUTATIONS) || MutationStore.Count(history) == 0) return; // switched off: from this mission on
                Template template = __result.Combatant.Get();
                foreach (var m in Config.Mutations.Where(m => MutationStore.Has(history, m)))
                {
                    if (m.Effect.TryGetValue(MutationConfig.VISION, out int tiles))
                    {
                        AddTiles<VisionRange>(template, tiles);
                        AddTiles<NightVisionRange>(template, tiles); // at night the game asks both, and this one is the shorter
                    }
                    if (m.Effect.ContainsKey(MutationConfig.CLOSED_MIND))
                    {
                        var meta = (GCCombatantMetaComponent)((ICloneable)template.Get<GCCombatantMetaComponent>()).Clone();
                        meta.Set(GCCombatantMetaComponent.Type.PsionicInvulnerable);
                        template.Add(meta);
                    }
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.CreateCombatant", e); }
        }

        private static void AddTiles<T>(Template template, int tiles) where T : RangeComponent
        {
            var now = template.Get<T>();
            if (now == null) return;
            var range = (T)((ICloneable)now).Clone();
            range.Maximum = Math.Max(range.Maximum, range.Value + tiles);
            range.Value += tiles;
            template.Add(range);
        }

        // SetStat runs for all six stats at every refresh of the soldier screen.
        public static void SetStatPostfix(SoldierInfoPanelController __instance, Optional<Entity> actor, Type compType)
        {
            try
            {
                if (Config == null) return;
                Entity soldier = actor.IsSet ? actor.Value : null;
                var stat = Stat.All.FirstOrDefault(s => s.Component == compType);
                int points = stat == null || soldier == null ? 0 : MutationStore.Points(soldier.Get<HistoryComponent>(), stat);
                if (points != 0) SoldierPage.ShowPoints(SoldierPage.BarOf(__instance, compType), points, "Mutations");
                if (compType == typeof(TimeUnits)) ShowListing(__instance, soldier);
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.SetStat", e); }
        }

#pragma warning disable CS0618 // see SoldierPage
        private static void ShowListing(SoldierInfoPanelController panel, Entity actor)
        {
            var tooltip = SoldierPage.PortraitTooltip(panel);
            if (tooltip == null) return;
            var click = tooltip.GetComponent<PortraitClick>();
            if (click == null)
            {
                click = tooltip.gameObject.AddComponent<PortraitClick>();
                foreach (var picture in new UnityEngine.UI.Graphic[] { panel.mergedPortraitImage, panel.missingPortraitImage })
                    if (picture != null) picture.raycastTarget = true;
            }
            click.Panel = panel;

            SoldierPage.ShowSection(tooltip, SoldierPage.MUTATIONS, actor != null && MutationSystem.CanMutate(actor) ? Listing(actor) : "");
        }
#pragma warning restore CS0618

        private static string Listing(Entity actor)
        {
            var history = actor.Get<HistoryComponent>();
            var lines = Config.Mutations.Where(m => MutationStore.Has(history, m)).Select(m => $"{m.Site}: {m.Name}. {MutationStore.Effect(history, m)}").ToList();
            var serums = MutationSystem.Serums(actor);
            if (serums.Count > 0) lines.Add($"<i>Click the portrait to inject a serum: {string.Join(", ", serums.Select(m => m.Name))}.</i>");
            return string.Join("\n", lines);
        }
    }

    // On the portrait of the soldier screen.
    internal sealed class PortraitClick : MonoBehaviour, IPointerClickHandler
    {
        public SoldierInfoPanelController Panel;

        public void OnPointerClick(PointerEventData data)
        {
            try
            {
                Entity actor = Panel == null || Panel.Target == null ? null : Panel.Target.X;
                if (data.button == PointerEventData.InputButton.Left && actor != null && actor.IsAlive()) actor.World.GetSystem<MutationSystem>()?.Clicked(actor);
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.Click", e); }
        }
    }
}
