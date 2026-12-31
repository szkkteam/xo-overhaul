using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Code.Screens.Strategy.UI.Components.Armory;
using Common;
using Common.Boards;
using Common.DataStructures;
using Common.Boards.System;
using Common.Components;
using Common.Logging;
using HarmonyLib;
using log4net;
using UnityEngine;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat.UI.Components.Inventory;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Systems;

namespace XoInventory
{
    // Feature module "inventory": xo_inventory 1.1.1 moved in unchanged (Hooks, Enforcer, Layouts, BoardView, FitView).
    // Only this start-up part differs: it is a module of XoOverhaul.dll instead of a content-pack lifecycle.
    // Every patch is applied by hand, one try/catch each, so a renamed method after a game update disables that
    // feature only (and says so in the log).
    internal static class Plugin
    {
        internal static readonly ILog Log = GameLogger.GetLogger(typeof(Plugin));
        internal const string VERSION = "1.1.1";
        private static readonly HashSet<string> Warned = new HashSet<string>();

        internal static void WarnOnce(string site, Exception e) => WarnOnceMsg(site + e.GetType().Name + e.Message, "[xo] inventory: exception at " + site + " (degrading to vanilla there): " + e);

        internal static void WarnOnceMsg(string key, string msg)
        {
            lock (Warned) { if (!Warned.Add(key)) return; }
            Log.Warn(msg);
        }

        internal static string Start(string modPath, Harmony harmony)
        {
            Layouts.Init(modPath);
            int ok = 0, total = 0;
            void P(Type t, string method, string prefix = null, string postfix = null)
            {
                total++;
                try
                {
                    var m = AccessTools.Method(t, method);
                    if (m == null) throw new MissingMethodException(t.FullName, method);
                    harmony.Patch(m,
                        prefix == null ? null : new HarmonyMethod(typeof(Hooks), prefix),
                        postfix == null ? null : new HarmonyMethod(typeof(Hooks), postfix));
                    ok++;
                    Log.Warn($"[xo] inventory: patched {t.Name}.{method}");
                }
                catch (Exception e) { Log.Error($"[xo] inventory: could not patch {t.FullName}.{method}: {e.Message}"); }
            }
            P(typeof(InventorySystem), "CanAddTargetToSlotStepTest", postfix: nameof(Hooks.StepTestPostfix));
            P(typeof(StrategyInventorySystem), "OnSlotChanged", postfix: nameof(Hooks.StrategySlotChangedPostfix));
            P(typeof(ArmoryInventorySlotWithBoardController), "OnCreate", postfix: nameof(Hooks.BoardControllerCreatedPostfix));
            P(typeof(GCInventorySlotWithBoardController), "OnCreate", postfix: nameof(Hooks.BoardControllerCreatedPostfix));
            return $"v{VERSION}, {ok}/{total} hooks, {Layouts.Config.Layouts.Count} layouts";
        }
    }

    internal static class Hooks
    {
        // ---- placement rule (both worlds): the single board fit test used by drag/drop, auto-fit and GC AutoSort ----
        public static void StepTestPostfix(Entity slot, Entity slotable, PositionData positionData, Optional<Entity> requisition, ref Result __result)
        {
            if (!__result.Succeeded) return;
            try
            {
                var mask = Layouts.GetMask(slot);
                if (mask == null) return;
                var fp = Footprint(slotable, positionData.Address, positionData.Direction, requisition);
                if (fp == null) return;
                int r = Layouts.Check(mask, fp);
                if (r == 1) __result = Result.Fail("That cell is not part of a vest/pouch/pack block");
                else if (r == 2) __result = Result.Fail("Items cannot span two blocks");
            }
            catch (Exception e) { Plugin.WarnOnce("StepTest", e); }
        }

        internal static HashSet<Address> Footprint(Entity slotable, Address pivot, Direction dir, Optional<Entity> requisition)
        {
            IEnumerable<Address> profile;
            if (slotable.HasFootprintProfile()) profile = slotable.FootprintProfile();
            else
            {
                var size = ItemRequestSystem.Util.Get<SizeComponent>(slotable, requisition);
                if (size == null) return null;
                profile = size.ToFootprintProfile();
            }
            return BoardSystem.GenerateFootprint(profile, pivot, dir).addresses;
        }

