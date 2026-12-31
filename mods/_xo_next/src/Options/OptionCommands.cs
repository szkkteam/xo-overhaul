using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Common.FSM.Events;
using Common.UI.DataStructures;
using Common.UI.Unity;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;
using Object = UnityEngine.Object;

namespace XoOverhaul.Options
{
    // Commands for our own test harness. Does nothing at all without it.
    internal static class OptionCommands
    {
        internal static void Bind()
        {
            try
            {
                if (!(AppDomain.CurrentDomain.GetData("xo.autotest") is Dictionary<string, Delegate> all)) return;
                void C(string name, Action<World, string[]> run) => all[name] = run;
                void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;
                C("xo_optpause", (w, a) => Pause(w));                                     // the pause menu of the geoscape or the mission, then wait 1
                C("xo_optopen", (w, a) => Open());                                        // click on Options in the pause menu or the main menu
                C("xo_optbare", (w, a) => Bare());                                        // takes our hooks out: is a fault the game's own?
                C("xo_optscroll", (w, a) => Scroll(float.Parse(a[0], System.Globalization.CultureInfo.InvariantCulture))); // 1 = top, 0 = end
                Q("xo_optfits?", (w, a) => Fits());
                C("xo_optpick", (w, a) => Row(a[0]).value = At(a));                     // KEY on|off|NAME, _ for a space: as chosen in the row
                C("xo_optpress", (w, a) => Press(a[0]));                                  // apply | discard | default
                C("xo_optclose", (w, a) => Close(w));                                     // from the pause menu back to the game
                C("xo_optreset", (w, a) => Choices.Keep(new Dictionary<string, int>(Choices.Mod))); // as if the player had never chosen anything
                Q("xo_optrow?", (w, a) => Row(a[0]).value == At(a));                    // what the row shows
                Q("xo_optrows?", (w, a) => TestHooks.Compare(Rows().Rows.Count, a, 0));   // op n
                Q("xo_option?", (w, a) => Choices.Now[a[0]] == At(a));                  // what is kept
                Q("xo_counts?", (w, a) => Choices.Value(a[0]) == At(a));                  // what counts in this screen
                Q("xo_part?", (w, a) => InWorld(w, a[0]) == (a[1] == "on"));              // tactics|fastturns|squadmove on|off: is its system in this mission?
                Q("xo_parthooks?", (w, a) => TestHooks.Compare(HarmonyLib.Harmony.GetAllPatchedMethods().Count(m => HarmonyLib.Harmony.GetPatchInfo(m).Owners.Any(o => o.EndsWith("#" + a[0]))), a, 1)); // MODULE op n
                Q("xo_optfile?", (w, a) => Kept(a[0]) == a[1]);                           // on | off | NAME | none: what the file says
            }
            catch (Exception e) { Overhaul.ErrorOnce("options.commands", e); }
        }

        private static int At(string[] a)
        {
            var option = Option.Of(a[0]);
            int at = option.Names == null ? -1 : Array.IndexOf(option.Names, a[1].Replace('_', ' '));
            return at >= 0 ? at : a[1] == "on" ? option.Most : a[1] == "off" ? 0 : throw new ArgumentException($"{a[0]} has no {a[1]}");
        }

