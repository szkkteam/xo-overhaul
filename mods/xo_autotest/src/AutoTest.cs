using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Systems;
using Code.Screens.Common.Systems;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Descriptors;
using Common.FSM.Events;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Events;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Events;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;

namespace XoAutoTest
{
    /// <summary>
    /// Unattended test script. Env XO_AUTOTEST = script file, XO_SHOTS = screenshot folder. Syntax: docs/tools.md "Test harness".
    /// Runs as a coroutine on our own object, so it survives screen changes. Always ends with "[xo] AUTOTEST DONE" and quits the game.
    /// </summary>
    public static class AutoTest
    {
        public static bool Active { get; private set; }
        private static int _pass, _fail;
        private static bool _ok; private static string _why; // result of the running step
        private static string _missions = "ignore";
        private static readonly Dictionary<string, string> _saves = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);

        internal static void StartIfRequested()
        {
            string p = Environment.GetEnvironmentVariable("XO_AUTOTEST");
            if (string.IsNullOrEmpty(p) || Active) return;
            Active = true;
            Application.runInBackground = true;
            Host.Run(Main(p));
        }

        private static float Now => Time.realtimeSinceStartup;
        private static void Fail(string why) { _ok = false; _why = why; }

        private static float _deadline = float.MaxValue;
        private static string _shotDir, _script;
        private static bool _baseSaved; private static string _basePath;
        private const string BASE_SAVE = "batchbase";

        /// <summary>XO_AUTOTEST holds one or more script paths separated by ';'. All run in this one game start.</summary>
        private static IEnumerator Main(string list)
        {
            string[] paths = list.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
            float limit = float.TryParse(Environment.GetEnvironmentVariable("XO_TIMEOUT"), NumberStyles.Float, CultureInfo.InvariantCulture, out float x) && x > 0 ? x : 900;
            string shots = Environment.GetEnvironmentVariable("XO_SHOTS");
            int pass = 0, fail = 0;
            float t0 = Now;
            yield return Until(AtMenu, 180);
            bool menu = _ok;
            if (menu) L.Info("TEST", "main menu after " + (Now - t0).ToString("0") + "s, " + paths.Length + " script(s)");
            else { fail++; L.Fail("TEST", "main menu not reached: " + UiPilot.Dump()); }
            if (menu) yield return new WaitForSecondsRealtime(1f);
            for (int i = 0; menu && i < paths.Length; i++)
            {
                _script = Path.GetFileNameWithoutExtension(paths[i]); _pass = _fail = 0; _first = null;
                _shotDir = string.IsNullOrEmpty(shots) ? null : paths.Length > 1 ? Path.Combine(shots, _script) : shots;
                Mark("BEGIN name=" + _script);
                float t = Now; _deadline = t + limit;
                yield return Guard(Script(paths[i]), false);
                // the game is stuck in the previous script: quit, run.py starts it again with this script and the rest
                if (_stuck) { Mark("ABORT name=" + _script); fail++; break; }
                if (!_ok && _fail == 0) StepFailed("(script)", _why);
                if (Watch.Count > 0)
                {
                    string ex = Watch.Count + " exception line(s) in the log, first: " + Watch.First;
                    if (Watch.Fails) StepFailed("(exceptions)", ex); else L.Warn("TEST", ex);
                }
                _deadline = float.MaxValue;
                Mark("END name=" + _script + " pass=" + _pass + " fail=" + _fail + " warn=" + L.Warns + " sec=" + (Now - t).ToString("0", CultureInfo.InvariantCulture) + " first=" + (_first ?? "").Replace('\n', ' '));
                pass += _pass; fail += _fail;
            }
            Mark("STOP");
            Debug.LogFormat(LogType.Warning, LogOption.NoStacktrace, null, "{0}", "[xo] AUTOTEST DONE pass=" + pass + " fail=" + fail);
            yield return new WaitForSecondsRealtime(1f);
            Application.Quit(fail == 0 ? 0 : 1);
        }

        private static string _first; private static bool _stuck;
        private static void StepFailed(string step, string why)
        {
            _fail++; if (_first == null) _first = step + ": " + why;
            L.Fail("TEST", step + " " + why); L.Info("TEST", "STATE " + UiPilot.Dump());
        }
        /// <summary>Lines run.py reads to know which script is running.</summary>
        private static void Mark(string s) => Debug.LogFormat(LogType.Warning, LogOption.NoStacktrace, null, "{0}", "[xo] BATCH " + s);
        private static bool AtMenu() => !Game.Transitioning && Game.Screen == GameScreens.MainMenu;

