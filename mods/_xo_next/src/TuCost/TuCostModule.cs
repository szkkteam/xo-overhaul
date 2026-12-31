using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common;
using Common.Boards.System;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.DataStructures;
using Common.Maths.Rounding;
using Common.RPG;
using HarmonyLib;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Medals;

namespace XoOverhaul.TuCost
{
    // Time units by carrying position, and the three abilities of medals that change time unit costs.
    internal sealed class TuCostModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            KitAbilities.Live.Clear();
            int total = 0, failed = 0;
            bool P(Type type, string method, string prefix = null, string postfix = null, string finalizer = null)
            {
                total++;
                try
                {
                    var target = AccessTools.Method(type, method) ?? throw new MissingMethodException(type.FullName, method);
                    harmony.Patch(target, Of(prefix), Of(postfix), null, Of(finalizer));
                    return true;
                }
                catch (Exception e)
                {
                    failed++;
                    Overhaul.Log.Error($"[xo] tucost: could not patch {type.Name}.{method}: {e.Message}");
                    return false;
                }
            }

            // The panel. Without the cell memory a pouch item would be priced as a vest item in some moves: harmless.
            P(typeof(InventorySystem), "RemoveFromSlot", postfix: nameof(TuHooks.RemoveFromSlotPostfix));
            bool panel = P(typeof(InventoryMovementTrackingComponent), "CalculateCostOfMove", postfix: nameof(TuHooks.CalculateCostOfMovePostfix));

            // The reload button. Shown price, permission and charge must agree, so it is all three or none.
            bool charge = P(typeof(ReloadWeaponAct), "OnStarted", prefix: nameof(TuHooks.ReloadStartedPrefix), finalizer: nameof(TuHooks.ReloadStartedFinalizer));
            bool shown = P(typeof(ReloadWeaponActParameters), "get_FullCost", postfix: nameof(TuHooks.FullCostPostfix));
            bool allowed = P(typeof(GCWeaponSystem), "CanReload", postfix: nameof(TuHooks.CanReloadPostfix));
            TuHooks.QuickReload = charge && shown && allowed;
            P(typeof(ReloadWeaponActParameters), "GetFullerAmmoFromBelt", postfix: nameof(TuHooks.FullerAmmoPostfix));
            P(typeof(ReloadWeaponActParameters), "GetAmmoFromBelt", postfix: nameof(TuHooks.AmmoFromBeltPostfix));

            bool throws = P(typeof(StrategyToGCMissionStartParameters), "CreateCombatantBasedOnStrategyCombatantData", postfix: nameof(TuHooks.CreateCombatantPostfix));

