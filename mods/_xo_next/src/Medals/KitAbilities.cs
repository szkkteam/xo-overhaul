using System.Collections.Generic;
using Xenonauts.Common.Components.Combatant;

namespace XoOverhaul.Medals
{
    // The abilities whose code is in TuCost: they change what handling the kit costs. Their ids are those of medals.json.
    internal static class KitAbilities
    {
        public const string LOCK_AND_LOAD = "lock_and_load", QUICK_PIN = "quick_pin", FIELD_MEDIC = "field_medic";
        public const float LOCK_AND_LOAD_FACTOR = 0.5f, QUICK_PIN_FACTOR = 0.7f, FIELD_MEDIC_FACTOR = 0.5f;

        private static readonly HashSet<string> All = new HashSet<string> { LOCK_AND_LOAD, QUICK_PIN, FIELD_MEDIC };

        // Filled by TuCostModule with the abilities whose hooks are in place.
        public static readonly HashSet<string> Live = new HashSet<string>();

        // Every other ability lives in the medals module itself. Lock and Load needs the kit layouts of the inventory module.
        public static bool IsLive(string ability) =>
            !All.Contains(ability) || Live.Contains(ability) && (ability == QUICK_PIN || ability == FIELD_MEDIC || XoInventory.Layouts.Config.Layouts.Count > 0);

        public static bool Has(HistoryComponent history, string ability) => MedalsModule.Config != null && MedalStore.Has(MedalsModule.Config, history, ability);
    }
}
