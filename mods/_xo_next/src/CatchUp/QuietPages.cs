using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Screens;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.CatchUp
{
    // Xenopedia pages that CatchUp has just added to an old save and whose research is long finished. The game would open them at the
    // first clock step, all in one window that is left page by page. Here they are opened before, without a window and as already read,
    // which is what that window leaves behind. Pages that are not earned yet stay locked, and the game announces them as always.
    public class QuietPagesSystem : EventSystem
    {
        private readonly List<Entity> _opened = new List<Entity>();

        // Last of all: the prerequisites look projects up in tables that the game fills from the same event.
        [Subscriber(Priority = int.MinValue)]
        public void OnLoaded(PostDeSerializationEvent report)
        {
            _opened.Clear();
            if (!report.Result.Failed) Open();
        }

        // Once more, should the first try have failed for a page. The clock may run after this.
        [Subscriber(Priority = int.MaxValue)]
        public void OnScreenRevealed(LoadScreenRevealedReport report)
        {
            Open();
            try
            {
                World.GetSystem<CatchUpSystem>().NewPages.Clear();
                foreach (var page in _opened) MarkRead(page); // the game's own "unread" mark may have come after ours
                if (_opened.Count > 0) Overhaul.Log.Error($"[xo] catchup: opened {_opened.Count} Xenopedia pages quietly, their research was finished before");
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.QuietPages.Read", e); }
            finally { _opened.Clear(); }
        }

        // The rules of StrategyXenopediaSystem.UnlockXenopediaEntries, for the new pages only.
        private void Open()
        {
            try
            {
                var waiting = World.GetSystem<CatchUpSystem>().NewPages.Where(IsLocked).ToList();
                if (waiting.Count == 0) return;
                var xenopedia = World.GetSystem<StrategyXenopediaSystem>();
                bool progress = true;
                while (progress) // one page may be the condition of another
                {
                    progress = false;
                    foreach (var page in waiting.ToList())
                    {
                        try
                        {
                            if (IsLocked(page) && !page.Prerequisites().ApplyFast(Prerequisite.Types.Unlocks, page)) continue;
                            waiting.Remove(page);
                            Unlock(page);
                            for (var parent = xenopedia.GetParent(page); parent.IsSet; parent = xenopedia.GetParent(parent.Value)) Unlock(parent.Value);
                            progress = true;
                        }
                        catch (Exception e)
                        {
                            waiting.Remove(page); // stays locked: the game opens it later, with its window
                            Overhaul.ErrorOnce("catchup.QuietPages.Open", e);
                        }
                    }
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.QuietPages", e); }
        }

        private static bool IsLocked(Entity page) => page.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Locked);

        private void Unlock(Entity page)
        {
            if (!IsLocked(page) || !page.CanTriggerUnlockedStateMachine(UnlockedStateMachineComponent.Triggers.Unlock)) return;
            page.TriggerUnlockedStateMachine(UnlockedStateMachineComponent.Triggers.Unlock);
            _opened.Add(page);
            MarkRead(page);
        }

        private static void MarkRead(Entity page) { if (!page.Read()) page.AddRead(value: true); }
    }
}