        /// <summary>Everything a script may have switched for the session.</summary>
        private static void ResetSession()
        {
            Tac.Reset(); Screens.TipOff(); Hold.Set(false, "new script"); Clock.Set(false, "new script"); Crews.Reset(); Shots.Reset(); ShotCheck.Reset(); Projects.Reset(); Results.Reset(); Watch.Reset();
            _missions = "ignore"; UiPilot.DialogPolicy = "accept"; _saves.Clear();
            L.ResetCounts();
            Time.timeScale = 1; _speed = SPEED;
            Commands.RunResets();
        }

        private static IEnumerator Script(string path)
        {
            _ok = true; _why = null;
            string[] lines;
            try { lines = File.ReadAllLines(path); } catch (Exception e) { Fail("script not readable: " + e.Message); yield break; }
            bool needsStrategy = lines.Any(l => System.Text.RegularExpressions.Regex.IsMatch(l, "^\\s*#\\s*needs:\\s*strategy\\b"));
            ResetSession();
            // a clean start: the shared base save (straight from wherever we are), else the main menu
            bool ready = false;
            if (needsStrategy && _baseSaved && !AtMenu()) { yield return Load(BASE_SAVE); ready = _ok; if (!ready) L.Warn("TEST", "base save did not load from here, going through the menu"); _ok = true; }
            if (!ready)
            {
                if (!AtMenu()) yield return ToMenu();
                if (!_ok) { _stuck = true; Fail("cannot reach the menu: " + _why); L.Fail("TEST", "cannot leave the previous script: " + UiPilot.Dump()); yield break; }
                if (needsStrategy && _baseSaved) { yield return Load(BASE_SAVE); ready = _ok; }
                else if (needsStrategy) { yield return NewGame(false, false); if (_ok) { yield return Save(BASE_SAVE); _baseSaved = _ok; } ready = _ok; }
                if (needsStrategy && !ready) { Fail("no fresh strategy start: " + _why); yield break; }
            }
            if (needsStrategy) { L.Info("TEST", "fresh strategy start ready"); L.ResetCounts(); }
            for (int i = 0; i < lines.Length; i++)
            {
                string line = lines[i]; int c = line.IndexOf('#'); if (c >= 0) line = line.Substring(0, c);
                line = line.Trim();
                if (line.Length == 0) continue;
                if (line == "quit") break;
                float t = Now; _ok = true; _why = null;
                L.Info("TEST", "STEP " + (i + 1) + ": " + line);
                // must <step>: later steps depend on this one, so a failure ends the script here instead of after a row of echoes
                bool must = line == "must" || line.StartsWith("must ") || line.StartsWith("must\t");
                // need <step>: only its own section depends on it, so a failure goes on at the next `section`
                bool need = line == "need" || line.StartsWith("need ") || line.StartsWith("need\t");
                yield return Guard(Step(must || need ? line.Substring(4).Trim() : line));
                string took = " (" + (Now - t).ToString("0.0") + "s)";
                if (_ok) { _pass++; L.Pass("TEST", line + took); continue; }
                StepFailed(line, _why + took);
                yield return new WaitForEndOfFrame();
                if (_fail <= MAX_FAIL_SHOTS) Shot("fail_" + (i + 1)); else if (_fail == MAX_FAIL_SHOTS + 1) L.Info("TEST", "no more pictures of failed steps in this script");
                if (_fail >= MAX_FAILS) { L.Info("TEST", "stopping this script: " + _fail + " failed steps"); break; }
                if (Now > _deadline) { L.Info("TEST", "script time is up"); break; }
                if (need)
                {
                    int next = Array.FindIndex(lines, i + 1, l => l.TrimStart().StartsWith("section "));
                    if (next < 0) { L.Info("TEST", "stopping this script: no section behind '" + line + "'"); break; }
                    L.Info("TEST", "skipping to line " + (next + 1) + ", " + lines[next].Trim() + ": this section depends on '" + line + "'"); i = next - 1; continue;
                }
                if (must || IsFatal(line)) { L.Info("TEST", "stopping this script: later steps depend on '" + line + "'"); break; }
            }
            _ok = true;
        }

        private const int MAX_FAIL_SHOTS = 10, MAX_FAILS = 25;

        private static bool IsFatal(string line) { string c = line.Split(' ')[0]; return c != "fire" && c != "assert" && c != "cmd" && c != "shot" && c != "log" && c != "policy" && c != "move"; }

