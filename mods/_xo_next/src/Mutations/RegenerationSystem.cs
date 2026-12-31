using System;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Events;
using Artitas.Utils;
using Artitas.Systems;
using Common.Components;
using Common.FSM.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Mutations
{
    // Health for mutated soldiers at the start or the end of each turn of their own side, while they are conscious. Not the
    // game's ability "Regenerate HP": a unit can carry only one of that name, so a Paragon suit or an Automed would
    // replace the mutation, or the other way round. This way all of them add up.
    public class RegenerationSystem : EventSystem
    {
        [Subscriber]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report) => Plan(report, MutationConfig.REGENERATE_START);

        [Subscriber]
        public void OnTurnEnd(PhaseStepReport<GCPhases.TurnEnd, Steps.Begin> report) => Plan(report, MutationConfig.REGENERATE);

        private void Plan(IPhaseStepReport report, string effect)
        {
            try
            {
                var config = MutationsModule.Config;
                if (config == null) return;
                Entity owner = report.GetParameter0<GCTurnParameters>().TurnOwner;
                foreach (var unit in World.FindGroup<CombatantsGroup>().Where(c => c.HasHistory() && c.HasOwner() && c.Owner().Value.Equals(owner)).ToList())
                {
                    int health = MutationStore.PerMission(config, unit.History(), effect);
                    if (health > 0) report.AddPromise(() => Heal(unit, health));
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.Regeneration", e); }
        }

        private static void Heal(Entity unit, int health)
        {
            try
            {
                if (!unit.IsAlive() || !unit.IsCombatantConscious()) return;
                if (!unit.IsMemberOfOnBoard() && !BigMachines.RidersModule.IsRider(unit)) return; // a rider is off the board, but he is there
                float missing = (float)Math.Ceiling(unit.HitPoints().Maximum - unit.HitPoints().Value);
                if (missing > 0) DamageSystem.AdjustHpStunAndBleed(unit, Math.Min(health, missing), 0, DataLoadedEnums.DamageType.Heal());
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.Heal", e); }
        }
    }
}
