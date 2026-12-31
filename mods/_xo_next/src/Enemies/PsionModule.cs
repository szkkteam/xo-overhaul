using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Components;
using Common.Content.DataStructures;
using Common.Mechanics.Factions;
using Common.UI.Toasts;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using Common.RPG;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;

namespace XoOverhaul.Enemies
{
    // A soldier under the control of a Psion Master stays there until the Master is pinned, stunned or killed (the last two
    // are vanilla's own rule). Nothing is stored: the running ability of the game, which it saves by itself, is the state.
    internal sealed class PsionModule : IModule
    {
        internal static UnitKind Master; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var root = JObject.Parse(File.ReadAllText(Path.Combine(modPath, "assembly", "common", "psion.json")));
            if ((int?)root["schema"] != 1) throw new FormatException($"psion.json has schema {root["schema"]}, expected 1");
            var master = new UnitKind { Species = (string)root["species"], Rank = (string)root["rank"] };
            if (string.IsNullOrEmpty(master.Species) || string.IsNullOrEmpty(master.Rank)) throw new FormatException("psion.json: species and rank are needed");
            harmony.Patch(Method(typeof(MindControlAbility), "EndOfTurnMindControlCountdown"), prefix: Hook(nameof(PsionHooks.CountdownPrefix)));
            harmony.Patch(Method(typeof(MindControlAbility), "StartMindControl"), prefix: Hook(nameof(PsionHooks.StartPrefix)));
            // After the prefixes of the Praetor and of the medals, which may decide who is pinned.
            harmony.Patch(Method(typeof(SuppressionSystem), "JoinLeaveSuppressedState"), postfix: Hook(nameof(PsionHooks.SuppressedPostfix)));
            harmony.Patch(Method(typeof(Ability), "CanCast"), postfix: Hook(nameof(PsionHooks.CanCastPostfix)));
            // Every end of a mission goes through the first one. The second is the teleport out of a UOO just before it.
            harmony.Patch(Method(typeof(GCToStrategyMissionReturnParameters), "HandleAutoExtract"), prefix: Hook(nameof(PsionHooks.MissionEndPrefix)));
            harmony.Patch(Method(typeof(SimpleCombatMissionGCObjective), "PerformTeleportsAndExplosions"), prefix: Hook(nameof(PsionHooks.TeleportPrefix)));
            Master = master;
            return "6/6 hooks";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        private static HarmonyMethod Hook(string name) => new HarmonyMethod(typeof(PsionHooks), name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<PsionSystem>();
        }

        public void Stop() => Master = null;
    }

    internal static class PsionHooks
    {
        internal static bool IsMaster(Entity unit) => PsionModule.Master != null && CallerHooks.IsKind(unit, PsionModule.Master);

        // Not Suppression >= Bravery: a Praetor or an Unbroken comrade can keep a unit up beyond that.
        private static bool IsPinned(Entity unit) => unit.Has<SuppressedGroup>();

        // What he controls, also while the game still plays the scene before it.
        internal static List<AbilityState> Controls(Entity master) =>
            master.World.GetSystem<AbilitySystem>().GetActiveAbilities()
                .Where(s => s.Ability.Definition.ID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL && master.Equals(s.Source) && !s.IsDone()).ToList();

