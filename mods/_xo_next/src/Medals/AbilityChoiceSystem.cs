using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Mechanics.Factions;
using Common.Screens;
using Common.Scripts;
using Common.Systems;
using Common.Taxonomies;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Events;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    // On the geoscape: the player picks one ability for each medal of a soldier, with the button on the soldier's page
    // (AbilityButton). Nothing opens by itself, there is only one line among the notifications. "Not chosen yet" is not
    // stored: it follows from the medals and the picks on the History. Also brings soldiers of older saves up to date.
    public class AbilityChoiceSystem : EventSystem
    {
        private const string WAITING = "Medals: soldiers can choose an ability. Use the orange button on the portrait of the soldier's page.";

        private Family _actors, _notifications;
        private bool _look, _tell;
        private Entity _next; // his next medal follows when the dialog is gone

        public override void OnInitialize()
        {
            base.OnInitialize();
            // The matcher the game itself uses for the personnel of a player (StrategyExperienceSystem, PersonnelManagementSystem).
            _actors = World.RegisterFamily(Matcher.BaseOn(StrategyArchetypes.StrategyActor)
                .Any<HumanActorAssignmentStateMachineComponent, MechanicalActorAssignmentStateMachineComponent>()
                .Add(CommonArchetypes.Owned).Add(CommonArchetypes.Controlled));
            _notifications = World.RegisterFamily(StrategyArchetypes.UnarchivedNotification);
        }

        // New game, loaded game and return from a mission.
        [Subscriber]
        public void OnScreenRevealed(LoadScreenRevealedReport report) => _look = _tell = true;

        // For soldiers who could not be brought up to date before: in transit, or with a mission open.
        [Subscriber]
        public void OnClock(ClockStepReport report)
        {
            if (report.Is(ClockStep.Hourly())) _look = true;
        }

        [Subscriber]
        public void OnFrame(DeltaTimeEvent report)
        {
            if (_next != null) AskNext();
            if (!_look) return;
            try
            {
                if (World.IsMutationDelayed() || SoldierStore.HasOpenGroundMission(World)) return;
                _look = false;
                foreach (var soldier in _actors.Where(SoldierStore.IsLivingSoldier).ToList())
                    try { _tell |= Upkeep.Run(MedalsModule.Config, soldier); }
                    catch (Exception e) { Overhaul.ErrorOnce("medals.Upkeep", e); }
                if (_tell) Tell();
                _tell = false;
            }
            catch (Exception e)
            {
                _look = false; // tried again at the next trigger, not every frame
                Overhaul.ErrorOnce("medals.OnFrame", e);
            }
        }

        // One line, and never a second one while the first is still there.
        private void Tell()
        {
            if (World.GetSystem<CampaignLogicSystem>().IsTutorial || _notifications.Any(n => n.Description()?.value == WAITING)) return;
            var first = _actors.FirstOrDefault(CanChoose);
            if (first != null) MedalHooks.Notify(first, WAITING);
        }

        // The button is only there while this holds.
        internal bool CanChoose(Entity actor) =>
            MedalsModule.Config != null && MedalStore.Live && !World.GetSystem<CampaignLogicSystem>().IsTutorial && !SoldierStore.HasOpenGroundMission(World)
            && SoldierStore.IsLivingSoldier(actor) && MedalStore.Pending(MedalsModule.Config, actor).Count > 0;

        // The button. Medal after medal of this soldier, until none is open or "Later".
        internal void Clicked(Entity actor)
        {
            try { if (_next == null && IsFree() && CanChoose(actor)) Ask(actor); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Clicked", e); }
        }

        private bool IsFree() => World.GetSystem<DialogSystem>()?.Active == false && !World.IsMutationDelayed();

        private void AskNext()
        {
            try
            {
                if (!IsFree()) return;
                var actor = _next;
                _next = null;
                if (CanChoose(actor)) Ask(actor);
            }
            catch (Exception e)
            {
                _next = null;
                Overhaul.ErrorOnce("medals.AskNext", e);
            }
        }

        private void Ask(Entity actor)
        {
            var pending = MedalStore.Pending(MedalsModule.Config, actor);
            var honour = pending[0];
            var options = honour.Options.Where(o => o.Works).ToList();
            var lines = new List<string> { $"The {honour.Title} lets this soldier learn one of these abilities. The choice is final." + (pending.Count > 1 ? $" {pending.Count - 1} more to choose after this one." : "") };
            lines.AddRange(options.Select(o => $"<b>{o.Name}</b>: {o.Text}"));

            // Not DialogSystem.ACCEPT: Enter must not choose something by accident. Esc is "Later".
            var buttons = new DialogBoxCallbacks();
            for (int i = 0; i < options.Count; i++)
            {
                var option = options[i];
                Taxonomy key = "xo/option/" + i;
                buttons.Add(key, option.Name, () => Close(() => { Choose(actor, honour, option); _next = actor; }));
            }
            buttons.Add(DialogSystem.CANCEL, "Later", () => Close(() => { }));

            var command = ShowDialogCommand.Create($"{actor.Get<NameComponent>()?.value}, {honour.Title}", string.Join("\n\n", lines), buttons);
            World.HandleEvent(command);
            if (!command.Consumed) throw new InvalidOperationException("no system showed the dialog");
            World.HandleEvent(TimeControlCommand.Pause()); // counted: every Close resumes once
        }

        private void Close(Action action)
        {
            try { World.HandleEvent(TimeControlCommand.Resume()); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Resume", e); }
            try { action(); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Choose", e); }
        }

        private void Choose(Entity actor, Honour honour, Ability option)
        {
            // Still true? Otherwise the button is simply still there.
            if (World.IsMutationDelayed() || !CanChoose(actor) || !MedalStore.Pending(MedalsModule.Config, actor).Contains(honour)) return;
            var history = SoldierStore.Copy(actor.Get<HistoryComponent>());
            history.Set(option.Key, MedalStore.NOW);
            actor.Add(history);
            Overhaul.Log.Warn($"[xo] medals: {actor.Get<NameComponent>()?.value}, {honour.Title}: {option.Name}");
        }
    }
}
