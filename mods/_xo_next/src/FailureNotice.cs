using System;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Ink;
using Common.Scripts;
using Common.Screens;
using Common.Systems;
using UnityEngine;
using Xenonauts.Common.Systems;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul
{
    // Tells the player once per session that parts of the mod could not start (a game update is the usual reason). Without it only the
    // log says so, while the items and enemies of those parts stay in the game. Registered on the geoscape only when something failed.
    // Shown only on the plain geoscape, no other window, no story.
    public class FailureNotice : EventSystem
    {
        private const float QUIET_SECONDS = 0.75f;
        private static bool _told;
        private bool _revealed;
        private float _quietSince = -1;

        internal static bool IsNeeded() => !_told && Overhaul.Failures().Count > 0;

        [Subscriber]
        public void OnScreenRevealed(LoadScreenRevealedReport report) => _revealed = true;

        [Subscriber]
        public void OnFrame(DeltaTimeEvent report)
        {
            if (_told || !_revealed) return;
            try
            {
                if (!IsQuiet()) { _quietSince = -1; return; }
                if (_quietSince < 0) _quietSince = Time.unscaledTime;
                if (Time.unscaledTime - _quietSince < QUIET_SECONDS) return;
                _told = true;
                Tell();
            }
            catch (Exception e)
            {
                _told = true; // the update may have changed what we ask here too: then the log has to do
                Overhaul.ErrorOnce("failurenotice", e);
            }
        }

        private bool IsQuiet()
        {
            var ui = World.GetSystem<StrategyUISystem>();
            return ui.TryState(out var screen) && screen == StrategyUIStates.GeoscapeMain
                && World.GetSystem<DialogSystem>()?.Active == false
                && World.GetSystem<InkSystem>()?.IsHandlingUIBlockingStory != true
                && !World.IsMutationDelayed()
                && ui.TriggerQueueStack.All(q => q.Count == 0)
                && !World.GetSystem<CampaignLogicSystem>().IsTutorial;
        }

        private void Tell()
        {
            var failed = Overhaul.Failures();
            string text = $"{(failed.Count == 1 ? "This part" : "These parts")} of the mod could not start and {(failed.Count == 1 ? "is" : "are")} off: {string.Join(", ", failed)}.\n\n"
                + "The rest of the mod works. If the game was updated, the mod may need an update too. The game's log names the reason.";
            var command = ShowDialogCommand.Create("XO Overhaul", text, new DialogBoxCallbacks { { DialogSystem.CANCEL, "Close", () => { } } });
            World.HandleEvent(command);
            if (!command.Consumed) throw new InvalidOperationException("no system showed the message");
        }
    }
}
