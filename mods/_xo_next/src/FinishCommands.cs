using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Components;
using Common.Content.Lifecycle;
using HarmonyLib;
using Strategy.Data;
using UnityEngine;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy.Components;
using Xenonauts.UI;
using Speed = XoOverhaul.FastTurns.Speed;

namespace XoOverhaul
{
    // Test commands of slice 9 (fast alien turns, quiet Xenopedia pages). Bound by TestHooks, so only with the harness.
    internal static class FinishCommands
    {
        private static int _announced; // pages the game has put into its window
        private static bool _counting;

        internal static void Bind(Dictionary<string, Delegate> all, IContentPackLifecycle.Section section, World world)
        {
            if (!_counting)
            {
                _counting = true;
                new Harmony("xo.test.pages").Patch(AccessTools.Method(typeof(Notifications), nameof(Notifications.GenerateXenopediaEntryUnlockedNotification)),
                    prefix: new HarmonyMethod(typeof(FinishCommands), nameof(Announced)));
            }
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<SpeedWatch>();
            void C(string name, Action<World, string[]> run) => all[name] = run;
            void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;

            C("xo_module", (w, a) => Overhaul.Switch(a[0], a[1] == "on")); // xo_module fastturns on, before the mission starts
            C("xo_fastreset", (w, a) => { Speed.Forget(); SpeedWatch.Forget(); });
            C("xo_fastlog", (w, a) => Overhaul.Log.Error($"[xo] test: fast {Speed.Raised} times, {SpeedWatch.FastSeconds:0.0} of {SpeedWatch.AlienSeconds:0.0} real seconds of the alien turns; slow again: {string.Join(", ", Speed.Reasons.Select(r => r.Value + " x " + r.Key))}"));
            C("xo_fastfault", (w, a) => SpeedWatch.Fault = true); // an exception in the log as soon as it runs fast
            Q("xo_speed?", (w, a) => Compare(Time.timeScale, a));
            Q("xo_fast?", (w, a) => Compare(Speed.Raised, a));
            Q("xo_fastseen?", (w, a) => Compare(SpeedWatch.FastWhileSeen, a)); // frames beyond the first
            Q("xo_back?", (w, a) => Compare(Speed.Reasons.Where(r => r.Key.StartsWith(a[0].Replace('_', ' '), StringComparison.OrdinalIgnoreCase)).Sum(r => r.Value), a.Skip(1).ToArray())); // <start of the reason, _ for a space> op n

            C("xo_oldpages", (w, a) => // the campaign looks as if saved before our pages existed: save and load at once
            {
                var ours = Pages(w).Where(p => FileOf(p).StartsWith("xo_", StringComparison.Ordinal)).ToList();
                foreach (var page in ours) page.Delete();
                Overhaul.Log.Error($"[xo] test: {ours.Count} pages taken away");
            });
            C("xo_announcedreset", (w, a) => _announced = 0);
            Q("xo_announced?", (w, a) => Compare(_announced, a));
            Q("xo_page?", (w, a) => // xo_page? FILE open|locked|read|gone
            {
                var page = Pages(w).FirstOrDefault(p => FileOf(p) == a[0]);
                if (page == null) return a[1] == "gone";
                bool open = page.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Unlocked);
                switch (a[1])
                {
                    case "gone": return false;
                    case "open": return open;
                    case "locked": return !open;
                    case "read": return open && page.Read();
                    default: throw new ArgumentException("open, locked, read or gone");
                }
            });
        }

        public static void Announced(List<Entity> entries) => _announced += entries?.Count ?? 0;

        private static IEnumerable<Entity> Pages(World world) => world.FindAllEntitiesMatching(XenonautsArchetypes.XenopediaEntry.Matcher);

        private static string FileOf(Entity page) =>
            Strikes.Strike.FileOf(page) ?? "";

        private static bool Compare(float value, string[] a) => TestHooks.Compare(value, a, 0);
    }

    // Looks after everybody else in the frame: is it fast while the player sees something?
    public sealed class SpeedWatch : EventSystem
    {
        internal static int FastWhileSeen;
        internal static float FastSeconds, AlienSeconds;
        internal static bool Fault;
        private GroundCombatUIStateSystem _ui;
        private bool _last;

        internal static void Forget() { FastWhileSeen = 0; FastSeconds = AlienSeconds = 0; Fault = false; }

        // A helper of the tests must never end the game.
        [Subscriber(Priority = int.MinValue)]
        public void Tick(DeltaTimeEvent time)
        {
            try { Look(); }
            catch (Exception e) { Overhaul.ErrorOnce("SpeedWatch", e); }
        }

        private void Look()
        {
            _ui ??= World.GetSystem<GroundCombatUIStateSystem>();
            if (!_ui.TryState(out var state)) { _last = false; return; } // while loading
            if (state == GroundCombatUIState.EnemyPlayingScreenBlocked || state == GroundCombatUIState.EnemyPlayingRevealed) AlienSeconds += Time.unscaledDeltaTime;
            bool seen = state != GroundCombatUIState.EnemyPlayingScreenBlocked;
            if (Time.timeScale != Speed.FAST || !seen) _last = false;
            if (Time.timeScale != Speed.FAST) return;
            FastSeconds += Time.unscaledDeltaTime;
            if (seen) { if (_last) FastWhileSeen++; _last = true; } // the state may change after our tick: one frame is no fault
            if (!Fault) return;
            Fault = false;
            Debug.LogException(new InvalidOperationException("xo_fastfault: thrown by the test"));
        }
    }
}