            // An ability is only offered while the code behind it works.
            if (panel && TuHooks.QuickReload) KitAbilities.Live.Add(KitAbilities.LOCK_AND_LOAD);
            if (throws)
            {
                KitAbilities.Live.Add(KitAbilities.QUICK_PIN);
                KitAbilities.Live.Add(KitAbilities.FIELD_MEDIC);
            }
            return $"{total - failed}/{total} hooks, reload button {(TuHooks.QuickReload ? "on" : "VANILLA")}, abilities: {string.Join(" ", KitAbilities.Live)}";
        }

        private static HarmonyMethod Of(string name) => name == null ? null : new HarmonyMethod(typeof(TuHooks), name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            Costs.Forget();
            if (section == IContentPackLifecycle.Section.GroundCombat) Overhaul.Log.Error("[xo] tucost: TU " + Costs.Table());
        }

        public void Stop()
        {
            KitAbilities.Live.Clear();
            Costs.Forget();
        }
    }

    internal static class TuHooks
    {
        internal static bool QuickReload;

        // InventorySystem.RemoveFromSlot is also used by the strategy layer; only the ground combat panel matters here.
        public static void RemoveFromSlotPostfix(InventorySystem __instance, Entity slot, Entity slotable, Optional<PositionData> __result)
        {
            try { if (__instance is GCInventorySystem inventory) Costs.Remember(inventory, slot, slotable, __result); }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.RemoveFromSlot", e); }
        }

        // The single price used by the panel for "can I", for the cost box and for the final charge.
        public static void CalculateCostOfMovePostfix(InventoryMovementTrackingComponent __instance, Entity actor, Entity item, Entity sourceSlot, Entity targetSlot, ref float __result)
        {
            try { __result = Costs.Move(__instance, actor, item, sourceSlot, targetSlot) ?? __result; }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.CalculateCostOfMove", e); }
        }

        public static void FullerAmmoPostfix(Entity actor, ref List<Entity> __result)
        {
            try { __result = Costs.VestFirst(actor, __result); }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.GetFullerAmmoFromBelt", e); }
        }

        public static void AmmoFromBeltPostfix(Entity actor, ref Tuple<List<Entity>, List<Entity>> __result)
        {
            try { __result = Tuple.Create(Costs.VestFirst(actor, __result.Item1), __result.Item2); }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.GetAmmoFromBelt", e); }
        }

        public static void FullCostPostfix(ReloadWeaponActParameters __instance, ref float __result)
        {
            if (!QuickReload) return;
            try { __result = Costs.QuickReload(__instance.Actor, __instance.Weapon, __instance.Ammo) ?? __result; }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.FullCost", e); }
        }

        // Vanilla compares the plain reload cost with the time units left. Its other two reasons to refuse stay.
        public static void CanReloadPostfix(Entity actor, Entity item, Entity currentAmmo, Entity newAmmo, ref Result __result)
        {
            if (!QuickReload) return;
            try
            {
                if (!item.IsReloadable() || currentAmmo != null && currentAmmo.Shots().AtMaximum() && newAmmo.Name().Equals(currentAmmo.Name())) return;
                float? cost = Costs.QuickReload(actor, item, newAmmo);
                if (cost == null) return;
                __result = cost.Value <= actor.AvailableTU() ? Result.Success : Result.Fail(GroundCombatTranslation.ACTION_INSUFFICIENT_TU_TO_RELOAD);
            }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.CanReload", e); }
        }

        // Charges our price while the clip is still in its place, then lets the original run as a free reload.
        public static void ReloadStartedPrefix(ReloadWeaponAct __instance, Entity ____weapon, Entity ____ammo, out EntityActParameters __state)
        {
            __state = null;
            if (!QuickReload) return;
            try
            {
                var parameters = __instance.Command.Parameters;
                if (parameters.IsFree) return;
                float? cost = Costs.QuickReload(__instance.Actor, ____weapon, ____ammo);
                if (cost == null) return;
                __instance.Actor.DeltaTimeUnits(-cost.Value);
                parameters.IsFree = true;
                __state = parameters;
            }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.ReloadStarted", e); }
        }

        public static void ReloadStartedFinalizer(EntityActParameters __state)
        {
            if (__state != null) __state.IsFree = false;
        }

        // Quick Pin and Field Medic: the same modifier the Colossus armour uses for machine guns, here for throwing and medikits.
        public static void CreateCombatantPostfix(Entity strategyHuman, CombatantConfig __result)
        {
            try
            {
                var history = strategyHuman.Get<HistoryComponent>();
                bool pin = KitAbilities.Has(history, KitAbilities.QUICK_PIN), medic = KitAbilities.Has(history, KitAbilities.FIELD_MEDIC);
                if (!pin && !medic) return;
                Template template = __result.Combatant.Get();
                var modifiers = (ModifiersComponent)((ICloneable)template.Get<ModifiersComponent>())?.Clone() ?? new ModifiersComponent();
                if (pin) modifiers.Add(Cheaper("TUCost.Throwing.*", KitAbilities.QUICK_PIN_FACTOR, "xo_quick_pin"));
                if (medic) modifiers.Add(Cheaper("TUCost.Medikit.*", KitAbilities.FIELD_MEDIC_FACTOR, "xo_field_medic"));
                template.Add(modifiers);
            }
            catch (Exception e) { Overhaul.ErrorOnce("tucost.CreateCombatant", e); }
        }

        private static TUCostModifier Cheaper(string pattern, float factor, string key) => new TUCostModifier
        {
            Pattern = pattern,
            WrappedModifier = new FloatModifier { OperationType = RangeModifier.Operation.Multiplication, Value = factor, Rounding = RoundingType.Round, UniqueKey = key },
        };
    }
}
