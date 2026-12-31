using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Artitas;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Systems;

// Wings of up to five aircraft. Nothing here is written into a save.
namespace XoOverhaul.BigWings
{
    /// <summary>
    /// Fights, keys and windows that can hold five aircraft on each side. Always on: our data sends alien wings of four and five, and a save
    /// may hold a squadron of five. How many of OURS may fly together is the switch `bigwings`.
    /// </summary>
    internal sealed class WingsModule : IModule
    {
        internal const int VANILLA = 3, FIVE = 5;
        internal static bool Ready;

        /// <summary>What the two add-member gates and the launch window allow.</summary>
        public static int Max() => BigWingsModule.On ? FIVE : VANILLA;
        /// <summary>What a window can show.</summary>
        public static int Shown() => FIVE;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony h)
        {
            // The gates last: when a hook before them does not fit, no squadron of five can be made.
            Points.Hook(h);
            Hud.Hook(h);
            Windows.Hook(h);
            var gates = new[] { "CanAddToSquadronSlow", "CanAddAircraftToSquadronFast" };
            foreach (var name in gates)
                h.Patch(Need(typeof(XenonautSquadronSystem), name), transpiler: new HarmonyMethod(typeof(WingsModule), nameof(GateTranspiler)));
            Ready = true;
            return $"fights and windows hold {FIVE} on each side, {gates.Length} gates";
        }

        // The windows loop to a "static readonly" constant. Mono copies such a number into a method when it compiles it, so it must be
        // raised before the windows run for the first time, and after the constants themselves exist: exactly here. The gates no longer read it.
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.Strategy) Constant(FIVE);
        }

        // unpatched gates read the constant again
        public void Stop() { if (Ready) Constant(VANILLA); Ready = false; }

        private static void Constant(int n) =>
            (AccessTools.Field(typeof(StrategyConstants), "SQUADRON_MAX_SIZE") ?? throw new MissingFieldException("StrategyConstants.SQUADRON_MAX_SIZE")).SetValue(null, n);

        internal static MethodInfo Need(Type t, string name) => AccessTools.DeclaredMethod(t, name) ?? throw new MissingMethodException(t.FullName, name);

        internal static IEnumerable<CodeInstruction> Swap(IEnumerable<CodeInstruction> code, FieldInfo field, MethodInfo by, string where)
        {
            var list = code.ToList(); int n = 0;
            foreach (var i in list)
                if (i.opcode == OpCodes.Ldsfld && Equals(i.operand, field)) { i.opcode = OpCodes.Call; i.operand = by; n++; }
            if (n != 1) throw new InvalidOperationException($"{where}: {field.Name} is read {n} times, expected once");
            return list;
        }

        private static readonly FieldInfo Size = AccessTools.Field(typeof(StrategyConstants), "SQUADRON_MAX_SIZE");
        internal static IEnumerable<CodeInstruction> GateTranspiler(IEnumerable<CodeInstruction> instructions, MethodBase __originalMethod) =>
            Swap(instructions, Size, AccessTools.Method(typeof(WingsModule), nameof(Max)), __originalMethod.Name);
        internal static IEnumerable<CodeInstruction> ShownTranspiler(IEnumerable<CodeInstruction> instructions, MethodBase __originalMethod) =>
            Swap(instructions, Size, AccessTools.Method(typeof(WingsModule), nameof(Shown)), __originalMethod.Name);
    }

    /// <summary>The switch: our own squadrons may have five aircraft instead of three.</summary>
    internal sealed class BigWingsModule : IModule
    {
        internal static bool On;
        public string Blocker(ContentPackState pack) => WingsModule.Ready ? null : "the module wings does not run";
        public string Start(string modPath, Harmony h) { On = true; return $"our squadrons may have {WingsModule.FIVE} aircraft"; }
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() { On = false; }
    }
}