        /// <summary>Runs a nested coroutine; an exception becomes a failed step instead of a dead runner.</summary>
        private static IEnumerator Guard(IEnumerator co, bool timed = true)
        {
            var stack = new Stack<IEnumerator>(); stack.Push(co);
            while (stack.Count > 0)
            {
                if (timed && Now > _deadline) { Fail("script time limit reached"); yield break; }
                object cur;
                try
                {
                    if (!stack.Peek().MoveNext()) { stack.Pop(); continue; }
                    cur = stack.Peek().Current;
                }
                catch (Exception e) { L.Ex("TEST", e); Fail(L.Say(e)); yield break; }
                if (cur is IEnumerator n && !(cur is CustomYieldInstruction)) { stack.Push(n); continue; }
                yield return cur;
            }
        }

        private static IEnumerator Until(Func<bool> f, float timeout, Action tick = null)
        {
            float end = Now + timeout, beat = Now + 60, last = Now, spare = 900; _ok = true;   // spare: a loading screen does not use up the time (a busy computer loads for minutes)
            while (true)
            {
                bool done = false;
                try { tick?.Invoke(); done = f(); } catch (Exception e) { L.Ex("TEST wait", e); Fail(L.Say(e)); yield break; }
                if (done) yield break;
                float step = Now - last; last = Now;
                if (spare > 0 && Game.Transitioning) { end += step; spare -= step; }
                if (Now > end) { Fail("timeout " + timeout + "s"); yield break; }
                if (Now > beat) { beat = Now + 60; L.Info("TEST", "still waiting, " + (end - Now).ToString("0") + "s left: " + UiPilot.Dump()); }   // run.py takes silence for a hang
                yield return null;
            }
        }

        /// <summary>Run inside the world's own update, where the game's "current world" is set.</summary>
        private static IEnumerator InWorld(Action<World> a)
        {
            World w = Game.World; bool done = false; Exception ex = null;
            if (w == null) { Fail("no world"); yield break; }
            w.QueueTask(delegate { try { a(w); } catch (Exception e) { ex = e; } done = true; });
            float end = Now + 20;
            while (!done) { if (Now > end) { Fail("world does not update"); yield break; } yield return null; }
            if (ex is UsageException) Fail(ex.Message);
            else if (ex != null) { L.Ex("TEST", ex); Fail(L.Say(ex)); }
        }

