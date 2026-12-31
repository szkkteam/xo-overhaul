using System;
using System.Runtime.CompilerServices;
using Artitas;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts;
using Xenonauts.GroundCombat.Assets.Identifiers;
using Xenonauts.GroundCombat.Scripts;

namespace XoOverhaul.Enemies
{
    // The Chieftain wears the vanilla body "large_powerarmor_helmet", whose IK references are broken: aiming can hang
    // a shot. BruteIkRepair fills them in when such a body is switched on. While the module does not run, the Chieftain
    // gets the healthy body "large_heavy" instead.
    internal sealed class BruteIkModule : IModule, IFallback
    {
        private const string CHIEFTAIN_ARMOUR = "item/armour/xo_chieftain", SAFE_BODY = "large_heavy";

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            Patch(harmony);
            return "Chieftain body is repaired when it appears";
        }

        // Separate, so that a type missing after a game update fails here, where the shell catches it.
        [MethodImpl(MethodImplOptions.NoInlining)]
        private static void Patch(Harmony harmony)
        {
            var target = AccessTools.DeclaredMethod(typeof(HumanIkControl), "OnEnable") ?? throw new MissingMethodException(nameof(HumanIkControl), "OnEnable");
            harmony.Patch(target, prefix: new HarmonyMethod(typeof(BruteIkHooks), nameof(BruteIkHooks.OnEnablePrefix)));
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }

        // Every time, because content may be unloaded between screens.
        public void Fallback(string modPath, IContentPackLifecycle.Section section)
        {
            if (section != IContentPackLifecycle.Section.Strategy && section != IContentPackLifecycle.Section.GroundCombat) return;
            // Not loaded: no Chieftain in this mission.
            Overhaul.IfLoaded(CHIEFTAIN_ARMOUR)?.Add(new ArmorIdentifierComponent { value = SAFE_BODY });
        }

        public void Stop() { }
    }

    internal static class BruteIkHooks
    {
        // Runs for every human-shaped body that is switched on. The name of the prefab, because some bodies of soldiers lack the same references.
        public static void OnEnablePrefix(HumanIkControl __instance)
        {
            try { if (__instance.name.StartsWith("large_powerarmor", StringComparison.Ordinal) && BruteIkRepair.Repair(__instance)) Overhaul.Log.Warn("[xo] bruteik: repaired " + __instance.name); }
            catch (Exception e) { Overhaul.ErrorOnce("bruteik.OnEnable", e); }
        }
    }
}
