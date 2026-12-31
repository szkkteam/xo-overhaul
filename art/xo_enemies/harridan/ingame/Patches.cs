using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Components;
using Common.Systems;
using HarmonyLib;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems.AI;

namespace XoHarridanTest
{
    // Manual patches (one try/catch each): a missing target after a game update disables only that feature.
    internal static class Patches
    {
        public static void Apply(Harmony h)
        {
            Try(h, typeof(PrototypeGameObjectSystem), "ProduceGameObjectAndHandlePooling", nameof(ViewBuiltPostfix), "view swap after the actor GameObject is built");
            Try(h, typeof(GCAISystem), "GetUnits", nameof(AiUnitsPostfix), "passive: skip AI turns");
            Try(h, typeof(OverwatchSystem), "SelectOverwatchReaction", nameof(OverwatchPostfix), "passive: no reaction fire");
        }

        private static void Try(Harmony h, Type t, string method, string postfix, string what)
        {
            try
            {
                var m = AccessTools.Method(t, method);
                if (m == null) { HarridanLifecycle.W("patch target missing: " + t.Name + "." + method + " (" + what + " disabled)"); return; }
                h.Patch(m, postfix: new HarmonyMethod(typeof(Patches), postfix));
                HarridanLifecycle.W("patched " + t.Name + "." + method + " (" + what + ")");
            }
            catch (Exception ex) { HarridanLifecycle.W("patch failed " + t.Name + "." + method + ": " + ex.Message); }
        }

        // PrototypeGameObjectSystem.ProduceGameObjectAndHandlePooling(Entity entity, PrototypeComponent old, PrototypeComponent new):
        // the entity's GameObject now exists. Name may not be set yet at this point, so the check runs next frame (HarridanHost).
        public static void ViewBuiltPostfix(Entity entity)
        {
            try
            {
                if (entity == null || !entity.HasGameObject()) return;
                GameObject go = entity.GameObject().value;
                if (go != null && go.GetComponent<AActorDataBehaviour>() != null) HarridanState.PendingViews.Add(entity);
            }
            catch { }
        }

        public static void AiUnitsPostfix(ref IEnumerable<Entity> __result)
        {
            if (HarridanState.Passive.Count == 0 || __result == null) return;
            __result = __result.Where(e => !HarridanState.Passive.Contains(e)).ToList();
        }

        public static void OverwatchPostfix(Entity overwatcher, ref Optional<BaseConflict> __result)
        {
            if (HarridanState.Passive.Count > 0 && overwatcher != null && HarridanState.Passive.Contains(overwatcher))
                __result = Optional<BaseConflict>.None;
        }
    }
}
