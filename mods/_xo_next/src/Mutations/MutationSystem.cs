using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Xenonauts.Common;
using Common;
using Common.Components;
using Common.Content;
using Common.Scripts;
using Common.Screens;
using Common.Systems;
using Common.Taxonomies;
using Common.UI.Toasts;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.Common.Util;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Components.Personnel;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.Utils;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Mutations
{
    // Click on the portrait -> which serum (only if there is a choice) -> effect, drawback, Yes or No. The serum leaves
    // the stores on Yes and at no other point, and everything is checked again at that moment.
    public class MutationSystem : EventSystem
    {
        private Action _next; // a dialog that waits until the one before it is gone

        private static MutationConfig Config => MutationsModule.Config;

        [Subscriber]
        public void OnFrame(DeltaTimeEvent report)
        {
            if (_next == null) return;
            try
            {
                if (World.GetSystem<DialogSystem>().Active) return;
                var next = _next;
                _next = null;
                next();
            }
            catch (Exception e)
            {
                _next = null;
                Overhaul.ErrorOnce("mutations.OnFrame", e);
            }
        }

        // People only, never vehicles.
        internal static bool CanMutate(Entity actor) =>
            actor.Get<HumanActorAssignmentStateMachineComponent>() != null && SoldierStore.IsLivingSoldier(actor);

        // In the stores of the base that is on screen, if the soldier belongs to it.
        internal static List<Mutation> Serums(Entity actor)
        {
            Entity geoBase = Base(actor.World);
            if (Config == null || geoBase == null || !actor.IsLinkedToAssignedPersonnelOwner(geoBase)) return new List<Mutation>();
            return Config.Mutations.Where(m =>
            {
                var stack = geoBase.GetItem(Serum(m), MainBaseSlots.Stores());
                return stack.IsSet && stack.Value.Quantity().Value >= 1;
            }).ToList();
        }

        private static AssetReference<Template> Serum(Mutation m) => AssetReference.Asset<Template>(m.Item, GameScreens.Strategy);

        private static Entity Base(World world) =>
            (world.GetSystem<StrategyUISystem>()?.GetElement(StrategyUIStates.SoldierEditor) as SoldierEditorElement)?.TargetGeoBase;

        // Why this soldier cannot have any serum now, or null.
        private static string Obstacle(Entity actor)
        {
            // A mission writes its own copy of the soldier back when it ends.
            if (SoldierStore.HasOpenGroundMission(actor.World)) return "A ground mission is still open. Come back when it is over.";
            if (!ActorAssignmentSystem.IsActorAtBase(actor)) return "The soldier is not at the base.";
            var hp = actor.GetWoundUnmodifiedHitPoints();
            if (hp.Value < hp.Maximum * StrategyConstants.XENONAUT_SOLDIER_ENTER_RECOVERY_HEALTH_PERCENTAGE) return "The soldier is wounded and must recover first.";
            // Every access lift heals (1.5 a day, a Medical Center 2). A base with neither at work heals nobody, and the injection leaves him too weak for a team.
            Entity home = actor.Get<AssignedPersonnelOwnerLink>()?.Value;
            if (HealthAfter(actor.World) < StrategyConstants.XENONAUT_SOLDIER_ENTER_RECOVERY_HEALTH_PERCENTAGE
                && (home == null || actor.World.GetSystem<StrategyActorHealthSystem>().CalculateMaximumHealingRate(home) <= 0f))
                return "Nobody can heal in this base now. The soldier could not recover from the injection.";
            return null;
        }

        // Why he is too weak for this serum, or null. The dialog promises HealthAfter of his new full health and no recovery; with less than that
        // now he could end up as a wounded man. Whoever is unhurt may always: nothing more can heal.
        private static string Weakness(Entity actor, Mutation m)
        {
            float part = HealthAfter(actor.World);
            var hp = actor.GetWoundUnmodifiedHitPoints();
            if (part < StrategyConstants.XENONAUT_SOLDIER_ENTER_RECOVERY_HEALTH_PERCENTAGE || hp.Value >= hp.Maximum) return null;
            MutationStore.Drawback(Config, actor, m).TryGetValue("hitPoints", out int lost);
            m.Effect.TryGetValue("hitPoints", out int won);
            double needed = MutationStore.Share(hp.Maximum + won + lost, part);
            return hp.Value >= needed ? null : $"not enough health now, the injection needs {needed:0} and the soldier has {Math.Floor(hp.Value):0}. Let the soldier heal first.";
        }

        private static bool HasSuite(World world)
        {
            var suite = world.GetSystem<ProjectSystem>()?.GetProjectFromCache(Config.Suite) ?? default;
            return suite.IsSet && suite.Value.HasProjectTasks() && suite.Value.ProjectTasks().Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished));
        }

        private static float HealthAfter(World world) => HasSuite(world) ? Config.SuiteHealthAfter : Config.HealthAfter;

        private static int PerSite(World world) => HasSuite(world) ? Config.SuitePerSite : 1;

        private static List<Mutation> AtSite(Entity actor, string site)
        {
            var history = actor.Get<HistoryComponent>();
            return Config.Mutations.Where(m => m.Site == site && MutationStore.Has(history, m)).ToList();
        }

        private static bool Fits(Entity actor, Mutation m)
        {
            var there = AtSite(actor, m.Site);
            return !there.Contains(m) && there.Count < PerSite(actor.World);
        }

        internal void Clicked(Entity actor)
        {
            if (Config == null || _next != null || World.GetSystem<DialogSystem>().Active || World.IsMutationDelayed() || !CanMutate(actor)) return;
            var serums = Serums(actor);
            if (serums.Count == 0) return;
            string obstacle = Obstacle(actor);
            var free = serums.Where(m => Fits(actor, m)).ToList();
            var weak = free.Where(m => Weakness(actor, m) != null).ToList();
            var taken = serums.Except(free).Select(m => $"{m.Name}: not possible, {m.Site} already carries {string.Join(" and ", AtSite(actor, m.Site).Select(o => o.Name))}.")
                .Concat(weak.Select(m => $"{m.Name}: {Weakness(actor, m)}")).ToList();
            free = free.Except(weak).ToList();
            if (obstacle != null || free.Count == 0) Show(actor, obstacle ?? string.Join("\n", taken), new DialogBoxCallbacks { { DialogSystem.CANCEL, "Close", () => { } } });
            else if (free.Count == 1) Confirm(actor, free[0]);
            else
            {
                var buttons = new DialogBoxCallbacks();
                foreach (var m in free)
                {
                    Taxonomy key = "xo/serum/" + m.Id;
                    buttons.Add(key, $"{m.Name} ({m.Site})", () => _next = () => Confirm(actor, m));
                }
                buttons.Add(DialogSystem.CANCEL, "None", () => { });
                Show(actor, string.Join("\n\n", free.Select(m => Describe(actor, m)).Concat(taken)), buttons);
            }
        }

        private static string Describe(Entity actor, Mutation m)
        {
            var history = actor.Get<HistoryComponent>();
            var drawback = MutationStore.Drawback(Config, actor, m);
            return $"<b>{m.Name}</b> ({m.Species}, {m.Site})\nEffect: {MutationConfig.Text(m.Effect)}\nDrawback: " +
                (drawback.Count == 0 ? "none" : MutationConfig.Text(drawback)
                    + (MutationStore.IsRejected(Config, history) ? $" (of that {Math.Abs(Config.RejectionBravery)} Bravery because it is mutation number {MutationStore.Count(history) + 1})" : ""));
        }

        private void Confirm(Entity actor, Mutation m)
        {
            Taxonomy yes = "xo/serum/yes"; // not DialogSystem.ACCEPT: Enter must not do this by accident
            float health = HealthAfter(actor.World);
            string after = "It cannot be undone" + (AtSite(actor, m.Site).Count + 1 >= PerSite(actor.World) ? $" and closes the site \"{m.Site}\" for any other mutation" : "")
                + $". The serum is used up. The soldier drops to {health * 100:0}% health" + (health < StrategyConstants.XENONAUT_SOLDIER_ENTER_RECOVERY_HEALTH_PERCENTAGE ? " and has to recover like a wounded one." : ".");
            Show(actor, $"{Describe(actor, m)}\n\nInject it? {after}", new DialogBoxCallbacks
            {
                { yes, "Yes, inject", () => Inject(actor, m) },
                { DialogSystem.CANCEL, "No", () => { } },
            });
        }

        private void Show(Entity actor, string text, DialogBoxCallbacks buttons) =>
            World.HandleEvent(ShowDialogCommand.Create(actor.Get<NameComponent>()?.value, text, buttons));

        private void Inject(Entity actor, Mutation m)
        {
            try
            {
                string obstacle = Config == null || !actor.IsAlive() || !CanMutate(actor) || World.IsMutationDelayed() || !Fits(actor, m) || !Serums(actor).Contains(m)
                    ? "The injection is no longer possible." : Obstacle(actor) ?? (Weakness(actor, m) is string weak ? $"{m.Name}: {weak}" : null);
                if (obstacle != null)
                {
                    Toast(obstacle + " The serum is still in the stores.");
                    return;
                }
                Entity geoBase = Base(World), campaign = World.FindTagged<CampaignTag>();
                MutationStore.Inject(actor, Config, m, HealthAfter(World), () => geoBase.DeltaItem(campaign, MainBaseSlots.Stores(), Serum(m), -1));
                string result = $"{actor.Get<NameComponent>()?.value}: {m.Name}. {MutationStore.Effect(actor.Get<HistoryComponent>(), m)}";
                Overhaul.Log.Warn("[xo] mutations: " + result);
                Toast(result);
            }
            catch (Exception e) { Overhaul.ErrorOnce("mutations.Inject", e); }
        }

        private void Toast(string text) => World.QueueEvent(new ShowToastCommand(text, Constants.DEFAULT_TOAST_LIFETIME));
    }
}
