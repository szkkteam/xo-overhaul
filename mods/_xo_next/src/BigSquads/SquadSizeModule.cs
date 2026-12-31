using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.BigSquads
{
    // How many may board a dropship (Options, squadsize). Our dropships have twice the seats of the plain game's; the seats stay, only so many may be taken.
    // Asked only when somebody takes a seat in a dropship that stands in its hangar: whoever sits already stays, a dropship on its way and a rescued
    // soldier are never refused. The teams of base defence and other missions without a dropship are left alone. Nothing is saved.
    internal sealed class SquadSizeModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            void Hook(string name, string before, string after) => harmony.Patch(AccessTools.DeclaredMethod(typeof(StrikeTeamSystem), name) ?? throw new MissingMethodException(nameof(StrikeTeamSystem), name),
                before == null ? null : new HarmonyMethod(typeof(SquadSizeModule), before), after == null ? null : new HarmonyMethod(typeof(SquadSizeModule), after));
            Hook(nameof(StrikeTeamSystem.CanAssignActorToStrikeTeamSlot), null, nameof(MayPostfix));
            Hook(nameof(StrikeTeamSystem.GetEmptyStrikeTeamSlot), null, nameof(FirstPostfix));
            Hook(nameof(StrikeTeamSystem.GetEmptyStrikeTeamSlots), null, nameof(EmptyPostfix));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(StrikeTeamSystem), nameof(StrikeTeamSystem.AssignStartingSoldiersToStartingDropship)) ?? throw new MissingMethodException(nameof(StrikeTeamSystem), nameof(StrikeTeamSystem.AssignStartingSoldiersToStartingDropship)),
                prefix: new HarmonyMethod(typeof(SquadSizeModule), nameof(StartingPrefix)), finalizer: new HarmonyMethod(typeof(SquadSizeModule), nameof(StartingFinalizer)));
            Hook(nameof(StrikeTeamSystem.AssignActorToStrikeTeamSlot), nameof(AssignPrefix), null);
            var back = AccessTools.DeclaredMethod(typeof(AlienGroundMission.CustomStrikeTeam), nameof(AlienGroundMission.CustomStrikeTeam.TryClearTargetGeoBaseAndUnAssignActors)) ?? throw new MissingMethodException(nameof(AlienGroundMission.CustomStrikeTeam), nameof(AlienGroundMission.CustomStrikeTeam.TryClearTargetGeoBaseAndUnAssignActors));
            harmony.Patch(back, prefix: new HarmonyMethod(typeof(SquadSizeModule), nameof(ReturningPrefix)), finalizer: new HarmonyMethod(typeof(SquadSizeModule), nameof(ReturningFinalizer)));
            return $"6/6 hooks, {Options.Option.Of(Options.Option.SQUADSIZE).Name(Options.Choices.Value(Options.Option.SQUADSIZE))}";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() => _starting = _returning = false;

        // Free places under the choice, not counting these. null = no limit of ours: the standard, no dropship in its hangar, or one of an older save with the plain game's seats.
        private static int? Left(Entity team, bool anywhere, Func<Entity, Entity, bool> without = null)
        {
            int choice = Options.Choices.Value(Options.Option.SQUADSIZE);
            if (choice >= Options.Option.Of(Options.Option.SQUADSIZE).Standard || team == null || !team.HasAircraftStateMachine()) return null;
            if (!anywhere && !team.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Grounded)) return null;
            var seats = StrikeTeamSystem.GetStrikeTeamSlots(team).ToList();
            int? most = Options.Seats.Most(seats.Count, choice);
            return most - seats.Count(s => s.HasAssignedStrikeTeamMember() && !(without?.Invoke(s, s.AssignedStrikeTeamMember().Value) ?? false));
        }

        // Who takes the seat of another counts for him; who sits in this dropship already is not asked again (the game does so before the launch).
        public static void MayPostfix(Entity strikeTeam, Entity strikeTeamSlot, Entity actor, Prerequisite.Types variant, List<Entity> ignoredEntities, ref bool __result)
        {
            if (!__result || _returning || strikeTeam == null || actor == null || actor.HasRecoverable() || (variant & Prerequisite.Types.Cost) == 0) return;
            try
            {
                if (StrikeTeamSystem.IsActorAssignedToStrikeTeam(actor, strikeTeam)) return;
                if (Left(strikeTeam, false, (seat, man) => seat.Equals(strikeTeamSlot) || ignoredEntities != null && ignoredEntities.Contains(man)) <= 0) __result = false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("squadsize.May", e); }
        }

        public static void FirstPostfix(Entity strikeTeam, ref Optional<Entity> __result)
        {
            try { if (__result.IsSet && Left(strikeTeam, false) <= 0) __result = Optional<Entity>.None; }
            catch (Exception e) { Overhaul.ErrorOnce("squadsize.First", e); }
        }

        public static void EmptyPostfix(Entity strikeTeam, ref IEnumerable<Entity> __result)
        {
            try { if (Left(strikeTeam, false) is int left) __result = __result.Take(Math.Max(0, left)); }
            catch (Exception e) { Overhaul.ErrorOnce("squadsize.Empty", e); }
        }

        // After the defence of a base everybody goes back to the seat he had, also above the choice.
        private static bool _returning;
        public static void ReturningPrefix() => _returning = true;
        public static void ReturningFinalizer() => _returning = false;

        // A new campaign fills every seat of the first dropship without asking.
        private static bool _starting;
        public static void StartingPrefix() => _starting = true;
        public static void StartingFinalizer() => _starting = false;

        public static bool AssignPrefix(Entity strikeTeamSlot)
        {
            if (!_starting) return true;
            try { return !(Left(StrikeTeamSystem.GetStrikeTeamOfStrikeTeamSlot(strikeTeamSlot).GetOr(null), true) <= 0); }
            catch (Exception e) { Overhaul.ErrorOnce("squadsize.Assign", e); return true; }
        }
    }
}
