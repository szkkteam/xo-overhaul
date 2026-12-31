using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Artitas;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Components.Item;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data.EntityEffects;
using Xenonauts.Strategy.Data.EntitySelectors;
using Xenonauts.Strategy.Factories;

namespace XoOverhaul.SlotGuard
{
    // The master of all Xenonaut armour (strategy/masters/items/armour/xenonaut.json) unlocks the wearer's second weapon slot each time
    // armour goes on. A machine whose loadout has no such slot made InventorySlotSelector throw, and ItemRequestSystem answers every
    // exception with ExitGame. Our armours no longer carry that effect; this holds for armours of other mods and of later slices.
    // The callers (ADelegateEffect.Apply and Revert) already skip an effect whose selector finds nothing.
    internal sealed class SlotGuardModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var target = AccessTools.DeclaredMethod(typeof(InventorySlotSelector), "Apply", new[] { typeof(Entity) }) ?? throw new MissingMethodException("InventorySlotSelector.Apply");
            harmony.Patch(target, prefix: new HarmonyMethod(typeof(SlotGuardHooks), nameof(SlotGuardHooks.ApplyPrefix)));
            return "1/1 hook";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() { }
    }

    internal static class SlotGuardHooks
    {
        internal static int Skipped;
        private static readonly HashSet<string> _told = new HashSet<string>();

        public static bool ApplyPrefix(InventorySlotSelector __instance, Entity arg0, ref Entity __result)
        {
            try
            {
                if (arg0 == null || __instance.Slot == null) return true;
                if (arg0.HasInventorySlots() && arg0.InventorySlots().GetSlot(__instance.Slot).IsSet) return true;
                Skipped++;
                string what = (arg0.HasName() ? arg0.Name().value : arg0.ToString()) + " has no slot " + __instance.Slot.GetStringValue();
                if (_told.Add(what)) Overhaul.Log.Error($"[xo] slotguard: {what}, an effect on it is skipped");
                __result = null;
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("InventorySlotSelector.Apply", e); return true; }
        }
    }

    internal static class SlotGuardCommands
    {
        private const string VANILLA_ARMOUR = "item/armour/mechanical/xenonaut/mars_steel.json"; // inherits the effect

        // xo_noslot? <name>: this machine of ours has no second weapon slot, and vanilla's own armour effect on it neither throws nor
        // finds one. That is what closed the game; needed because our armours no longer carry the effect.
        internal static void Bind(Dictionary<string, Delegate> all) => all["xo_noslot?"] = new Func<World, string[], bool>((w, a) =>
        {
            var rx = new Regex(a[0], RegexOptions.IgnoreCase);
            var machine = w.FindAllEntitiesMatching(StrategyArchetypes.StrategyActor).FirstOrDefault(e => e.HasName() && rx.IsMatch(e.Name().value) && e.HasAssignedPersonnelOwner())
                ?? throw new ArgumentException("nobody of ours is called " + a[0]);
            var slots = machine.InventorySlots();
            if (slots.GetSlot(CombatantSlots.Secondary()).IsSet) { Overhaul.Log.Error($"[xo] test: {machine.Name().value} has a second weapon slot"); return false; }
            var slot = slots.GetSlot(CombatantSlots.Armour()).Value;
            var effects = AssetReference.Asset<Template>(VANILLA_ARMOUR, GameScreens.Strategy).Get().Get<InventorySlotAddEffectsComponent>() ?? throw new ArgumentException(VANILLA_ARMOUR + " has no add effect any more");
            int before = SlotGuardHooks.Skipped;
            effects.ApplyEffects(slot, slot.Inventory().First());
            Overhaul.Log.Error($"[xo] test: {machine.Name().value}, effects skipped for want of a slot: {SlotGuardHooks.Skipped - before}");
            return SlotGuardHooks.Skipped == before + 1;
        });
    }
}
