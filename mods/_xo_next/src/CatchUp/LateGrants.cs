using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Content;
using HarmonyLib;
using Xenonauts.Common.Components.Item;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Utils;

namespace XoOverhaul.CatchUp
{
    // Two repairs for projects that hand out an unlimited stock:
    // 1. DeltaItem caps "existing stack + infinity" at float.MaxValue, so a base that already owns one piece ends up with
    //    3.4E38 pieces instead of "unlimited". Vanilla never delivers single packs; the Buzzard project does.
    // 2. A one-time project gives its items at the moment it finishes. Items our patch adds to it later never reach a
    //    campaign that finished it before, so they are topped up whenever the strategy screen appears.
    internal static class LateGrants
    {
        private const string PACK = "Strategy:item/attachment/module/simple/"; // keys as CatchUpSystem.Key writes them

        private static readonly (string Project, string[] Items)[] Grants =
        {
            ("projects/engineering/armour_module_jetpack", new[] { PACK + "tactical^jetpack", PACK + "combat^jetpack" }),
        };

        internal static string Install(Harmony harmony)
        {
            try
            {
                harmony.Patch(AccessTools.Method(typeof(StrategyInventoryEntityExtensions), nameof(StrategyInventoryEntityExtensions.DeltaItem)),
                    postfix: new HarmonyMethod(typeof(LateGrants), nameof(AfterDeltaItem)));
                return "unlimited stock hook set";
            }
            catch (Exception e)
            {
                Overhaul.ErrorOnce("catchup.LateGrants.Install", e); // cosmetic: must not stop the module
                return "unlimited stock hook FAILED";
            }
        }

        private static void AfterDeltaItem(Entity inventory, IInventorySlotType slotType, IReference<Template> itemReference, float quantity)
        {
            if (!float.IsPositiveInfinity(quantity)) return;
            try { MakeUnlimited(inventory.GetItem(itemReference, slotType)); }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.AfterDeltaItem", e); }
        }

        private static void MakeUnlimited(Optional<Entity> stack)
        {
            if (stack.IsSet && !float.IsInfinity(stack.Value.Quantity().Value)) stack.Value.AddQuantity(float.PositiveInfinity);
        }

        // Safe to repeat: a base that has the unlimited stock is left alone. This also covers bases built later in such a
        // campaign, whose list of starting items lacks the new pack.
        internal static void TopUp(World world, Entity campaign, Func<IReference<Template>, string> key)
        {
            var finished = new HashSet<string>(world.FindAllEntitiesMatching(StrategyArchetypes.ProjectTask.Matcher)
                .Where(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished) && t.Get<ProjectLink>()?.Value?.Get<TemplateReferenceComponent>()?.value != null)
                .Select(t => key(t.Get<ProjectLink>().Value.Get<TemplateReferenceComponent>().value)), StringComparer.OrdinalIgnoreCase);
            foreach (var grant in Grants.Where(g => finished.Contains(g.Project)))
                foreach (var geoBase in world.FindAllEntitiesMatching(Matcher.All<GeoBaseGroup>()).Where(b => b.HasInventorySlots() && b.InventorySlots().GetSlot(MainBaseSlots.Stores()).IsSet).ToList())
                    foreach (var path in grant.Items)
                    {
                        try
                        {
                            var item = StrategyConstants.ITEM_TEMPLATES.First(r => string.Equals(key(r), path, StringComparison.OrdinalIgnoreCase));
                            var stack = geoBase.GetItem(item, MainBaseSlots.Stores());
                            if (stack.IsSet) { MakeUnlimited(stack); continue; }
                            geoBase.DeltaItem(campaign, MainBaseSlots.Stores(), item, float.PositiveInfinity);
                            Overhaul.Log.Error($"[xo] catchup: {path} handed out late, {grant.Project} was finished before");
                        }
                        catch (Exception e) { Overhaul.ErrorOnce("catchup.TopUp " + path, e); }
                    }
        }
    }
}
