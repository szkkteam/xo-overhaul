using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Text;
using Artitas;
using Common.FSM.Events;
using Common.Scripts;
using Common.Systems;
using Common.Taxonomies;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;
using Xenonauts.Common.UI.Systems;

namespace XoAutoTest
{
    /// <summary>Clicks through popups for unattended runs: strategy modals, dialog boxes, briefing, deployment, debrief.</summary>
    public static class UiPilot
    {
        // order matters: the harmless "close" first; never "go to ..." buttons
        private static readonly string[] CLOSERS = { "closeButton", "okButton", "acceptButton", "actualCancelButton", "returnToBaseButton", "properCancelButton", "skipButton", "backToFundingReportButton" };
        /// <summary>accept | cancel | none: how message boxes are answered.</summary>
        public static string DialogPolicy = "accept";
        private static StrategyUIStates _lastState; private static int _tries; private static float _next;
        private static readonly FieldInfo Stack = AccessTools.Field(typeof(DialogSystem), "_controllerStack");

        public static bool Click(Button b)
        {
            if (b == null || !b.IsActive() || !b.IsInteractable()) return false;
            // the real click path: raises onClick and GHIButton.onLeftClick
            b.OnPointerClick(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
            return true;
        }

        private static Button Field(object element, string name) => element == null ? null : AccessTools.Field(element.GetType(), name)?.GetValue(element) as Button;

        public static object StrategyElement(World w, StrategyUIStates s) { try { return w.GetSystem<StrategyUISystem>().GetElement(s); } catch { return null; } }
        public static object TacticalElement(World w, GroundCombatUIState s) { try { return w.GetSystem<GroundCombatUIStateSystem>().GetElement(s); } catch { return null; } }

        public static bool InModal(World w) { try { return w.GetSystem<StrategyUISystem>().StateMachine.IsInState(StrategyUIStates.Modal); } catch { return false; } }

        /// <summary>One step at most every 0.25 s. True when something was open.</summary>
        public static bool Tick(World w)
        {
            if (w == null || Game.Transitioning) return false;
            bool open = DialogOpen(w) || StoryOpen(w) || (Game.IsStrategy(w) && InModal(w)) || BlockedTactical(w);
            if (Time.realtimeSinceStartup < _next) return open;
            _next = Time.realtimeSinceStartup + 0.25f;
            try
            {
                if (AnswerDialog(w)) return true;
                if (SkipStory(w)) return true;
                if (Game.IsStrategy(w)) return CloseModal(w);
                if (Game.IsTactical(w)) return StepTactical(w);
            }
            catch (Exception e) { L.Ex("PILOT", e); }
            return open;
        }

        public static bool DialogOpen(World w) { try { return w.HasSystem<DialogSystem>() && w.GetSystem<DialogSystem>().Active; } catch { return false; } }

        /// <summary>A talking-heads story scene is playing (intro, mission radio).</summary>
        public static bool StoryOpen(World w) { try { return w.HasSystem<CharacterDialogueSystem>() && w.GetSystem<CharacterDialogueSystem>().IsHandlingDialogue; } catch { return false; } }

        private static bool SkipStory(World w)
        {
            if (!StoryOpen(w)) { _story = false; return false; }
            var el = w.GetSystem<CharacterDialogueSystem>().GetElement(CharacterDialogueUIStates.Active);
            if (el == null) return true;
            if (!_story) { _story = true; L.Info("PILOT", "story scene -> skip"); }
            AccessTools.Method(el.GetType(), "SkipCharacterDialogue").Invoke(el, null);
            return true;
        }
        private static bool _story;

        private static bool AnswerDialog(World w)
        {
            if (!DialogOpen(w) || DialogPolicy == "none") return false;
            var stack = (List<IDialogBoxController>)Stack.GetValue(w.GetSystem<DialogSystem>());
            var top = stack[stack.Count - 1];
            var keys = new List<Taxonomy> { DialogSystem.ACCEPT, DialogSystem.OPTION + "0", DialogSystem.OPTION + "1", DialogSystem.CANCEL };
            if (DialogPolicy == "cancel") { keys.Remove(DialogSystem.CANCEL); keys.Insert(0, DialogSystem.CANCEL); }
            foreach (var k in keys)
                if (top.CanResolve(k)) { bool ok = top.Resolve(k); L.Info("PILOT", "dialog " + Texts(top as Component, 160) + " -> " + k + (ok ? "" : " (no effect)")); return true; }
            if (top != _mute) { _mute = top; L.Warn("PILOT", "a dialog has no button I know: " + Texts(top as Component, 160)); }
            return true;
        }
        private static IDialogBoxController _mute;

        private static bool CloseModal(World w)
        {
            if (!InModal(w)) { _tries = 0; return false; }
            var sys = w.GetSystem<StrategyUISystem>(); var s = sys.StateMachine.State;
            if (s != _lastState) { _lastState = s; _tries = 0; }
            _tries++;
            object el = StrategyElement(w, s);
            string how = null;
            // the "place your base" intro has no way out but a base: without one leave it alone, with one (built by newgame) drop it
            if (s == StrategyUIStates.StrategyIntro) { if (Game.FirstBase(w) == null) return true; w.QueueTrigger(StrategyUITriggers.Hide); how = "Hide"; }
            else if (el is IDialogBoxResolver box && _tries <= 4)   // question popups: "later" before "yes"
            {
                foreach (var k in new[] { DialogSystem.CANCEL, DialogSystem.ACCEPT, DialogSystem.OPTION + "0", DialogSystem.OPTION + "1" })
                    if (box.CanResolve(k)) { box.Resolve(k); how = "answer " + k; break; }
            }
            else if (_tries <= 4) foreach (var n in CLOSERS) if (Click(Field(el, n))) { how = n; break; }
            if (how == null && _tries <= 8 && el != null)
            {
                var m = AccessTools.Method(el.GetType(), "DiscardAndDismiss", Type.EmptyTypes);
                if (m != null) { m.Invoke(el, null); how = "DiscardAndDismiss"; }
            }
            if (how == null) { w.QueueTrigger(StrategyUITriggers.Hide); how = "Hide"; }
            L.Info("PILOT", "popup " + s + " -> " + how + (_tries > 1 ? " (try " + _tries + ")" : "") + (_tries == 1 ? " " + Texts(el as Component, 160) : ""));
            return true;
        }

        private static bool BlockedTactical(World w)
        {
            var s = Game.TacticalUi(w);
            return s == GroundCombatUIState.MissionBriefing || s == GroundCombatUIState.Deploy || s == GroundCombatUIState.MissionDebrief;
        }

        private static bool StepTactical(World w)
        {
            switch (Game.TacticalUi(w))
            {
                case GroundCombatUIState.MissionBriefing:
                    if (Click(Field(TacticalElement(w, GroundCombatUIState.MissionBriefing), "acceptButton"))) L.Info("PILOT", "briefing accepted");
                    return true;
                case GroundCombatUIState.Deploy:
                    if (AccessTools.Field(typeof(GroundCombatUIStateSystem), "_deployPromise").GetValue(w.GetSystem<GroundCombatUIStateSystem>()) == null) return true;
                    w.GetSystem<GroundCombatUIStateSystem>().PlayerPassDeployment(); L.Info("PILOT", "deployment accepted");
                    return true;
                case GroundCombatUIState.MissionDebrief:
                    if (Click(Field(TacticalElement(w, GroundCombatUIState.MissionDebrief), "quitButton"))) L.Info("PILOT", "debrief closed");
                    return true;
            }
            return false;
        }

        private static string Texts(Component c, int max)
        {
            if (c == null) return "";
            var sb = new StringBuilder("\"");
            foreach (var t in c.GetComponentsInChildren<TMPro.TMP_Text>(false))
            {
                string s = t.text?.Replace("\n", " ").Trim();
                if (string.IsNullOrEmpty(s)) continue;
                sb.Append(s).Append(" | ");
                if (sb.Length > max) break;
            }
            return (sb.Length > max ? sb.ToString(0, max) : sb.ToString()) + "\"";
        }

        /// <summary>Changes whenever somebody does something: whose turn, running actions, and the position and time units of every unit.</summary>
        internal static string TurnSign(World w)
        {
            try
            {
                string acts = string.Join("; ", w.GetSystem<ActionSystem>().AllActs.Take(4).Select(t => t.X + " " + t.Z.GetType().Name + " " + (t.Z.Actor == null ? "-" : Tac.Describe(t.Z.Actor))));
                int h = 17;
                foreach (Entity p in w.FindGroup<Common.Mechanics.Factions.PlayersGroup>())
                    foreach (var u in Tac.UnitsOf(p)) { h = h * 31 + (u.HasAddress() ? u.Address().value.GetHashCode() : 0); h = h * 31 + (u.HasTimeUnits() ? u.TimeUnits().ToString().GetHashCode() : 0); }
                return "owner " + (w.FindTagged<TurnOwnerPlayerTag>()?.Name().value ?? "none") + " [" + acts + "] " + h.ToString("x");
            }
            catch (Exception e) { return "ERR " + e.GetType().Name; }
        }

        /// <summary>One line with everything useful for a hang.</summary>
        public static string Dump()
        {
            var sb = new StringBuilder();
            void Add(string k, Func<object> f) { string v; try { v = f()?.ToString() ?? "null"; } catch (Exception e) { v = "ERR " + e.GetType().Name; } sb.Append(k).Append('=').Append(v).Append(' '); }
            World w = Game.World;
            Add("screen", () => Game.Screen); Add("transitioning", () => Game.Transitioning);
            if (Game.Screen == GameScreens.Loading)
            {
                Add("target", () => Game.Main.ScreenManager.LoadingScreen.RawTarget);
                Add("progress", () => AccessTools.Property(Game.Main.ScreenManager.LoadingScreen.GetType(), "progress")?.GetValue(Game.Main.ScreenManager.LoadingScreen)
                    ?? AccessTools.Field(Game.Main.ScreenManager.LoadingScreen.GetType(), "progress")?.GetValue(Game.Main.ScreenManager.LoadingScreen));
            }
            if (w == null) { sb.Append("world=null"); return sb.ToString(); }
            Add("world", () => w.Name);
            Add("dialog", () => DialogOpen(w) ? Texts(((List<IDialogBoxController>)Stack.GetValue(w.GetSystem<DialogSystem>())).Last() as Component, 120) : "none"); Add("story", () => StoryOpen(w));
            if (Game.IsStrategy(w)) { Add("ui", () => Game.StrategyUi(w)); Add("date", () => Game.Now(w).ToString("yyyy-MM-dd HH:mm")); Add("bases", () => w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().Count()); Add("sites", () => Missions.OnMap(w).Count);
                Add("logic", () => w.GetSystem<StrategyLogicSystem>().StateMachine.State);
                Add("pauses", () => AccessTools.Field(typeof(TimeTransitionSystem), "_pauseCounter").GetValue(w.GetSystem<TimeTransitionSystem>())); }
            if (Game.IsTactical(w))
            {
                Add("ui", () => Game.TacticalUi(w)); Add("turn", () => Game.PlayerTurn); Add("over", () => Game.MissionOver);
                var logic = w.GetSystem<GroundCombatLogicSystem>();
                Add("phase", () => AccessTools.Property(logic.GetType(), "PhaseStateMachine").GetValue(logic) is object p ? AccessTools.Property(p.GetType(), "State").GetValue(p) : null);
                Add("step", () => AccessTools.Property(logic.GetType(), "StepStateMachine").GetValue(logic) is object p ? AccessTools.Property(p.GetType(), "State").GetValue(p) : null);
                foreach (var f in AccessTools.GetDeclaredFields(logic.GetType()).Where(f => f.FieldType.Name.Contains("Promise")))
                    Add(f.Name, () => { var p = f.GetValue(logic); return p == null ? "null" : (AccessTools.Property(p.GetType(), "CurState") ?? AccessTools.Property(p.GetType(), "State"))?.GetValue(p) ?? "set"; });
                Add("busy", () => w.GetSystem<ActionSystem>().IsBusy);
                Add("turnOwner", () => w.FindTagged<Xenonauts.GroundCombat.TurnOwnerPlayerTag>()?.Name().value ?? "none");
                Add("acts", () => "[" + string.Join("; ", w.GetSystem<ActionSystem>().AllActs.Take(4).Select(t => t.X + "/" + t.Y + " " + t.Z + " by " + (t.Z.Actor == null ? "-" : Tac.Describe(t.Z.Actor)))) + "]");
            }
            return sb.ToString();
        }
    }
}