        public static bool CountdownPrefix(AbilityState state, ref bool __result)
        {
            try
            {
                if (!IsMaster(state.Source)) return true;
                __result = false; // not over yet
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.Countdown", e); return true; }
        }

        // The game hands the soldier over about two seconds after the attack. Pinned in between, he must not get him: the
        // control is over by then, and nothing would ever give the soldier back.
        // The same when the mission has ended in between, whoever controls.
        public static bool StartPrefix(AbilityState state, Entity target, Entity attacker, MindControlAbility.DoOnce safeToContinue)
        {
            try
            {
                if (!IsGone(target) && (!IsMaster(attacker) || !IsPinned(attacker))) return true;
                state.Stop();
                safeToContinue?.Do(); // the turn of the aliens waits for this
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.Start", e); return true; }
        }

        // Runs inside the change of his suppression. The game holds back everything that is changed in there, so he is not
        // marked as pinned yet, whatever the outcome. Do not ask here: Release asks a frame later.
        public static void SuppressedPostfix(Entity actor)
        {
            try
            {
                if (!IsMaster(actor) || Controls(actor).Count == 0) return;
                actor.World.QueueTask(() => Release(actor)); // not in the middle of the hit that pinned him
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.Suppressed", e); }
        }

        private static void Release(Entity master)
        {
            try
            {
                if (!master.IsAlive() || !IsMaster(master) || !IsPinned(master)) return;
                Entity turn = master.World.FindTagged<TurnOwnerPlayerTag>();
                foreach (var control in Controls(master))
                {
                    Entity soldier = control.Target;
                    control.Stop(); // the usual end follows by itself, with its message
                    if (soldier == null || !soldier.IsAlive() || !soldier.HasOwner() || !soldier.HasController() || soldier.Controller().Value.Equals(soldier.Owner().Value)) continue;
                    Medals.MedalAbilitySystem.Pinned(master, soldier);
                    if (turn == null || !turn.Equals(soldier.Owner().Value)) continue; // the aliens may be moving him just now
                    // In his own side's turn at once, so that a save before the camera work is safe, and as vanilla does it
                    // when a controller dies: with all his time units.
                    MindControlAbility.EndMindcontrol(control, null, default);
                    if (soldier.IsCombatantConsciousOnBoard() && !soldier.Has<SuppressedGroup>()) soldier.TimeUnitsToMaximum();
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.Release", e); }
        }

        // His mission is over: on his way home, missing, or a zombie.
        private static bool IsGone(Entity unit) => unit.HasHistory() && (unit.History().IsExtracted() || unit.History().IsMia() || unit.History().IsZombified());

        // Soldiers of this player whom somebody else controls, also ordinary Psyons.
        internal static List<Entity> Held(Entity player) =>
            player.World.FindGroup<CombatantsGroup>().Where(c => c.HasOwner() && c.Owner().Value.Equals(player)
                && c.HasController() && !c.Controller().Value.Equals(player) && !IsGone(c)).ToList();

        // The game decides by owner who comes home, but by controller whose gear is thrown away as an enemy's and whose
        // wounds stop counting. A held soldier came home without gear and with the penalty of his wound for good.
        // Only the controller changes: the aliens may be moving him just now, and the world ends in a moment.
        public static void MissionEndPrefix(Entity owner)
        {
            try
            {
                foreach (var soldier in Held(owner))
                    if (soldier.IsMemberOfOnBoard()) soldier.LinkToController(owner);
                    else soldier.DetachFromController(); // as vanilla ends a control
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.MissionEnd", e); }
        }

        // Or he stays behind while the others teleport and the ship blows up.
        public static void TeleportPrefix(Entity xenonautPlayer) => MissionEndPrefix(xenonautPlayer);

        // A safety net: nobody is held without a running control. In the player's own turn, as vanilla does it.
        internal static void ReturnStrays(Entity player)
        {
            var abilities = player.World.GetSystem<AbilitySystem>().GetActiveAbilities()
                .Where(s => s.Ability.Definition.ID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL && !s.IsDone()).ToList();
            foreach (var soldier in Held(player))
            {
                if (!soldier.IsCombatantConsciousOnBoard() || abilities.Any(s => soldier.Equals(s.Target))) continue;
                soldier.LinkToController(player);
                if (soldier.HasAIStatus()) soldier.RemoveAIStatus();
                if (soldier.HasBehavior()) soldier.RemoveBehavior();
                if (soldier.HasAILayerFunctions()) soldier.RemoveAILayerFunctions();
                if (!soldier.Has<SuppressedGroup>()) soldier.TimeUnitsToMaximum();
            }
        }

        // Runs for every ability of the game, in all screens: the cheap questions first.
        public static void CanCastPostfix(Ability __instance, Entity source, ref bool __result)
        {
            if (!__result || PsionModule.Master == null || source == null) return;
            try
            {
                if (__instance.Definition.ID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL_ATTACK && IsMaster(source) && (IsPinned(source) || Controls(source).Count > 0)) __result = false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.CanCast", e); }
        }
    }

    // Tells the player at the start of each of his turns who is held, by whom, and what to do about it.
    public class PsionSystem : EventSystem
    {
        [Subscriber]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report)
        {
            try
            {
                Entity player = report.GetParameter0<GCTurnParameters>().TurnOwner;
                if (PsionModule.Master == null || !player.Name().Equals(XenonautsConstants.Players.XENONAUT)) return;
                report.AddPromise(() =>
                {
                    try { PsionHooks.ReturnStrays(player); }
                    catch (Exception e) { Overhaul.ErrorOnce("psion.Strays", e); }
                    Tell(player);
                });
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.OnTurnReady", e); }
        }

        private void Tell(Entity player)
        {
            try
            {
                foreach (var master in World.FindGroup<CombatantsGroup>().Where(c => PsionHooks.IsMaster(c) && c.IsCombatantConsciousOnBoard()).ToList())
                    foreach (var control in PsionHooks.Controls(master))
                    {
                        Entity soldier = control.Target;
                        if (soldier == null || !soldier.IsAlive() || !soldier.HasOwner() || !soldier.Owner().Value.Equals(player)) continue;
                        World.QueueEvent(new ShowToastCommand($"{soldier.Name().value} is held by the {master.Name().value}. Pin it, stun it or kill it.", GroundCombatConstants.MESMERIZE_TOAST_LIFETIME));
                        if (SightSystem.IsCombatantVisibleForAnyLocalPlayer(soldier)) World.HandleEvent(new MessageTickerCommand(soldier, $"<color=\"purple\">Held by the {master.Name().value}</color>"));
                    }
            }
            catch (Exception e) { Overhaul.ErrorOnce("psion.Tell", e); }
        }
    }
}
