using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Boards.System;
using HarmonyLib;
using UnityEngine;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.BigMachines
{
    // The guns turn, the hull does not: no turn before a shot, no time units for it, all round.
    internal sealed class TurretModule : Part
    {
        public override string Name => "turret";

        protected override string Start(Harmony h)
        {
            HarmonyMethod Hook(string name) => new HarmonyMethod(typeof(TurretModule), name);
            h.Patch(Method(typeof(TurnAct), "NeedsToTurnToFace"), postfix: Hook(nameof(NeedsTurnPostfix)));
            h.Patch(Method(typeof(TurnAct), "IsFreeTurn"), postfix: Hook(nameof(FreeTurnPostfix)));
            h.Patch(Method(typeof(ResolveConflictAct), "TryActivate"), prefix: Hook(nameof(ShotPrefix)));
            return "shots without turning the hull";
        }

        // Every item has its own copy of its abilities, so this touches only his weapons. After loading they are new.
        public override void Tick(World world)
        {
            foreach (Entity machine in Machines.Live)
                foreach (Entity weapon in Weapons(machine)) NoFacing(weapon);
        }

        private static void NoFacing(Entity weapon)
        {
            var abilities = weapon.Abilities();
            if (abilities == null) return;
            foreach (var ability in abilities.value.Values) ability.Metadata[GroundCombatConstants.META_MUST_FACE_TO_USE] = false;
        }

        internal static IEnumerable<Entity> Weapons(Entity machine) =>
            machine.GetInventoryOfSlot(CombatantSlots.Primary()).Concat(machine.GetInventoryOfSlot(CombatantSlots.Secondary()));

        public static void NeedsTurnPostfix(Entity attacker, ref bool __result)
        {
            if (__result && MachinesModule.Turret.Live && Machines.IsBig(attacker)) __result = false;
        }

        public static void FreeTurnPostfix(Entity actor, bool isShotSequence, ref bool __result)
        {
            if (!__result && isShotSequence && MachinesModule.Turret.Live && Machines.IsBig(actor)) __result = true;
        }

        public static void ShotPrefix(ResolveConflictAct __instance)
        {
            if (!MachinesModule.Turret.Live || !Machines.IsBig(__instance.Actor)) return;
            try
            {
                var conflict = __instance.Conflict;
                // Once more right before the shot. Otherwise the game turns the hull first, and drops the shot without a word if a
                // new enemy comes into sight on the way.
                if (Weapons(__instance.Actor).Contains(conflict.AbilitySource)) NoFacing(conflict.AbilitySource);
                Address at = conflict.TargetAddress;
                var view = PuppetModule.Of(__instance.Actor);
                view?.Brace(conflict.AbilitySource);
                view?.AimAt(at.position + Machines.Board.GetTotalMaxOffsetVector3(at) + Vector3.up * 0.7f);
                MachinesModule.Turret.Say($"{Machines.NameOf(conflict.AbilitySource)} at {Machines.NameOf(conflict.Target)}, hull stays {__instance.Actor.Direction().value}" + (view == null ? " (no puppet to turn)" : $", turret to {view.WantedYaw(at.position):0} degrees"));
            }
            catch (Exception e) { MachinesModule.Turret.Fail("shot", e); }
        }
    }
}