        private static string Kept(string key)
        {
            if (!File.Exists(Choices.File)) return "none";
            var root = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Choices.File));
            return root[key] == null ? "none" : root[key].Type == Newtonsoft.Json.Linq.JTokenType.Boolean ? (bool)root[key] ? "on" : "off" : ((string)root[key]).Replace(' ', '_');
        }

        private static OptionRows Rows() => Object.FindObjectsOfType<OptionRows>().FirstOrDefault() ?? throw new InvalidOperationException("the General tab is not open");

        private static TMPro.TMP_Dropdown Row(string key) => Rows().Rows.TryGetValue(key, out var row) ? row : throw new ArgumentException("no row " + key);

        // The menu behind Esc. The main menu needs none.
        private static bool InWorld(World world, string module) =>
            module == Choices.TACTICS ? world.HasSystem<Tactics.TacticsSystem>() : module == Choices.FASTTURNS ? world.HasSystem<FastTurns.FastTurnsSystem>()
            : module == Choices.SQUADMOVE ? world.HasSystem<SquadMove.SquadMoveSystem>() : throw new ArgumentException("tactics, fastturns or squadmove");

        private static void Pause(World world)
        {
            if (world.GetSystem<GroundCombatUIStateSystem>() != null) world.QueueTrigger(GroundCombatUITrigger.Pause);
            else world.QueueTrigger<StrategyUITriggers, IUIParameters, StrategyUIStates, StrategyUISystem.ShowModalParameters>(StrategyUITriggers.ShowModal, null, StrategyUIStates.PauseMenu, StrategyUISystem.ShowModalParameters.Singleton());
        }

        // A click on the button Options of the menu on the screen, as the player opens the settings.
        private static void Open()
        {
            foreach (var part in Object.FindObjectsOfType<MonoBehaviour>())
                if (AccessTools.Field(part.GetType(), "optionsButton")?.GetValue(part) is GHIButton button && button.IsActive() && button.IsInteractable())
                {
                    button.OnPointerClick(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
                    return;
                }
            throw new InvalidOperationException("no menu with a button for the options is open");
        }

        // The settings as the game alone has them, with the text missing that a general.json without StartingSoldiers leaves out.
        private static void Bare()
        {
            OptionsModule.Unhook();
            Common.Screens.GlobalGameMain.Instance.SettingsManager.Get<Xenonauts.Common.Settings.GeneralSettings>().StartingSoldiers = null;
        }

        private static void Scroll(float to)
        {
            var scroll = Rows().Rows.Values.First().GetComponentInParent<UnityEngine.UI.ScrollRect>() ?? throw new InvalidOperationException("the tab does not scroll");
            Canvas.ForceUpdateCanvases();
            scroll.verticalNormalizedPosition = to;
        }

        // Every label whole and beside its box, no row on another, all within the width of the list.
        private static bool Fits()
        {
            Canvas.ForceUpdateCanvases();
            bool good = true;
            float below = float.MaxValue;
            var corners = new Vector3[4];
            foreach (var p in Rows().Rows)
            {
                var row = (RectTransform)p.Value.transform.parent;
                var label = row.Find("label").GetComponent<TMPro.TMP_Text>();
                label.ForceMeshUpdate();
                label.rectTransform.GetWorldCorners(corners);
                float unit = (corners[2].x - corners[0].x) / Math.Max(1, label.rectTransform.rect.width), end = corners[0].x + label.preferredWidth * unit;
                ((RectTransform)p.Value.transform).GetWorldCorners(corners);
                float box = corners[0].x;
                row.GetWorldCorners(corners);
                bool ok = end <= box && !label.isTextTruncated && label.textInfo.lineCount == 1 && corners[1].y <= below + 0.01f;
                Overhaul.Log.Error($"[xo] test: {p.Key} \"{label.text}\" ends at {end:0.0}, the box begins at {box:0.0}, lines {label.textInfo.lineCount}, truncated {label.isTextTruncated}, row {corners[0].y:0.0}..{corners[1].y:0.0}{(ok ? "" : " BAD")}");
                below = corners[0].y;
                good &= ok;
            }
            return good;
        }

        private static void Close(World world)
        {
            if (world.GetSystem<GroundCombatUIStateSystem>() != null) world.QueueTrigger(GroundCombatUITrigger.Return);
            else world.QueueTrigger(StrategyUITriggers.Hide);
        }

        private static void Press(string what)
        {
            foreach (var part in Object.FindObjectsOfType<MonoBehaviour>().Where(b => b.GetType().Name == "SettingsRootMenuElement"))
                if (AccessTools.Field(part.GetType(), what + "Button")?.GetValue(part) is GHIButton button && button.isActiveAndEnabled) { button.onClick.Invoke(); return; }
            throw new InvalidOperationException("the settings have no button " + what);
        }
    }
}