        // ---- armour changed in strategy: re-check Belt/Backpack against the new mask (vanilla ValidateInventory path) ----
        public static void StrategySlotChangedPostfix(StrategyInventorySystem __instance, Entity slot, Entity slotable, bool added, InventoryParameters parameters)
        {
            if (!added || Enforcer.Busy) return;
            try
            {
                if (slot == null || !slot.HasInventorySlotType() || !slot.InventorySlotType().Is(CombatantSlots.Armour())) return;
                var ret = parameters.GetOrDefault<Optional<(Entity, IInventorySlotType)>>("returnInventory", StrategyInventoryParameters.Default);
                if (!ret.IsSet) return; // vanilla validates only when a return inventory is given; the Armory view re-checks lazily
                Enforcer.Enforce(__instance, Layouts.OwnerOf(slot), parameters, ret.Value.Item1, ret.Value.Item2, "armour changed");
            }
            catch (Exception e) { Plugin.WarnOnce("OnSlotChanged", e); }
        }

        // ---- UI: decorate every board view; switch on the dormant backpack row ----
        public static void BoardControllerCreatedPostfix(MonoBehaviour __instance)
        {
            try
            {
                if (__instance.GetComponent<XoBoardView>() == null) __instance.gameObject.AddComponent<XoBoardView>().Init(__instance);
                if (__instance.gameObject.name == "backpack")
                {
                    for (var t = __instance.transform.parent; t != null; t = t.parent)
                    {
                        if (t.name == "backpack_row")
                        {
                            if (!t.gameObject.activeSelf) { t.gameObject.SetActive(true); Log($"backpack row switched on ({__instance.GetType().Name})"); }
                            break;
                        }
                    }
                }
            }
            catch (Exception e) { Plugin.WarnOnce("BoardOnCreate", e); }
        }

        internal static void Log(string s) => Plugin.Log.Warn("[xo] inventory: " + s);
    }

    // Moves items that no longer fit the mask to the first valid cell (kit first, then backpack), else back to the base stores.
    internal static class Enforcer
    {
        public static bool Busy;

        public static int Enforce(StrategyInventorySystem sys, Entity owner, InventoryParameters parameters, Entity returnInventory, IInventorySlotType returnSlot, string why)
        {
            if (owner == null || Busy) return 0;
            int moved = 0, returned = 0;
            Busy = true;
            try
            {
                // We run in the middle of the game's swap of armours: the new one is still a request without its modules. Processing requests
                // now would lose them. Nothing we move is a request; the swap processes its own when it is done.
                var p = parameters.Copy().Set("validateInventory", false).Set("handleProcessItemRequestsCommand", false);
                foreach (var kind in new[] { CombatantSlots.Belt(), CombatantSlots.Backpack() })
                {
                    var os = owner.GetSlot(kind);
                    if (!os.IsSet || !os.Value.HasBoard()) continue;
                    Entity slot = os.Value;
                    var mask = Layouts.GetMask(slot);
                    if (mask == null) continue;
                    foreach (var item in sys.GetItemsOrPreviewedItemRequestsFromSlot(slot).ToList())
                    {
                        if (!item.HasAddress()) continue;
                        Address a = item.Address();
                        Direction d = item.HasDirection() ? (Direction)item.Direction() : Direction.Construct(Quaternion.identity);
                        var fp = Hooks.Footprint(item, a, d, Optional<Entity>.None);
                        if (fp == null || Layouts.Check(mask, fp) == 0) continue;
                        if (TryRelocate(sys, owner, item, p)) { moved++; continue; }
                        if (returnInventory == null) continue;
                        sys.RemoveFromSlot(slot, item, p);
                        sys.ReturnItemToInventory(returnInventory, returnSlot, item);
                        returned++;
                    }
                }
            }
            catch (Exception e) { Plugin.WarnOnce("Enforce", e); }
            finally { Busy = false; }
            if (moved + returned > 0) Hooks.Log($"layout enforced ({why}) on {owner}: {moved} item(s) moved to a free block, {returned} returned to stores");
            return moved + returned;
        }

        private static bool TryRelocate(StrategyInventorySystem sys, Entity owner, Entity item, InventoryParameters p)
        {
            var ignore = new List<Entity> { item };
            foreach (var kind in new[] { CombatantSlots.Belt(), CombatantSlots.Backpack() })
            {
                var os = owner.GetSlot(kind);
                if (!os.IsSet || !os.Value.HasBoard()) continue;
                var board = os.Value.Board().value;
                var dir = Direction.Construct(Quaternion.identity);
                foreach (var s in board.Slots)
                {
                    var pd = new PositionData { Address = s.address, Direction = dir };
                    if (sys.CanAddToSlot(os.Value, item, pd, p, ignore, Prerequisite.Types.All, false).Succeeded)
                    {
                        sys.AddToSlot(os.Value, item, p, pd);
                        return true;
                    }
                }
            }
            return false;
        }
    }
}
