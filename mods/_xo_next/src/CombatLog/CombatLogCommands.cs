using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using UnityEngine;
using UnityEngine.EventSystems;

namespace XoOverhaul.CombatLog
{
    // Commands for our own test harness. Does nothing at all without it.
    internal static class CombatLogCommands
    {
        private static Line _marked; // lines up to it do not count
        private static float _health;

        internal static void Bind()
        {
            try
            {
                if (!(AppDomain.CurrentDomain.GetData("xo.autotest") is Dictionary<string, Delegate> all)) return;
                _marked = null;
                void C(string name, Action<World, string[]> run) => all[name] = run;
                void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;
                C("xo_log", (w, a) => CombatLogSystem.Open = a[0] == "open");
                C("xo_logkey", (w, a) => Log(w).OnKey(new Common.Input.KeyboardCodeStateReport(Vector2.zero, Common.Input.DataStructures.KeyState.Down, CombatLogSystem.KEY, Common.Input.DataStructures.Modifiers.None)));
                C("xo_logmark", (w, a) => _marked = Log(w).Book.Lines.LastOrDefault());
                C("xo_logdump", (w, a) => { foreach (var l in Log(w).Book.Lines) Overhaul.Log.Error($"[xo] test: log {(l.Header ? "==" : l.Side.ToString())} {l.Text}{(l.Place == null ? "" : " @")}"); });
                C("xo_logfill", (w, a) => { for (int i = 0; i < int.Parse(a[0]); i++) Log(w).Book.Note("filler " + i); });
                Q("xo_logopen?", (w, a) => Log(w).Panel?.IsShown == true);
                Q("xo_logdead?", (w, a) => Log(w).Off);
                Q("xo_loglines?", (w, a) => TestHooks.Compare(New(w).Count, a, 0));                                             // op n, since the mark
                Q("xo_logsays?", (w, a) => New(w).Any(l => a.All(word => l.Text.IndexOf(word.Replace('_', ' '), StringComparison.OrdinalIgnoreCase) >= 0))); // one new line has all these words (_ = space)
                Q("xo_logplace?", (w, a) => New(w).Any(l => l.Place != null && a.All(word => l.Text.IndexOf(word.Replace('_', ' '), StringComparison.OrdinalIgnoreCase) >= 0)));
                Q("xo_loglook?", (w, a) => Log(w).LookAt(New(w).Last(l => l.Place != null)));                                   // as a click on the newest line with a place
                Q("xo_logdamage?", (w, a) => TestHooks.Compare(New(w).Sum(l => Numbers(l.Text)), a, 0));                        // op n: all "n damage" of the new lines
                C("xo_lognote", (w, a) => { _marked = Log(w).Book.Lines.LastOrDefault(); _health = Unit(w, a[0]).HitPoints().Value; });   // UNIT, also sets the mark
                Q("xo_logtrue?", (w, a) =>                                                                                      // UNIT: the damage in the new lines is what he lost; for one victim
                {
                    float lost = _health - Unit(w, a[0]).HitPoints().Value;
                    int told = New(w).Sum(l => Numbers(l.Text));
                    Overhaul.Log.Error($"[xo] test: lost {lost}, the log says {told}");
                    return Math.Abs(lost - told) < 0.6f;
                });
                Q("xo_logfree?", (w, a) => Free(Log(w).Panel));
            }
            catch (Exception e) { Overhaul.ErrorOnce("combatlog.commands", e); }
        }

        private static Entity Unit(World w, string name) =>
            (Entity)HarmonyLib.AccessTools.Method(typeof(TestHooks), "Unit").Invoke(null, new object[] { w, name });

        private static CombatLogSystem Log(World w) => w.GetSystem<CombatLogSystem>() ?? throw new InvalidOperationException("the combat log does not run");

        private static List<Line> New(World w)
        {
            var lines = Log(w).Book.Lines;
            int from = _marked == null ? 0 : lines.IndexOf(_marked) + 1;
            return lines.Skip(from).Where(l => !l.Header).ToList();
        }

        private static int Numbers(string text) =>
            System.Text.RegularExpressions.Regex.Matches(text, @"(\d+) damage").Cast<System.Text.RegularExpressions.Match>().Sum(m => int.Parse(m.Groups[1].Value));

        // Clicks inside belong to the log, clicks two pixels beside it do not.
        private static bool Free(Panel panel)
        {
            var (window, button) = panel.OnScreen();
            bool Ours(Vector2 at)
            {
                var hits = new List<RaycastResult>();
                EventSystem.current.RaycastAll(new PointerEventData(EventSystem.current) { position = at }, hits);
                return hits.Any(h => panel.Owns(h.gameObject));
            }
            bool ok = true;
            foreach (var box in panel.IsShown ? new[] { window, button } : new[] { button })
            {
                Overhaul.Log.Error($"[xo] test: log box {box} of {Screen.width} x {Screen.height}");
                ok &= Ours(box.center) && !Ours(new Vector2(box.xMax + 3, box.center.y)) && !Ours(new Vector2(box.center.x, box.yMax + 3)) && !Ours(new Vector2(box.center.x, box.yMin - 3));
            }
            return ok && (panel.IsShown || !Ours(window.center));
        }
    }
}
