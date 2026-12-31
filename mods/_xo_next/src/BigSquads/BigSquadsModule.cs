using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Artitas.Components;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using Common.Util;
using HarmonyLib;
using I2.Loc;
using Strategy.Components.Aircraft;
using Strategy.Data.Missions.General;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Stats;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.GroundCombat.Components;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.BigSquads
{
    // Where the game breaks or loses soldiers once a dropship is bigger, or full, more often than in vanilla.
    internal sealed class BigSquadsModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            int hooks = 0;
            var wreck = AccessTools.Method(typeof(WreckageSiteMission), "CreateStrikeTeam", new[] { typeof(Entity), typeof(Entity[]), typeof(Entity[]) });
            if (wreck != null && wreck.IsStatic && wreck.ReturnType == typeof(Entity) && HasParameter(wreck, "recoveredCrew", typeof(Entity[])))
            {
                harmony.Patch(wreck,
                    prefix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.Prefix)),
                    postfix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.Postfix)));
                hooks++;
            }
            else Overhaul.Log.Error("[xo] bigsquads: WreckageSiteMission.CreateStrikeTeam not found in the expected form, more than 16 survivors of a shot-down dropship will fail");

            var lost = AccessTools.Method(typeof(AirCombatMission), "SimulateUFOInterceptsDropship");
            if (lost != null && lost.IsStatic && lost.ReturnType == typeof(MissionCombatResult) && HasParameter(lost, "mission", typeof(Entity)))
            {
                harmony.Patch(lost, postfix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.ResultPostfix)));
                hooks++;
            }
            else Overhaul.Log.Error("[xo] bigsquads: AirCombatMission.SimulateUFOInterceptsDropship not found in the expected form, a dropship that meets a UFO ends the game as in vanilla");

            var crash = AccessTools.Method(typeof(XenonautAircraftSystem), "OnXenonautAircraftCrashed", new[] { typeof(Entity) });
            if (crash != null && WreckHooks.Is != null && WreckHooks.Overlaps != null && PatchProcessor.GetOriginalInstructions(crash).Count(c => c.Calls(WreckHooks.Is)) == 1)
            {
                harmony.Patch(crash, transpiler: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.CrashTranspiler)));
                hooks++;
            }
            else Overhaul.Log.Error("[xo] bigsquads: XenonautAircraftSystem.OnXenonautAircraftCrashed not found in the expected form, the crew of a shot-down Dragonfly or Pegasus dies as in vanilla");

            var off = AccessTools.Method(typeof(StrikeTeamSystem), "UnAssignActorFromStrikeTeam", new[] { typeof(Entity), typeof(Entity), typeof(IInventorySlotType), typeof(bool), typeof(bool) });
            var on = AccessTools.Method(typeof(StrikeTeamSystem), "AssignActorToStrikeTeamSlot", new[] { typeof(Entity), typeof(Entity), typeof(Entity), typeof(IInventorySlotType), typeof(bool), typeof(bool) });
            if (off != null && on != null
                && HasParameter(off, "actor", typeof(Entity)) && HasParameter(off, "returnTarget", typeof(Entity)) && HasParameter(off, "type", typeof(IInventorySlotType)) && HasParameter(off, "populateLoadoutInventory", typeof(bool))
                && HasParameter(on, "returnTarget", typeof(Entity)) && HasParameter(on, "populateLoadoutInventory", typeof(bool)))
            {
                // Only together: each of them alone would leave the gear in the wreck.
                harmony.Patch(off, prefix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.OffPrefix)));
                harmony.Patch(on, prefix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.OnPrefix)));
                hooks += 2;
            }
            else Overhaul.Log.Error("[xo] bigsquads: StrikeTeamSystem.(Un)AssignActor.. not found in the expected form, the gear of a shot-down crew is lost as in vanilla");

            var empty = AccessTools.Method(typeof(XenonautSquadronSystem), "RemoveRecoverableParticipantsFromSquadron", new[] { typeof(Entity) });
            if (empty != null && empty.IsStatic && HasParameter(empty, "squadron", typeof(Entity)))
            {
                harmony.Patch(empty, prefix: new HarmonyMethod(typeof(WreckHooks), nameof(WreckHooks.EmptySquadronPrefix)));
                hooks++;
            }
            else Overhaul.Log.Error("[xo] bigsquads: XenonautSquadronSystem.RemoveRecoverableParticipantsFromSquadron not found in the expected form, a shot-down dropship leaves its finished flight in the save as in vanilla");

            var spawn = AccessTools.Method(typeof(GroundCombatInitialization), "SpawnActorsForPlayer");
            if (spawn != null
                && HasParameter(spawn, "player", typeof(Entity))
                && HasParameter(spawn, "units", typeof(IEnumerable<CombatantConfig>))
                && HasParameter(spawn, "spawnRegions", typeof(List<GroundCombatInitialization.SpawnRegionAllotment>)))
            {
                harmony.Patch(spawn, prefix: new HarmonyMethod(typeof(DeployHooks), nameof(DeployHooks.Prefix)));
                hooks++;
            }
            else Overhaul.Log.Error("[xo] bigsquads: SpawnActorsForPlayer not found in the expected form, vanilla deployment order kept");

            var evac = AccessTools.Method(typeof(GroundCombatMission), "EVACPhase", new[] { typeof(Entity) });
            var text = AccessTools.Method(typeof(StaticLocalization), "TranslateAsTerm");
            if (evac != null && evac.IsStatic && HasParameter(evac, "mission", typeof(Entity)))
            {
                harmony.Patch(evac, prefix: new HarmonyMethod(typeof(RescueHooks), nameof(RescueHooks.EvacPrefix)));
                hooks++;
                // Only together: the text describes what the first hook does.
                if (text != null && text.ReturnType == typeof(string))
                {
                    harmony.Patch(text, postfix: new HarmonyMethod(typeof(RescueHooks), nameof(RescueHooks.TextPostfix)));
                    hooks++;
                }
                else Overhaul.Log.Error("[xo] bigsquads: StaticLocalization.TranslateAsTerm not found, the launch warning keeps its vanilla text");
            }
            else Overhaul.Log.Error("[xo] bigsquads: GroundCombatMission.EVACPhase not found in the expected form, rescued soldiers without a free seat go missing as in vanilla");
            return hooks + "/9 hooks";
        }

        private static bool HasParameter(MethodInfo method, string name, Type type) =>
            method.GetParameters().Any(p => p.Name == name && p.ParameterType == type);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() { }
    }

    // A shot-down dropship puts its crew into masters/strike_teams/default (16 seats) and throws above that. The
    // original runs with the first 16; the rest get extra seats on this one team, which only lives inside the wreck
    // mission. The later steps go over the seats, so everybody returns to base.
    internal static class WreckHooks
    {
        // The game leaves a wreck with survivors only if GenerateWreckageSite is the ONLY flag of the aircraft (Is = exactly equal):
        // true for the Skyhawk. The Pegasus has two flags more, so its crew was killed; the Dragonfly gets the flag from our patch
        // beside CanBeReplaced. Asking "has it" instead, as the game does for UFOs, changes nothing for aircraft without the flag.
        internal static readonly MethodInfo Is = AccessTools.Method(typeof(DataLoadedEnum<AircraftMeta>), "Is", new[] { typeof(AircraftMeta) });
        internal static readonly MethodInfo Overlaps = AccessTools.Method(typeof(DataLoadedEnum<AircraftMeta>), "Overlaps", new[] { typeof(AircraftMeta) });

        public static IEnumerable<CodeInstruction> CrashTranspiler(IEnumerable<CodeInstruction> code) => code.MethodReplacer(Is, Overlaps);

        // A dropship that meets a UFO gets no air battle, the game writes the result itself and leaves out what a battle would bring
        // along. Three places read it and crash: ProcessACAchievements (History, health of the UFOs; only after Autoresolve),
        // ApplyCampaignModifications, and the statistics at the end of the campaign (health of the UFOs). All of it is unchanged.
        public static void ResultPostfix(Entity mission, MissionCombatResult __result)
        {
            try
            {
                __result.CampaignModifications ??= new Template().AsReference(); // nothing to change
                foreach (var plane in mission.MissionCombatants())
                {
                    var changes = __result.CombatantModifications.FirstOrDefault(t => t.Get<GUIDReferenceComponent>().Equals(plane.Guid()));
                    if (changes == null) continue;
                    if (changes.Get<HitPoints>() == null) changes.Add(plane.HitPoints().Copy());
                    if (changes.Get<HistoryComponent>() == null) changes.Add(plane.HasHistory() ? plane.History().Copy() : new HistoryComponent());
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.LostDropship", e); }
        }

        // The game crashes an aircraft inside a change of an entity, where every change waits its turn: "this gun goes into the cargo" and
        // "delete what the man carries" then both hit the gun, and the crew's gear is gone. In the wreck the men got new gear from the
        // stores, and that was deleted with the wreck's team. So the gear stays on the men, and goes to the stores when they are home.
        // Asked for the man's own aircraft: for a Skyhawk, DisbandAircraft takes the same men off a second time, with the base as target.
        public static void OffPrefix(Entity actor, ref Entity returnTarget, ref IInventorySlotType type, ref bool populateLoadoutInventory)
        {
            try
            {
                if (!populateLoadoutInventory) return;
                if (ShotDown(actor)) { populateLoadoutInventory = false; return; }
                if (!IsWreckTeam(returnTarget)) return;
                Entity home = actor.HasAssignedPersonnelOwner() ? actor.AssignedPersonnelOwner().Value : null;
                if (home == null || !home.HasInventorySlot(MainBaseSlots.Stores()) || actor.World.IsMutationDelayed()) { populateLoadoutInventory = false; return; }
                returnTarget = home;
                type = MainBaseSlots.Stores();
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.GearOff", e); }
        }

        public static void OnPrefix(Entity returnTarget, ref bool populateLoadoutInventory)
        {
            try { if (IsWreckTeam(returnTarget)) populateLoadoutInventory = false; }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.GearOn", e); }
        }

        private static bool ShotDown(Entity actor)
        {
            var team = StrikeTeamSystem.GetStrikeTeamOfActor(actor);
            return team.IsSet && team.Value.HasAircraftStateMachine() && team.Value.AircraftStateMachine().State == AircraftStateMachineComponent.States.Crashed
                && team.Value.AircraftMeta().Overlaps(AircraftMeta.GenerateWreckageSite());
        }

        private static bool IsWreckTeam(Entity team) =>
            team != null && team.HasParticipatingMission() && team.ParticipatingMission().Value.Mission()?.Is<WreckageSiteMission>() == true;

        // A squadron without aircraft is cleaned up. If it was on its way to a mission, the game first looks for rescued soldiers aboard and
        // throws, so the finished flight was never removed and stayed in every later save.
        public static bool EmptySquadronPrefix(Entity squadron)
        {
            try { return squadron.HasSquadronMembers(); }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.EmptySquadron", e); return true; }
        }

        public static void Prefix(ref Entity[] recoveredCrew, out Entity[] __state)
        {
            __state = null;
            try
            {
                // The team does not exist yet; the original creates it from this template and then compares the same number.
                int seats = StrategyConstants.DEFAULT_STRIKE_TEAM.Get().Get<TemplateRelationshipsComponent>()
                    .ManyLinkTemplates[typeof(InventorySlotsLink)]
                    .Select(slot => slot.Get().Get<StrikeTeamSlotPreferredPositionsComponent>()).First(p => p != null).Count;
                if (recoveredCrew == null || recoveredCrew.Length <= seats) return;
                __state = recoveredCrew.Skip(seats).ToArray();
                recoveredCrew = recoveredCrew.Take(seats).ToArray();
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.WreckSeats", e); }
        }

        public static void Postfix(Entity __result, Entity[] __state)
        {
            if (__state == null) return;
            int seated = 0, vanillaSeats = 0;
            try { vanillaSeats = StrikeTeamSystem.GetStrikeTeamSlots(__result).Count(); }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.WreckCount", e); } // only for the names of the seats and the log
            foreach (var actor in __state)
            {
                try
                {
                    var seat = StrikeTeamSystem.GetEmptyStrikeTeamSlot(__result).GetOrDo(() => AddSeat(__result, vanillaSeats));
                    __result.World.GetSystem<StrikeTeamSystem>().AssignActorToStrikeTeamSlot(actor, seat, __result,
                        AircraftSlots.Cargo(), populateLoadoutInventory: true, cleanupFailedItemRequests: true);
                }
                catch (Exception e) { Overhaul.ErrorOnce("bigsquads.Wreck", e); }
                if (actor.HasAssignedStrikeTeamSlot()) { seated++; continue; }
                // Safety net: straight home, unhurt. He keeps his gear on.
                try { ActorAssignmentSystem.ReturnActorToBase(actor); }
                catch (Exception e) { Overhaul.ErrorOnce("bigsquads.ReturnToBase", e); }
            }
            Overhaul.Log.Error($"[xo] bigsquads: crashed dropship with {vanillaSeats + __state.Length} soldiers, {seated} extra seats added to the wreck team, {__state.Length - seated} sent straight to base");
        }

        // Same as StrikeTeamSystem.GenerateStrikeTeamSlots. The position is only used by deployment and by the
        // aircraft screen, neither of which ever sees this team, so an existing seat's position is reused: it stays
        // inside the slot's board.
        private static Entity AddSeat(Entity team, int vanillaSeats)
        {
            var seats = StrikeTeamSystem.GetStrikeTeamSlots(team).ToList();
            int index = seats.Count;
            var model = seats[index % Math.Max(1, vanillaSeats)];
            return team.World.CreateEntity().CreateStrikeTeamSlot(index, $"Strike Team Slot {index + 1}", index)
                .AddPosition(model.Position().value)
                .AddRotation(model.Rotation().value)
                .LinkToCarrier(model.Carrier().Value);
        }
    }

    // Soldiers rescued on a mission are hired and then need a seat; whoever finds none is declared missing. Sixteen
    // starters fill the Skyhawk, so here they go straight to their base instead.
    internal static class RescueHooks
    {
        public static void EvacPrefix(Entity mission)
        {
            try
            {
                // Counted by owner, as the original does. Dead and missing soldiers have already left the OnMission
                // state in the phase before this one.
                Entity owner = mission.World.GetPlayer(XenonautsConstants.Players.XENONAUT);
                var squad = mission.MissionCombatants()
                    .Where(a => a.IsLinkedToOwner(owner) && IsOnMission(a)).ToList();
                if (squad.Count == 0) return;
                var team = mission.MissionParticipants().FirstOrDefault(p => p.IsLinkedToOwner(owner));
                if (team == null) return;
                // Counted by free seats, not by heads: after loading during the mission the crew in the seats may not count as OnMission any more,
                // then the original sees three men for sixteen seats, asks for a free one and the game ends with an error (rescue test of 2026-12-29).
                int seats = StrikeTeamSystem.GetStrikeTeamSlots(team).Count(), free = StrikeTeamSystem.GetEmptyStrikeTeamSlots(team).Count();
                var standing = squad.Where(a => !a.HasAssignedStrikeTeamSlot()).ToList(); int over = standing.Count - free;
                if (over <= 0) return;

                int home = 0;
                foreach (var actor in standing.OrderBy(a => a.HasAssignedPersonnelOwner() ? 0 : 1).Take(over).ToList())
                {
                    try { SendHome(actor); }
                    catch (Exception e) { Overhaul.ErrorOnce("bigsquads.SendHome", e); }
                    if (!IsOnMission(actor)) { home++; continue; }
                    // What the game does with whoever finds no seat; anything else would end it here.
                    try { actor.History().MarkAsMIA(); ActorAssignmentSystem.MissingInAction(actor); }
                    catch (Exception e) { Overhaul.ErrorOnce("bigsquads.Missing", e); }
                }
                Overhaul.Log.Error($"[xo] bigsquads: {squad.Count} soldiers on the mission, {seats} seats, {free} free, {home} of {over} without a seat sent straight to base");
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.Evac", e); }
        }

        private static bool IsOnMission(Entity actor) => actor.ActorAssignmentStateMachine().IsInState(ActorAssignment.OnMission);

        private static void SendHome(Entity actor)
        {
            // First the state: the original skips everybody who is no longer OnMission.
            if (actor.HasParticipatingMission()) actor.DetachFromParticipatingMission();
            ActorAssignmentSystem.ReturnActorToBase(actor);
            if (IsOnMission(actor)) throw new InvalidOperationException("a rescued soldier could not be sent to base"); // it refuses silently

            // Same as StrikeTeamSystem.UnAssignActorFromStrikeTeam: at the base, gear lies in the stores and the
            // soldier only holds requests for it.
            Entity geoBase = actor.AssignedPersonnelOwner();
            var inventory = actor.World.GetSystem<StrategyInventorySystem>();
            inventory.ReturnItemsInSourceInventoryToSlotOnTargetInventory(geoBase, MainBaseSlots.Stores(), actor);
            var parameters = StrategyInventoryParameters.Default.Copy()
                .Set("applyAddRemoveEffects", false).Set("applyPrerequisiteCost", false).Set("triggerSnapshotRequest", false)
                .Set("processItemRequests", false).Set("ignoreItemRequests", false).Set("cleanupFailedItemRequests", true);
            inventory.ApplyInventoryTemplateToInventory(actor, actor.InventoryTemplate().value.Get(), ((IItemRequestStrategy)GeoBaseItemRequestStrategy.Default).AsOptional(), parameters);
        }

        // Both launch dialogs (aircraft and Armory) use this one text: "... will not be extracted and will be lost."
        public static void TextPostfix(StaticLocalization __instance, ref string __result)
        {
            // Runs for every fixed text of the game: an exception here would break all of them.
            try
            {
                if (!ReferenceEquals(__instance, StrategyTranslation.DIALOG_DROPSHIP_RECOVERABLE_MESSAGE)) return;
                if (LocalizationManager.CurrentLanguageCode?.StartsWith("en", StringComparison.OrdinalIgnoreCase) != true) return;
                __result = "There are {0} recoverable soldiers at the destination not assigned to the dropship. \n\n" +
                           "If you rescue more soldiers than the dropship has free seats, the others return to base on their own. Would you like to continue?";
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.Text", e); }
        }
    }

    // A dropship's spawn region accepts soldiers while one of its own tiles is free. A soldier whose seat lies outside
    // the region uses none of them, so he must spawn before the soldiers inside have taken them all. Otherwise he is
    // skipped, his gear is lost and the mission result screen throws, because it expects a result for everybody.
    // Units spawn last-listed first.
    internal static class DeployHooks
    {
        public static void Prefix(Entity player, ref IEnumerable<CombatantConfig> units, List<GroundCombatInitialization.SpawnRegionAllotment> spawnRegions)
        {
            try
            {
                if (!string.Equals(player.Name()?.value, XenonautsConstants.Players.XENONAUT.value, StringComparison.OrdinalIgnoreCase)) return;
                var list = units.ToList();
                var outside = new HashSet<CombatantConfig>(list.Where(u => IsOutside(u, spawnRegions)));
                if (outside.Count > 0) units = list.OrderBy(u => outside.Contains(u) ? 1 : 0).ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("bigsquads.Deploy", e); }
        }

        private static bool IsOutside(CombatantConfig unit, List<GroundCombatInitialization.SpawnRegionAllotment> spawnRegions)
        {
            var template = unit.Combatant?.Get();
            var seat = template?.Get<PositionComponent>();
            var wanted = template?.Get<SpawnPointComponent>();
            if (seat == null || wanted == null) return false;
            var regions = spawnRegions.Where(r => r.SpawnPoint.Accepts(wanted)).ToList();
            return regions.Count > 0 && !regions.Any(r => r.RemainingOptions.Contains(StrikeTeamSystem.GetDeploymentAddress(r.SpawnRegion, seat.value)));
        }
    }
}
