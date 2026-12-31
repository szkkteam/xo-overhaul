using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using HarmonyLib;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Events;
using Xenonauts.UI;

namespace XoOverhaul.FastTurns
{
    // Plays the part of the alien turn that the player does not see at three times the speed. Off unless modules.json says true.
    // The game itself never touches Time.timeScale. No patch: one system that asks every frame, and events that slow down at once.
    internal sealed class FastTurnsModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            Speed.Watch(true);
            return $"hidden alien moves run at x{Speed.FAST}";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            Speed.Normal("another screen");
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<FastTurnsSystem>();
        }

        // Called for every world that ends: loading, leaving the mission, back to the menu.
        internal static void Leave() => Speed.Normal("the mission ended");

        public void Stop()
        {
            Speed.Normal("switched off");
            Speed.Watch(false);
        }
    }

    // The only place that writes Time.timeScale.
    internal static class Speed
    {
        internal const float FAST = 3f, NORMAL = 1f;

        private static bool _on;       // the speed is ours
        private static bool _handsOff; // somebody else chose a speed, or something failed: nothing more in this phase
        private static bool _broken;   // our own code failed: nothing more in this session
        private static int _beat;      // the last frame in which the mission asked
        private static Keeper _keeper;

        // For tests: how often it became fast, and why it became slow again.
        internal static int Raised { get; private set; }
        internal static readonly Dictionary<string, int> Reasons = new Dictionary<string, int>();
        internal static void Forget() { Raised = 0; Reasons.Clear(); }

        internal static void NewPhase() { Normal("the phase ended"); _handsOff = false; }

        internal static void Fast()
        {
            _beat = Time.frameCount;
            if (_handsOff || _broken) return;
            if (Time.timeScale != (_on ? FAST : NORMAL)) { _on = false; HandsOff("another speed was chosen"); return; }
            if (_on) return;
            if (_keeper == null)
            {
                var host = new GameObject("xo_fastturns") { hideFlags = HideFlags.HideAndDontSave };
                UnityEngine.Object.DontDestroyOnLoad(host);
                _keeper = host.AddComponent<Keeper>();
            }
            Time.timeScale = FAST;
            _on = true;
            Raised++;
        }

        // A speed that is not ours stays as it is.
        internal static void Normal(string reason)
        {
            if (!_on) return;
            _on = false;
            if (Time.timeScale == FAST) Time.timeScale = NORMAL;
            Note(reason);
        }

        internal static void HandsOff(string reason)
        {
            Normal(reason);
            if (_handsOff) return;
            _handsOff = true;
            Note("hands off: " + reason);
        }

        internal static void Broken(Exception e)
        {
            Normal("our own error");
            _broken = true;
            Overhaul.ErrorOnce("fastturns", e);
        }

        private static void Note(string reason) => Reasons[reason] = (Reasons.TryGetValue(reason, out int n) ? n : 0) + 1;

        internal static void Watch(bool on)
        {
            Application.logMessageReceived -= OnLog;
            if (on) { Application.logMessageReceived += OnLog; return; }
            if (_keeper != null) UnityEngine.Object.Destroy(_keeper.gameObject);
            _keeper = null;
        }

        // The game catches most exceptions and only writes them down, so the log is the one place where all of them pass.
        private static void OnLog(string text, string stack, LogType type)
        {
            if (type == LogType.Exception) HandsOff("an exception");
        }

        // Does not depend on the mission: when it stops asking (loading, a world that died), the speed goes back.
        private sealed class Keeper : MonoBehaviour
        {
            private void Update() { if (_on && Time.frameCount - _beat > 2) Normal("the mission stopped"); }
            private void OnDestroy() => Normal("the game ends");
        }
    }

    public sealed class FastTurnsSystem : EventSystem
    {
        private const float AFTER_DEATH = 3f, AFTER_REACTION = 1.5f; // real seconds; a death is shown for two
        private const float REACTION_LIMIT = 60f;                    // should the end of a reaction never be reported

        private GroundCombatUIStateSystem _ui;
        private float _deathUntil, _reactionUntil; // Time.unscaledTime; apart, because the end of a reaction must not cut a death short

        // The screen "hidden movement" is up exactly while the aliens act and nothing of it is seen. Reaction fire, pause and
        // the end of the phase are other states of the same machine.
        [Subscriber]
        public void Tick(DeltaTimeEvent time)
        {
            try
            {
                _ui ??= World.GetSystem<GroundCombatUIStateSystem>();
                if (!_ui.TryState(out var state)) Speed.Normal("the screen has no state"); // while loading
                else if (state != GroundCombatUIState.EnemyPlayingScreenBlocked) Speed.Normal("something is seen");
                else if (Time.unscaledTime < _deathUntil || Time.unscaledTime < _reactionUntil) Speed.Normal("a death or reaction fire");
                else Speed.Fast();
            }
            catch (Exception e) { Speed.Broken(e); }
        }

        // These come before the next frame.
        [Subscriber(Priority = int.MaxValue)]
        public void OnSeen(TrackingHiddenActionEvent report)
        {
            if (report.Target == TrackingHiddenActionEvent.Type.Started) Speed.Normal("something is seen");
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnDeath(CombatantDeathReport report)
        {
            _deathUntil = Time.unscaledTime + AFTER_DEATH;
            Speed.Normal("a death");
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnReaction(OverwatchReactionsStartReport report)
        {
            _reactionUntil = Time.unscaledTime + REACTION_LIMIT;
            Speed.Normal("reaction fire");
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnReactionOver(OverwatchReactionsEndedReport report)
        {
            _reactionUntil = Time.unscaledTime + AFTER_REACTION;
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnPhase(PhaseStepReport<GCPhases.TurnControl, Steps.Begin> report)
        {
            _deathUntil = _reactionUntil = 0;
            Speed.NewPhase();
        }

        [Subscriber(Priority = int.MaxValue)]
        public void OnPhaseOver(PhaseStepReport<GCPhases.TurnControl, Steps.End> report) => Speed.NewPhase();

        [Subscriber(Priority = int.MaxValue)]
        public void OnMissionEnd(MissionEndReport report) => Speed.HandsOff("the mission ended");

        public override void OnDispose()
        {
            Speed.Normal("the mission ended");
            base.OnDispose();
        }
    }
}