        private static float Num(string[] a, int i, float def) => a.Length > i && float.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out float f) ? f : def;

        private static IEnumerator Step(string line)
        {
            string[] a = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (a.Length == 0) { Fail("must|need <step>"); yield break; }
            string rest = line.Length > a[0].Length ? line.Substring(a[0].Length).Trim() : "";
            switch (a[0].ToLowerInvariant())
            {
                case "log": L.Info("TEST", rest); yield break;
                case "newgame": yield return NewGame(a.Contains("tutorial"), a.Contains("nobase")); yield break;
                case "wait": yield return Wait(a); yield break;
                case "days": yield return Days(Num(a, 1, 1), Num(a, 2, 60 + 30 * Num(a, 1, 1))); yield break;
                case "mission": yield return Mission(a.Length > 1 ? a[1] : "next", Num(a, 2, 300), a.Length > 3 && a[3] == "team"); yield break;
                case "endturn": yield return EndTurns((int)Num(a, 1, 1), Num(a, 2, 900)); yield break;
                case "win" when a.Length > 1 && a[1] == "next": yield return WinNext(Num(a, 2, 400)); yield break;
                case "win": yield return Win(Num(a, 1, 240)); yield break;
                case "save": yield return Save(a.Length > 1 ? a[1] : "autotest"); yield break;
                case "load": yield return Load(a.Length > 1 ? a[1] : "autotest"); yield break;
                case "menu": yield return ToMenu(); yield break;
                case "move": yield return Move(a); yield break;
                case "section": yield break;   // a landmark for `need`
                case "fire": yield return Fire(rest, true); yield break;
                case "policy":
                    if (a.Length > 2 && a[1] == "missions" && (a[2] == "ignore" || a[2] == "autoresolve" || a[2] == "play")) _missions = a[2];
                    else if (a.Length > 2 && a[1] == "dialogs" && (a[2] == "accept" || a[2] == "cancel" || a[2] == "none")) UiPilot.DialogPolicy = a[2];
                    else if (a.Length > 2 && a[1] == "exceptions" && (a[2] == "fail" || a[2] == "warn")) Watch.Fails = a[2] == "fail";
                    else if (a.Length > 2 && a[1] == "speed") _speed = Mathf.Clamp(Num(a, 2, 1), 0.1f, 10);
                    else Fail("policy missions ignore|autoresolve|play, policy dialogs accept|cancel|none, policy exceptions fail|warn, or policy speed <n>");
                    yield break;
                case "cmd":
                    if (a.Length > 1 && a[1] == "tryfire") { yield return Fire(rest.Substring(7).Trim(), false); yield break; }
                    if (a.Length > 2 && a[1] == "tip" && a[2] != "off") { Screens.TipOff(); yield return null; yield return new WaitForEndOfFrame(); ShotCheck.Grab(); ShotCheck.KeepBefore(); }
                    string bad = null; Tac.Killed.Clear();
                    if (Game.World == null) bad = Commands.Run(rest); else yield return InWorld(w => bad = Commands.Run(rest));
                    if (_ok && bad != null) Fail(bad);
                    // the body leaves the board some frames later; the next line may want its tile
                    if (_ok && Tac.Killed.Count > 0) { Time.timeScale = _speed; yield return Until(() => Game.World == null || Tac.Killed.All(u => u.World != Game.World || Tac.DeathDone(u)), 45); Time.timeScale = 1; if (!_ok) { _ok = true; L.Warn("TEST", "a killed unit has not finished dying after 45s"); } }
                    yield break;
                case "assert":
                    bool res = false; string why = null;
                    if (AsksPicture(rest)) { yield return new WaitForEndOfFrame(); ShotCheck.Grab(); }
                    if (Game.World == null) res = Commands.Check(rest, out why); else yield return InWorld(w => res = Commands.Check(rest, out why));
                    if (_ok && !res) Fail(why);
                    yield break;
                case "until":
                    // until <seconds> <check …>: asks twice a second; an answer that cannot be given yet (no window, no fight) counts as no
                    float limit = Num(a, 1, 0); string ask = a.Length > 2 ? rest.Substring(a[1].Length).Trim() : null, no = "never asked"; bool yes = false;
                    if (limit <= 0 || ask == null) { Fail("until <seconds> <check ...>"); yield break; }
                    for (float end = Now + limit; !yes;)
                    {
                        if (AsksPicture(ask)) { yield return new WaitForEndOfFrame(); ShotCheck.Grab(); }
                        if (!Game.Transitioning && Game.World != null) { yield return InWorld(w => yes = Commands.Check(ask, out no, true)); if (!_ok) { no = _why; _ok = true; _why = null; } }
                        if (yes) break;
                        if (Now > end) { Fail("not within " + limit + "s: " + no); yield break; }
                        yield return new WaitForSecondsRealtime(0.5f);
                    }
                    yield break;
                case "shot": yield return new WaitForSecondsRealtime(0.5f); yield return new WaitForEndOfFrame(); string twin = Shot(a.Length > 1 ? a[1] : "shot"); if (Game.Transitioning) Fail("the picture shows a loading screen"); else if (a.Length > 2 && a[2] == "new" && twin != null) Fail("the picture is the same as " + twin + ", nothing new is on the screen"); yield break;
                default: Fail("unknown step"); yield break;
            }
        }

        /// <summary>Checks that look at the pixels need a fresh frame.</summary>
        private static bool AsksPicture(string check) { string c = check.TrimStart('!'); return c.StartsWith("visible?") || c.StartsWith("project.seen?") || c.StartsWith("tip.seen?"); }

        private static string Shot(string name)
        {
            try
            {
                string dir = _shotDir;
                if (string.IsNullOrEmpty(dir)) return null;
                Directory.CreateDirectory(dir);
                return ShotCheck.Save(Path.Combine(dir, name + ".png"), name);
            }
            catch (Exception e) { L.Warn("TEST", "shot: " + e.Message); return null; }
        }

        private static bool StrategyReady() => !Game.Transitioning && Game.Screen == GameScreens.Strategy && Game.InStrategy && Game.StrategyEntered;
        private static bool TacticalReady() => !Game.Transitioning && Game.Screen == GameScreens.GroundCombat && Game.InTactical && Game.TacticalUi(Game.World) == GroundCombatUIState.PlayerControl;
        /// <summary>Nothing on top of the geoscape.</summary>
        private static bool StrategyFree() => StrategyReady() && !UiPilot.InModal(Game.World) && !UiPilot.DialogOpen(Game.World) && !UiPilot.StoryOpen(Game.World);
        private static void Pilot() => UiPilot.Tick(Game.World);

        private static IEnumerator Wait(string[] a)
        {
            string what = a.Length > 1 ? a[1] : "1";
            if (float.TryParse(what, NumberStyles.Float, CultureInfo.InvariantCulture, out float s)) { yield return new WaitForSecondsRealtime(s); yield break; }
            switch (what)
            {
                case "strategy": yield return Until(StrategyFree, Num(a, 2, 240), Pilot); break;
                case "gc": yield return Until(TacticalReady, Num(a, 2, 300), Pilot); break;
                case "menu": yield return Until(() => !Game.Transitioning && Game.Screen == GameScreens.MainMenu, Num(a, 2, 120)); break;
                default: Fail("wait strategy|gc|menu|<seconds>"); break;
            }
        }

        private static IEnumerator NewGame(bool tutorial, bool noBase)
        {
            var cfg = XenonautsConstants.DifficultyConfigs.DEFAULT;
            var p = NewGameParameters.Prototypes.NewGame("xo autotest", cfg, tutorial, false, false, false, false).Copy();
            // vanilla ends the campaign when nobody attends the scripted first mission within 3 days
            if (p.gameOvers != null)
            {
                int had = p.gameOvers.Count; p.gameOvers = p.gameOvers.Where(g => !(g as Common.Content.AssetReference<Artitas.Template>)?.Descriptor?.ToString().Contains("atlas_reclaim") ?? true).ToList();
                L.Info("TEST", "game overs " + had + " -> " + p.gameOvers.Count + " (first mission may be ignored)");
            }
            if (!Game.Main.ScreenManager.RequestMoveTo(GameScreens.Strategy, p)) { Fail("screen manager refused"); yield break; }
            yield return new WaitForSecondsRealtime(1f);
            yield return Until(StrategyReady, 240);
            if (!_ok) yield break;
            yield return new WaitForSecondsRealtime(2f);
            if (tutorial || noBase) yield break;
            yield return Until(() => Game.StrategyUi(Game.World) == StrategyUIStates.StrategyIntro, 20);
            _ok = true; // no intro is fine as long as a base can be placed
            Entity b = null;
            yield return InWorld(w =>
            {
                b = Game.FirstBase(w) ?? StrategyTools.PlaceFirstBase(w, "Test Base");
                if (UiPilot.InModal(w)) w.QueueTrigger(StrategyUITriggers.Hide);
            });
            if (!_ok) yield break;
            if (b == null) { Fail("no base placed"); yield break; }
            yield return Until(StrategyFree, 60, Pilot);
            yield return new WaitForSecondsRealtime(1f);
            if (_ok) yield return Until(StrategyFree, 60, Pilot);
        }

        private static IEnumerator Days(float n, float timeout)
        {
            if (!StrategyReady()) { Fail("not in strategy"); yield break; }
            Clock.Set(false, "days");
            DateTime target = Game.Now(Game.World).AddDays(n); float end = Now + timeout; int speedAt = 0; float next = 0;
            DateTime seen = default; float moved = Now; bool warned = false;
            while (true)
            {
                if (Now > end) { Fail("timeout " + timeout + "s"); yield break; }
                World w = Game.World;
                if (Game.Transitioning || w == null) { moved = Now; yield return null; continue; }
                if (Game.IsStrategy(w))
                {
                    var now = Game.Now(w);
                    if (w.GetSystem<StrategyLogicSystem>().StateMachine.State.ToString() == "GameOver") { Fail("the campaign is over (game over) on " + now.ToString("yyyy-MM-dd HH:mm")); yield break; }
                    if (now != seen) { seen = now; moved = Now; warned = false; }
                    else if (Now - moved > 20 && !warned) { warned = true; L.Warn("TEST", "the clock stands still: " + UiPilot.Dump()); }
                    else if (Now - moved > 75) { Fail("the clock stands still, see above"); yield break; }
                }
                else moved = Now;
                if (Game.IsTactical(w)) { L.Info("TEST", "mission started by the game during days, winning it"); yield return Until(TacticalReady, 300, Pilot); if (_ok) yield return Win(240); if (!_ok) yield break; moved = Now; speedAt = 0; continue; }
                if (Game.Now(w) >= target) break;
                if (UiPilot.Tick(w)) { speedAt = 0; yield return null; continue; }
                if (_missions != "ignore" && Missions.OnMap(w).Count > 0)
                {
                    Entity site = Missions.OnMap(w)[0]; string d = site.Mission().value.DefinitionType.Name;
                    if (_missions == "autoresolve")
                    {
                        yield return InWorld(x => { if (site.Mission().Is<IMissionWithStateActivity>() && site.Mission().As<IMissionWithStateActivity>().CanStateMissionSuccess()) { site.Mission().As<IMissionWithStateActivity>().StateMissionSuccess(); L.Info("TEST", "closed site " + d + " as not attended"); } });
                        yield return new WaitForSecondsRealtime(1f);
                    }
                    else
                    {
                        string why = null; yield return InWorld(x => why = Missions.Launch(x, site));
                        if (why == null) { yield return Until(TacticalReady, 300, Pilot); if (_ok) yield return Win(240); }
                        else L.Info("TEST", "site " + d + " waits: " + why);
                        moved = Now; speedAt = 0;
                    }
                    if (!_ok) yield break;
                }
                // full speed; repeated because popups and reports pause the clock
                if (speedAt == 0 || Now > next)
                {
                    next = Now + 1f; speedAt = 1;
                    yield return InWorld(x => { x.HandleEvent(TimeControlCommand.SetSpeedTo(3)); x.HandleEvent(TimeControlCommand.Resume(true)); });
                    if (!_ok) { if (Game.Transitioning) _ok = true; else yield break; }
                }
                yield return null;
            }
            yield return InWorld(x => x.HandleEvent(TimeControlCommand.Pause()));
            L.Info("TEST", "date " + Game.Now(Game.World).ToString("yyyy-MM-dd HH:mm"));
        }

        private static IEnumerator Mission(string what, float timeout, bool team = false)
        {
            string why = null; Hold.Set(false, "next mission"); Clock.Set(false, "next mission");
            // the mission before may have ended a moment ago: let the dropship fly home
            for (int i = 0; ; i++)
            {
                bool away = false; yield return InWorld(w => away = Game.IsStrategy(w) && Missions.ReadyDropship(w, out string no) == null && no == Missions.AWAY);
                if (!_ok) yield break;
                if (!away) { if (i > 0) L.Info("TEST", "the dropship is back after " + (i * 3) + " hours"); break; }
                if (i == 24) { Fail("the dropship did not come home in 3 days"); yield break; }
                yield return Days(0.125f, 60); if (!_ok) yield break;
            }
            yield return InWorld(w => why = Missions.LaunchByName(w, what, team));
            if (!_ok) yield break;
            if (why != null) { Fail(why); yield break; }
            float t = Now;
            yield return Until(() => Missions.LaunchError != null || TacticalReady(), timeout, Pilot);
            if (_ok && Missions.LaunchError != null) Fail("launch failed: " + Missions.LaunchError);
            if (_ok) L.Info("TEST", "mission playable after " + (Now - t).ToString("0") + "s, map " + Game.World.Name);
        }

        /// <summary>Time factor while a turn plays (the game itself never uses timeScale). Asserts and pictures run at 1.</summary>
        private static float _speed = SPEED; private const float SPEED = 3;

        private static IEnumerator EndTurns(int n, float timeout)
        {
            for (int i = 0; i < n; i++)
            {
                World w = Game.World;
                if (!Game.IsTactical(w)) { Fail("not in a mission"); yield break; }
                int turn = Game.PlayerTurn; bool ended = false; float t = Now; Crews.TurnStarts(i == 0); TurnWatch.Start();
                yield return Until(() => ended = w.GetSystem<GroundCombatUIStateSystem>().TryEndTurn(w, Game.Player(w)), 60, Pilot);
                if (!_ok) { Fail("could not end the turn (actions still running?)"); yield break; }
                float over = Now;
                // slow is fine (loaded machine, many units in sight); standing still is not
                string sign = null; float moved = Now, look = 0, left = Now; bool stuck = false, nobody = false; Time.timeScale = _speed;
                yield return Until(() =>
                {
                    try { TurnWatch.Frame(Game.World); } catch (Exception e) { L.Info("TURN", "not measured: " + e.Message); }
                    if (Game.MissionOver || (Game.PlayerTurn > turn && TacticalReady())) return true;
                    if (Now < look) return false;
                    look = Now + 2; string s = UiPilot.TurnSign(w);
                    // with nowin on and none of ours left the game plays round after round by itself, never hands back and does not count our turns
                    if (w.FindGroup<Xenonauts.GroundCombat.Components.Groups.CombatantsGroup>().Any(u => Tac.Alive(u) && Xenonauts.GroundCombat.Utils.GroundCombatEntityExtensions.IsCombatantConscious(u) && (Tac.SideName(u) == "xenonauts" || u.HasOwner() && u.Owner().Value == Game.Player(w)))) left = Now;
                    else if (Now - left > 15) return nobody = true;
                    if (s != sign) { sign = s; moved = Now; }
                    return stuck = Now - moved > 120;
                }, timeout, Pilot);
                Time.timeScale = 1; TurnWatch.Report();
                if (_ok && nobody) Fail("none of ours is alive and conscious, the rounds run on by themselves, so the script ends here: `cmd hp soldier:* 3000` before the turn keeps a squad alive");
                if (_ok && stuck) Fail("the turn is stuck, nothing changed for 120s: " + sign);
                if (!_ok) yield break;
                L.Info("TEST", Game.MissionOver ? "mission over" : "turn " + Game.PlayerTurn + " after " + (Now - t).ToString("0") + "s");
                Crews.TurnEnds(Now - over, _speed);
                if (Game.MissionOver) yield break;
            }
        }

        /// <summary>move UNIT TILE [timeout]: orders the unit and waits until it stands. Passes when the order ran to its end, also when it stopped
        /// early or was refused; ask with arrived?, movecost?, moved?.</summary>
        private static IEnumerator Move(string[] a)
        {
            Tac.LastMove = null;   // arrived? and the others must not answer with the move before this one
            if (a.Length < 3) { Fail("move <unit> <tile> [timeout]"); yield break; }
            if (!Game.InTactical) { Fail("not in a mission"); yield break; }
            Entity u = null;
            yield return InWorld(w => { u = Tac.Unit(w, a[1]); Tac.OrderMove(w, u, Tac.Tile(w, a[2])); });
            if (!_ok) yield break;
            float t0 = Now, quiet = Now; string sign = null; Time.timeScale = _speed;
            yield return Until(() =>
            {
                World w = Game.World;
                if (Game.MissionOver || w == null) return true;
                string s = u.Address()?.value.ToString() + (u.HasTimeUnits() ? u.TimeUnits().Value : 0);
                if (s != sign || w.GetSystem<ActionSystem>().AllActs.Any(x => x.Z.Actor == u)) { sign = s; quiet = Now; }
                return Now - quiet > 0.7f;   // nothing running for the unit and nothing changed
            }, Num(a, 3, 60), Pilot);
            Time.timeScale = 1;
            if (_ok) yield return InWorld(w => Tac.EndMove(w));
        }

        /// <summary>fire UNIT TARGET ["mode"] [timeout]: the same order as a click, then waits until every bullet has landed.</summary>
        private static IEnumerator Fire(string rest, bool must)
        {
            Shots.Last = null;
            if (!Commands.Split("fire " + rest, out _, out string[] a) || a.Length < 2) { Fail("fire <unit> <target> [\"mode name\"] [timeout]"); yield break; }
            if (!Game.InTactical) { Fail("not in a mission"); yield break; }
            string mode = a.Length > 2 && !float.TryParse(a[2], NumberStyles.Float, CultureInfo.InvariantCulture, out _) ? a[2] : null;
            float timeout = Num(a, mode == null ? 2 : 3, 40);
            yield return InWorld(w => Shots.Order(w, Tac.Unit(w, a[0]), Tac.Unit(w, a[1]), mode));
            if (!_ok) yield break;
            var s = Shots.Last; float t0 = Now;
            if (s.Refused != null) yield return new WaitForSecondsRealtime(0.3f);   // the reason comes as an event of the next frame
            else
            {
                float busy = Now; Time.timeScale = _speed;
                yield return Until(() =>
                {
                    World w = Game.World;
                    if (Game.MissionOver || w == null) return true;
                    if (w.GetSystem<ActionSystem>().AllActs.Any(x => x.Z.Actor == s.Who)) { busy = Now; if (!s.AllEnded) return false; }
                    if (!s.Started) return Now - busy > 2;                                     // accepted, but the act gave up
                    return Now - busy > 0.3f && Now - s.EndedAt > (s.AllEnded ? 0.3f : 5);     // a bullet that never reports must not hang the step
                }, timeout, Pilot);
                Time.timeScale = 1;
                if (!_ok) yield break;
                if (!s.Started) s.Refused = "the shot was accepted but never started";
                else if (!s.AllEnded) L.Warn("TEST", "the shot did not report every bullet: " + s.Ended + " of " + s.Total + ", sequence ended " + s.Finished);
            }
            yield return InWorld(w => Shots.End());
            if (_ok && must && s.Refused != null) Fail(s.Refused);
        }

        /// <summary>win next: wins this mission and stops when the player can act in the next one of the chain.</summary>
        private static IEnumerator WinNext(float timeout)
        {
            if (!Game.InTactical) { Fail("not in a mission"); yield break; }
            World old = Game.World; float next = 0, home = 0; Hold.Set(false, "win next");
            yield return Until(() =>
            {
                World w = Game.World;
                if (w != null && w != old && TacticalReady() && !Game.MissionOver) return true;
                // the geoscape shows up for a moment between the two missions
                if (!StrategyFree()) home = Now; else if (home > 0 && Now - home > 20) throw new Exception("the chain ended on the geoscape, there was no next mission");
                return false;
            }, timeout, () =>
            {
                World w = Game.World;
                if (w == old && Game.IsTactical(w) && !Game.MissionOver && !Game.Transitioning && Now > next && TacticalReady()) { next = Now + 5f; Tac.Win(w); }
                Pilot();
            });
            if (_ok) L.Info("TEST", "next mission playable, map " + Game.World.Name);
        }

        private static IEnumerator Win(float timeout)
        {
            if (!Game.InTactical) { Fail("not in a mission"); yield break; }
            float next = 0; Hold.Set(false, "win");
            // objectives are checked at phase ends, so it can take a turn; repeat while we have control
            Time.timeScale = _speed;   // sixteen enemies die one after the other
            yield return Until(() => StrategyReady(), timeout, () =>
            {
                World w = Game.World;
                if (Game.IsTactical(w) && !Game.MissionOver && !Game.Transitioning && Now > next && TacticalReady()) { next = Now + 5f; Tac.Win(w); }
                Pilot();
            });
            Time.timeScale = 1;
            if (_ok) yield return Wait(new[] { "wait", "strategy" });
        }

        private static IEnumerator Save(string name)
        {
            string path = null;
            yield return InWorld(w =>
            {
                var before = new HashSet<string>(SaveGameSystem.GetSaveGameDescriptors().Select(d => d.path));
                var g = XenonautsConstants.SaveGameGroups.USER
                    .Suffix(new SaveGameGroup.StringInformationSegment(SaveGameGroup.InformationSegment.InformationType.Identity | SaveGameGroup.InformationSegment.InformationType.Tag, name))
                    .Suffix(new SaveGameGroup.GameScreensInformationSegment(SaveGameGroup.InformationSegment.InformationType.None, Game.Screen));
                var sys = w.GetSystem<SaveGameSystem>() ?? throw new Exception("no SaveGameSystem");
                var r = sys.ProcessSaveGameRequest(new SaveGameRequest(name, g, DateTime.Now));
                if (r.Failed) throw new UsageException("save failed: " + r);
                Tac.RememberNames(name);
                path = SaveGameSystem.GetSaveGameDescriptors().Select(d => d.path).FirstOrDefault(p => !before.Contains(p)) ?? SaveGameSystem.GetSaveGameDescriptors().First().path;
            });
            if (!_ok) yield break;
            if (name == BASE_SAVE) _basePath = path; else _saves[name] = path;
            L.Info("TEST", "saved '" + name + "' -> " + path);
        }

        /// <summary>No screen change under way and no finished mission about to go home.</summary>
        private static bool Settled() => !Game.Transitioning && !(Game.InTactical && (Game.MissionOver || Tac.Concluding(Game.World)));

        private static IEnumerator Load(string name)
        {
            FileDescriptor fd = null;
            string p = null;
            if (name == BASE_SAVE ? (p = _basePath) != null : _saves.TryGetValue(name, out p)) fd = SaveGameSystem.GetSaveGameDescriptors().FirstOrDefault(d => d.path == p);
            fd = fd ?? SaveGameSystem.GetSaveGameDescriptors().FirstOrDefault(d => Path.GetFileNameWithoutExtension(d.path).IndexOf(name, StringComparison.OrdinalIgnoreCase) >= 0);
            if (fd == null) { Fail("no save named " + name); yield break; }
            // the game refuses to load during a screen change, and then the other screen would look like the loaded one
            yield return Until(Settled, 240, Pilot);
            if (!_ok) { Fail("the game does not get ready to load: " + _why); yield break; }
            World old = Game.World;
            SaveGameSystem.LoadGame(fd);
            yield return new WaitForSecondsRealtime(1f);
            yield return Until(() => !Game.Transitioning && Game.World != null && Game.World != old && (StrategyReady() || TacticalReady()), 300, Pilot);
            if (_ok) Tac.RebindNames(name);
        }

        private static IEnumerator ToMenu()
        {
            yield return Until(Settled, 240, Pilot);
            if (!_ok) yield break;
            if (!Game.Main.ScreenManager.RequestMoveTo(GameScreens.MainMenu)) { Fail("screen manager refused"); yield break; }
            yield return new WaitForSecondsRealtime(1f);
            yield return Wait(new[] { "wait", "menu" });
            yield return new WaitForSecondsRealtime(0.5f);
        }
    }
}
