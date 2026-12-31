using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Artitas;
using Common.Components;
using Common.FSM.Events;
using Common.UI.DataStructures;
using HarmonyLib;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Common.Xenopedia;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Factories;
using Xenonauts.Common.Components.Item;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Screens of the geoscape, and the pages of the Xenopedia.</summary>
    internal static class Screens
    {
        private static IEnumerable<Entity> Members(object pair) => pair.GetType().GetFields().Select(f => f.GetValue(pair)).Concat(pair.GetType().GetProperties().Where(p => p.GetIndexParameters().Length == 0).Select(p => { try { return p.GetValue(pair); } catch { return null; } })).OfType<Entity>();
        private static GameObject _tip; private static bool _tipAsked; private static Canvas _tipCanvas;
        internal static void TipOff() { if (_tip != null) UnityEngine.Object.Destroy(_tip); _tip = null; _tipAsked = false; }
        /// <summary>Our own layer above all: the game's topmost one may belong to a screen that is just closing, and the tooltip vanishes with it.</summary>
        private static Canvas TipCanvas()
        {
            if (_tipCanvas != null) return _tipCanvas;
            var go = new GameObject("xo_autotest_tip", typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler)); UnityEngine.Object.DontDestroyOnLoad(go);
            _tipCanvas = go.GetComponent<Canvas>(); _tipCanvas.renderMode = RenderMode.ScreenSpaceOverlay; _tipCanvas.sortingOrder = 32000;
            _tipCanvas.additionalShaderChannels = AdditionalCanvasShaderChannels.TexCoord1 | AdditionalCanvasShaderChannels.TexCoord2 | AdditionalCanvasShaderChannels.TexCoord3 | AdditionalCanvasShaderChannels.Normal | AdditionalCanvasShaderChannels.Tangent;
            var s = go.GetComponent<UnityEngine.UI.CanvasScaler>(); s.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize; s.referenceResolution = new Vector2(1920, 1080); s.matchWidthOrHeight = 0.5f;
            Canvas.ForceUpdateCanvases(); return _tipCanvas;
        }

        /// <summary>Longer than its place and nothing to scroll with: the player cannot read the end.</summary>
        private static void Fits(TMP_Text t, string what)
        {
            if (!t.isActiveAndEnabled) throw new UsageException("the text of " + what + " stands in a hidden part of the screen: the player never sees it, its size says nothing");
            Canvas.ForceUpdateCanvases(); t.ForceMeshUpdate();
            var scroll = t.GetComponentInParent<UnityEngine.UI.ScrollRect>(); float has = t.rectTransform.rect.height, needs = t.preferredHeight;
            string view = scroll == null ? "no scrolling" : "scrolls " + (scroll.vertical ? "up and down" : "NOT up and down") + ", window " + (scroll.viewport != null ? scroll.viewport : (RectTransform)scroll.transform).rect.height.ToString("0") + ", inside " + (scroll.content != null ? scroll.content.rect.height.ToString("0") : "?");
            L.Info("TEXT", what + ": " + (t.text ?? "").Length + " letters, needs " + needs.ToString("0") + ", has " + has.ToString("0") + ", overflow " + t.overflowMode + (t.isTextTruncated ? ", CUT" : "") + ", smallest letters " + (t.enableAutoSizing ? t.fontSizeMin + " to " + t.fontSizeMax + ", now " : "") + t.fontSize.ToString("0.#") + "; " + view);
        }

        internal static void Register()
        {
            Commands.Register("screen", "<StrategyUIStates name> go there (ResearchQueue, EngineeringQueue, XenopediaBrowser, MainBase, GeoscapeMain ...), then wait 2", (w, a) =>
            {
                NeedStrategy(w);
                if (!Enum.TryParse(Arg(a, 0), true, out StrategyUIStates to)) throw new UsageException("no screen " + a[0]);
                if (to == StrategyUIStates.Armory || to == StrategyUIStates.SoldierEditor) throw new UsageException("the armoury needs a soldier: cmd soldier X"); // it crashes the game without one
                Entity b = w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().FirstOrDefault();
                w.QueueTrigger<StrategyUITriggers, IUIParameters, StrategyUIStates>(StrategyUITriggers.MoveTo, b == null || to == StrategyUIStates.GeoscapeMain || to == StrategyUIStates.XenopediaBrowser ? null : new GeoBaseContextParameters(b), to);
            });
            Commands.Register("pages.unlock", "<file regex> open these Xenopedia pages without their research", (w, a) =>
            {
                NeedStrategy(w); int n = 0;
                foreach (var p in Pages(w, Arg(a, 0))) if (!Open(p)) { p.TriggerUnlockedStateMachine(UnlockedStateMachineComponent.Triggers.Unlock); n++; }
                L.Info("STRATEGY", n + " pages unlocked");
            });
            Commands.Register("page", "<file regex> show this page (first cmd screen XenopediaBrowser, wait 2)", (w, a) =>
            {
                var p = Pages(w, Arg(a, 0)).FirstOrDefault(Open) ?? throw new UsageException("no open page matches " + a[0]);
                Browser(w).SetSelectedXenopediaEntry(p, true); L.Info("STRATEGY", "page " + Gear.PathOf(p));
            });
            Commands.Register("project.show", "<engineering/file> its text and cost in the panel of the open workshop (first cmd screen EngineeringQueue, wait 2); says whether the text fits. The research screen shows no such panel, its texts stand in the list: project.pick", (w, a) =>
            {
                // the panel hides itself as long as no project is chosen (nothing on offer), so it is taken from the open screen and not searched for
                var p = w.GetSystem<ProjectSystem>().GetProjectFromCache("projects/" + Arg(a, 0)); if (!p.IsSet) throw new UsageException("no project " + a[0]);
                object queue = null; Xenonauts.Strategy.UI.Components.Project.ProjectInfoController panel = null;
                foreach (var e in UnityEngine.Object.FindObjectsOfType<MonoBehaviour>()) { var f = HarmonyLib.AccessTools.Field(e.GetType(), "selectedProjectQueue"); if (f != null) { queue = f.GetValue(e); panel = HarmonyLib.AccessTools.Field(e.GetType(), "projectInfoController")?.GetValue(e) as Xenonauts.Strategy.UI.Components.Project.ProjectInfoController; if (queue != null && panel != null) break; } }
                if (panel == null || queue == null) throw new UsageException("no project screen is open, or it has no queue");
                if (!panel.gameObject.activeInHierarchy) throw new UsageException("the panel of this screen is hidden, the player never sees it. Research texts stand in the list: open the project, then cmd project.pick " + a[0] + " and assert project.seen? " + a[0]);
                panel.SetTarget(TTuples.New(queue as Entity, p.Value)); Fits(panel.projectDescriptionText, a[0]);
            });
            Commands.Register("project.pick", "<research/file | engineering/file> scroll to its row in the list of the open project screen and select it, as a click does; the project must be on offer (project? X open)", (w, a) =>
            {
                var p = Offer(w, Arg(a, 0)); var row = Row(p); if (row == null) throw new UsageException(a[0] + " has no row in the open list" + (Open(p) ? " (another tab, or no project screen)" : ", it is not on offer"));
                row.selectToggle.isOn = true; Canvas.ForceUpdateCanvases();
                var sc = row.GetComponentInParent<UnityEngine.UI.ScrollRect>(); float high = sc.content.rect.height - sc.viewport.rect.height; var c = new Vector3[4]; ((RectTransform)row.transform).GetWorldCorners(c);
                sc.normalizedPosition = new Vector2(0, high <= 0 ? 1 : 1 - Mathf.Clamp01((sc.content.rect.yMax - sc.content.InverseTransformPoint(c[1]).y) / high));
                L.Info("TEXT", a[0] + " selected, " + UnityEngine.Object.FindObjectsOfType<Xenonauts.Strategy.UI.Components.Project.AvailableProjectRowController>().Length + " rows in the list");
            });
            RegisterCheck("project.seen?", "<research/file | engineering/file> its whole description can be read on the screen now: shown, inside the list and the window, not cut, nothing on top, and there are letters in the picture (cmd project.pick or project.show and wait 1 first)", (w, a) =>
            {
                var p = Offer(w, Arg(a, 0)); string say = p.HasDescription() ? p.Description().value : ""; if (say.Length == 0) { Commands.Reason = "the project has no description"; return false; }
                if (UiPilot.InModal(w) || UiPilot.DialogOpen(w) || UiPilot.StoryOpen(w)) { Commands.Reason = "a window lies on top"; return false; }
                var all = UnityEngine.Object.FindObjectsOfType<TMP_Text>().Where(t => t.isActiveAndEnabled && t.text == say).ToList(); if (all.Count == 0) { Commands.Reason = "its text stands nowhere on the screen"; return false; }
                string why = null; foreach (var t in all) { why = ShotCheck.TextHidden(t); if (why == null) { Fits(t, a[0]); return true; } }
                Fits(all[all.Count - 1], a[0]); Commands.Reason = why; return false;
            });
            Commands.Register("armlist", "<0..1>|<item stem> scroll the list of weapons in the open armoury: 0 = top, 1 = bottom, or to the row of this item", (w, a) =>
            {
                var el = w.GetSystem<StrategyUISystem>().GetElement(StrategyUIStates.Armory) as ArmoryElement ?? throw new UsageException("no armoury"); var sc = el.armoryInventory.rowsScrollRect; Canvas.ForceUpdateCanvases();
                if (float.TryParse(Arg(a, 0), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float to)) { sc.normalizedPosition = new Vector2(0, 1 - to); return; }
                var re = Rx(a[0]); var row = sc.content.GetComponentsInChildren<MonoBehaviour>().Where(m => m.isActiveAndEnabled).FirstOrDefault(m => { var t = Traverse.Create(m).Property("Target"); if (!t.PropertyExists()) return false; var v = t.GetValue(); return v is Entity e ? re.IsMatch(Gear.PathOf(e) ?? "") : v != null && Members(v).Any(x => re.IsMatch(Gear.PathOf(x) ?? "")); });
                if (row == null) throw new UsageException("no row of " + a[0] + " in the list");
                float high = sc.content.rect.height - sc.viewport.rect.height, y = -(sc.content.InverseTransformPoint(row.transform.position).y - sc.content.rect.yMax) - sc.viewport.rect.height / 2;
                sc.normalizedPosition = new Vector2(0, high <= 0 ? 1 : 1 - Mathf.Clamp01(y / high));
            });
            Commands.Register("either", "\"command A\" \"command B\" ... the first that works, tried in turn; fails only when none does (a place that not every map has)", (w, a) =>
            {
                var why = new List<string>();
                foreach (string line in a)
                {
                    if (!Commands.Split(line, out string cmd, out string[] args) || !(Commands.All.TryGetValue(cmd, out var d) && d is Action<World, string[]> run)) throw new UsageException("no command in " + line);
                    try { run(w, args); L.Info("CMD", "either: " + line + (why.Count == 0 ? "" : ", after " + string.Join("; ", why))); return; } catch (Exception x) { why.Add(line + ": " + x.Message); }
                }
                throw new UsageException(string.Join("; ", why));
            });
            Commands.Register("mount", "<slot n>|empty <item stem> on the aircraft whose hangar page is open (cmd air.hangar X, wait 3): the item from the stores into weapon slot n, as the click in its list; `mount empty` clears all weapon slots", (w, a) =>
            {
                var page = UnityEngine.Object.FindObjectOfType<global::Strategy.UI.Components.XenonautAircraftController>() ?? throw new UsageException("no aircraft page is open"); var t = Traverse.Create(page);
                var slots = page.Target.GetSlots(AircraftSlots.Hardpoint()).Where(h => h.HardpointType().Is(DataLoadedEnums.HardpointType.Weapon())).ToList();
                var sys = w.GetSystem<AircraftInventorySystem>();
                foreach (var slot in Arg(a, 0) == "empty" ? slots : new List<Entity> { slots.ElementAtOrDefault((int)Num(a, 0) - 1) ?? throw new UsageException("only " + slots.Count + " weapon slots") })
                {
                    var offer = sys.GetAircraftEquipmentAtBase(page.Target.HomeBase(), slot).ToList(); var re = Rx(a[0] == "empty" ? "empty" : Arg(a, 1));
                    Entity item = offer.FirstOrDefault(i => re.IsMatch(Gear.PathOf(i) ?? "")); if (item == null) throw new UsageException("the list of this slot holds only " + string.Join(", ", offer.Select(x => Gear.PathOf(x))));
                    t.Method("OnSwapEquipment", new[] { typeof(Entity), typeof(Entity), typeof(bool) }, new object[] { slot, item, true }).GetValue();
                }
                L.Info("HOME", "weapon slots: " + string.Join(" | ", slots.Select(x => string.Join(", ", Gear.GetContentsOfInventorySlot(x).Select(Gear.PathOf)))));
            });
            Commands.Register("tip", "<item stem or regex> the item's own tooltip in the middle of the screen, taken from the stores (give it first); says whether it fits; cmd tip off", (w, a) =>
            {
                TipOff(); if (Arg(a, 0) == "off") return;
                var re = Rx(a[0]); Entity home = Game.FirstBase(w) ?? throw new UsageException("no base");
                Entity item = Gear.GetContentsOfInventorySlot(Gear.Slot(home, MainBaseSlots.Stores())).FirstOrDefault(i => re.IsMatch(Gear.PathOf(i) ?? "")) ?? throw new UsageException("the stores hold no " + a[0]);
                _tip = global::Strategy.UI.StrategyTooltips.CreateItemTooltip(w, item);   // as the lists of the game do: that of its ground-combat twin first
                var canvas = TipCanvas();
                _tip.transform.SetParent(canvas.transform, false); _tip.transform.SetAsLastSibling(); _tip.SetActive(true); _tipAsked = true;
                var r = (RectTransform)_tip.transform; r.anchorMin = r.anchorMax = r.pivot = new Vector2(0.5f, 0.5f); r.anchoredPosition = Vector2.zero;
                UnityEngine.UI.LayoutRebuilder.ForceRebuildLayoutImmediate(r);
                L.Info("TEXT", a[0] + ": tooltip " + r.rect.width.ToString("0") + " x " + r.rect.height.ToString("0") + " on a screen of " + ((RectTransform)canvas.transform).rect.size);
                foreach (var t in _tip.GetComponentsInChildren<TMP_Text>().Where(t => (t.text ?? "").Length > 60)) Fits(t, a[0]);
                if (_tip.GetComponentsInChildren<TMP_Text>().Any(t => (t.text ?? "").Trim() == "Placeholder")) throw new UsageException("the tooltip of " + a[0] + " only says Placeholder");
            });
            RegisterCheck("tip.seen?", "the tooltip of the last `cmd tip` is drawn: shown, on the screen, not cut, letters in the picture, and the picture there is another one than before it (until 10 tip.seen? waits for it)", (w, a) =>
            {
                if (!_tipAsked) throw new UsageException("no `cmd tip <item>` before");
                if (_tip == null) { Commands.Reason = "the tooltip is gone, somebody destroyed it"; return false; }
                if (!_tip.activeInHierarchy) { Commands.Reason = "the tooltip is switched off"; return false; }
                var t = _tip.GetComponentsInChildren<TMP_Text>().Where(x => !string.IsNullOrWhiteSpace(x.text)).OrderByDescending(x => x.text.Length).FirstOrDefault();
                if (t == null) { Commands.Reason = "the tooltip has no text"; return false; }
                Commands.Reason = ShotCheck.TextHidden(t) ?? ShotCheck.Unchanged(t); return Commands.Reason == null;
            });
            // every page once, as a click on its row does; a page without text or picture, or with an unfilled placeholder, is named
            RegisterCheck("pages.open?", "<file regex> <op> <n> so many pages can be shown, each with title, text and picture", (w, a) =>
            {
                var el = Browser(w); var bad = new List<string>(); var all = Pages(w, Arg(a, 0)).Where(Open).ToList(); int good = 0;
                var shown = Traverse.Create(el).Field("selectedXenopediaEntryContainer").GetValue<GameObject>();
                foreach (var p in all)
                {
                    string name = Gear.PathOf(p) ?? "?", why = null;
                    try
                    {
                        el.SetSelectedXenopediaEntry(p, true);
                        var c = shown.GetComponentsInChildren<ComposableXenopediaEntryController>().LastOrDefault(x => ReferenceEquals(x.Target, p));
                        if (c == null) why = "nothing is shown";
                        else
                        {
                            var texts = c.GetComponentsInChildren<TMP_Text>().Select(t => t.text ?? "").ToList(); string body = string.Join(" ", texts);
                            if (texts.Sum(t => t.Length) < 80) why = "only " + texts.Sum(t => t.Length) + " letters";
                            else if (Regex.IsMatch(body, @"\{\{|\}\}|#ERROR|MISSING|TODO", RegexOptions.None)) why = "unfilled text: " + Regex.Match(body, @".{0,30}(\{\{|\}\}|#ERROR|MISSING|TODO).{0,30}").Value;
                            else if (c.portraitImage == null || c.portraitImage.sprite == null) why = "no picture";
                        }
                    }
                    catch (Exception x) { why = L.Say(x); }
                    if (why == null) good++; else bad.Add(name + ": " + why);
                }
                L.Info("PAGES", good + " of " + all.Count + " fine" + (bad.Count == 0 ? "" : "; " + string.Join(" | ", bad.Take(30))));
                if (bad.Count > 0) return false;
                return Compare(good, a, 1);
            });
        }

        private static Entity Offer(World w, string project) { NeedStrategy(w); var p = w.GetSystem<ProjectSystem>().GetProjectFromCache("projects/" + project); return p.IsSet ? p.Value : throw new UsageException("no project " + project); }
        private static Xenonauts.Strategy.UI.Components.Project.AvailableProjectRowController Row(Entity p) =>
            UnityEngine.Object.FindObjectsOfType<Xenonauts.Strategy.UI.Components.Project.AvailableProjectRowController>().FirstOrDefault(r => r.Target != null && r.Target.Y == p);
        private static bool Open(Entity p) => p.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Unlocked);
        private static List<Entity> Pages(World w, string rx)
        {
            var re = Rx(rx);
            return w.FindAllEntitiesMatching(XenonautsArchetypes.XenopediaEntry.Matcher).Where(p => !p.XenopediaMeta().Has(XenopediaMetaComponent.Type.Category) && re.IsMatch(Gear.PathOf(p) ?? "")).ToList();
        }
        private static StrategyXenopediaBrowserElement Browser(World w)
        {
            NeedStrategy(w);
            var el = w.GetSystem<StrategyUISystem>().GetElement(StrategyUIStates.XenopediaBrowser) as StrategyXenopediaBrowserElement;
            if (el == null || !el.gameObject.activeInHierarchy) throw new UsageException("the Xenopedia is not open: cmd screen XenopediaBrowser, wait 2");
            return el;
        }
    }
}
