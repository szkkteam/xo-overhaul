using Artitas;
using HarmonyLib;

namespace XoDevTools
{
    // While the console has keyboard focus (or the mouse is over it) the game's InputSystem
    // must not turn keys/clicks into game hotkeys. The game already skips key events when a
    // uGUI input field is focused; we answer "yes, focused" through the same check.
    [HarmonyPatch(typeof(Common.Input.InputSystem), "IsFocusedOnUIInputField")]
    internal static class InputFocusPatch
    {
        [HarmonyPostfix]
        private static void Postfix(ref bool __result)
        {
            if (DevState.BlockGameInput) __result = true;
        }
    }

    // God mode: every HP/stun write ends in Entity.AddHitPoints / AddStun(min, value, max).
    // For the protected Xenonaut set, never let HP drop or stun rise.
    [HarmonyPatch(typeof(Entity), nameof(Entity.AddHitPoints), new[] { typeof(float), typeof(float), typeof(float) })]
    internal static class GodHitPointsPatch
    {
        [HarmonyPrefix]
        private static void Prefix(Entity __instance, ref float value) => Apply(__instance, ref value);

        internal static void Apply(Entity __instance, ref float value)
        {
            if (!DevState.God || !DevState.Protected.Contains(__instance) || !__instance.HasHitPoints()) return;
            float cur = __instance.HitPoints().Value;
            if (value < cur) value = cur;
        }
    }

    [HarmonyPatch(typeof(Entity), nameof(Entity.AddStun), new[] { typeof(float), typeof(float), typeof(float) })]
    internal static class GodStunPatch
    {
        [HarmonyPrefix]
        private static void Prefix(Entity __instance, ref float value) => Apply(__instance, ref value);

        internal static void Apply(Entity __instance, ref float value)
        {
            if (!DevState.God || !DevState.Protected.Contains(__instance) || !__instance.HasStun()) return;
            float cur = __instance.Stun().Value;
            if (value > cur) value = cur;
        }
    }

    // Ground combat builds GlobalEntity (GlobalWorldConfiguration), which overrides both methods
    // without calling base — so the Entity patches above never fire there. Patch the overrides too.
    [HarmonyPatch(typeof(GlobalEntity), nameof(GlobalEntity.AddHitPoints), new[] { typeof(float), typeof(float), typeof(float) })]
    internal static class GodHitPointsGlobalPatch
    {
        [HarmonyPrefix]
        private static void Prefix(GlobalEntity __instance, ref float value) => GodHitPointsPatch.Apply(__instance, ref value);
    }

    [HarmonyPatch(typeof(GlobalEntity), nameof(GlobalEntity.AddStun), new[] { typeof(float), typeof(float), typeof(float) })]
    internal static class GodStunGlobalPatch
    {
        [HarmonyPrefix]
        private static void Prefix(GlobalEntity __instance, ref float value) => GodStunPatch.Apply(__instance, ref value);
    }
}
