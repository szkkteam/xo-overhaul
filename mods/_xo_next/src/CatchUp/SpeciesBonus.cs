using System;
using Artitas;
using Artitas.Systems;
using HarmonyLib;
using Xenonauts.Strategy.Data.EntityEffects.MainBase;

namespace XoOverhaul.CatchUp
{
    // A study that gives a damage bonus against two species gave only the second one. The game's effect takes a copy of the whole table, changes
    // one species and puts the copy back, but while a project finishes nothing is put back before the end: the second effect copies the old
    // table and overwrites the first. So each effect waits for that end and runs alone, as the game itself does it in SetDictionaryCompEffect.
    // Nothing of ours is saved, and the table is still copied by the game.
    internal static class SpeciesBonus
    {
        private static readonly System.Reflection.MethodInfo Give = AccessTools.DeclaredMethod(typeof(DeltaSpeciesDamageModifiersEffect), "Apply", new[] { typeof(Entity) });

        internal static string Install(Harmony harmony)
        {
            try
            {
                if (Give == null) throw new MissingMethodException("DeltaSpeciesDamageModifiersEffect.Apply");
                harmony.Patch(Give, prefix: new HarmonyMethod(typeof(SpeciesBonus), nameof(ApplyPrefix)));
                return "species bonuses add up";
            }
            catch (Exception e)
            {
                Overhaul.ErrorOnce("catchup.SpeciesBonus.Install", e); // must not stop the module
                return "species bonus hook FAILED";
            }
        }

        public static bool ApplyPrefix(DeltaSpeciesDamageModifiersEffect __instance, Entity arg0)
        {
            try
            {
                if (arg0 == null || !arg0.World.IsMutationDelayed()) return true;
                arg0.World.ExecuteTaskAfterDelayedMutations(() =>
                {
                    try { Give.Invoke(__instance, new object[] { arg0 }); }
                    catch (Exception e) { Overhaul.ErrorOnce("catchup.SpeciesBonus.Late", e); }
                });
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.SpeciesBonus", e); return true; }
        }
    }
}
