using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Systems;
using Artitas.Utils;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using Xenonauts.GroundCombat.Components;
using HarmonyLib;
using Strategy.Data;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Components.Supporters;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Data.Prerequisites;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;
using Xenonauts.Common.Systems;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Components.Groups;
using Common.Boards;
using Xenonauts.Common.GlobalVariables;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>The game makes one of every such class in the DLL, so this group needs no line in the files of the others.</summary>
    public sealed class HonestMod : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try
            {
                Honest.Register();
                void Patch(Type t, string name, string with) => patcher.Patch(AccessTools.Method(t, name) ?? throw new MissingMethodException(t.Name + "." + name), prefix: new HarmonyMethod(typeof(Honest), with));
                Patch(typeof(AutoTest), "Days", nameof(Honest.DaysPre));
                Patch(typeof(UiPilot), "CloseModal", nameof(Honest.ModalPre));
                Patch(typeof(Tac), "Win", nameof(Honest.WinPre));
                var go = new GameObject("XoHonest"); UnityEngine.Object.DontDestroyOnLoad(go); go.AddComponent<HonestClock>();
            }
            catch (Exception e) { L.Ex("BOOT honest", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    public sealed class HonestClock : MonoBehaviour { private void Update() { try { Honest.Frame(); } catch (Exception e) { Honest.Trouble("frame", e); } } }

    /// <summary>
    /// A player who does nothing a player cannot do. While `cmd honest on` holds, `days` plays the campaign: once per game hour the lab and the workshop get
    /// the next project the game offers (its own gate, its own queue, its own price), the dropship flies to every site it can, the fighters to every UFO
    /// that radar sees, fights in the air are resolved by the game's own button. Missions are won by command (`win`), but the two highest aliens
    /// that can be captured are stunned, not killed. Nothing is given, finished, hired or repaired, no defeat is removed.
    /// </summary>
    internal static class Honest
    {
        internal static bool On { get; private set; }
        private const string A = "HONEST";
        private static int _captivesWanted = 2; private static bool _ops = true;
        private static float _until = float.MaxValue, _reserve = 1000000f;
        private static World _world; private static DateTime _last; private static bool _pending; private static int _troubles;
        private static double _report, _idleFrom = -1, _idleMax; private static string _idleWhen = "";
        private static float _money;
        private static readonly Dictionary<string, double> _offered = new Dictionary<string, double>(), _done = new Dictionary<string, double>();
        private static readonly Dictionary<string, string> _stuck = new Dictionary<string, string>();
        private static readonly HashSet<string> _finds = new HashSet<string>(), _told = new HashSet<string>();
        private static readonly Dictionary<int, double> _sent = new Dictionary<int, double>();
        private static readonly Dictionary<string, (float Points, double Since)> _work = new Dictionary<string, (float, double)>();
        private static readonly List<Due> _dues = new List<Due>();
        private static bool _seeded;
        private sealed class Due { public double Day; public string Project, Kind, Result; public int N; public override string ToString() => "day " + Day.ToString("0") + " " + (Project ?? N + " " + Kind); }

        // what a player goes for first (the spine of docs/design/tech-tree.md); all others by price, the cheapest first
        private static readonly List<string> First = ("cleaner_2 alien_weapons_magnetic xo_salvage_protocol xo_division_tech abstract_waveform_analysis abstract_xenobiology xo_perimeter_study xo_field_webbing " +
            "xo_cleaner_arsenal armour_soldier_warden xo_autopsy_secton_warden xo_armour_jackal xo_int_cleaner_command building_alenium_generator weapon_lasers aircraft_aerial_warfare xo_flight_computers").Split(' ').ToList();

        internal static void Register()
        {
            Commands.Register("honest", "on|off [minutes=<n>] [reserve=<cash>] [ops=0] [captives=<n>] [freed=<people per abduction>] ops=0: the careless player, who never spends operation points and does not question the General. `days` plays the campaign by its own means; after so many minutes of this script further `days` are skipped", (w, a) =>
            {
                NeedStrategy(w); string s = Arg(a, 0); if (s != "on" && s != "off") throw new UsageException("honest on|off");
                foreach (string x in a.Skip(1))
                {
                    var kv = x.Split('='); float n = kv.Length == 2 && float.TryParse(kv[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float f) ? f : throw new UsageException("not name=number: " + x);
                    if (kv[0] == "minutes") _until = Time.realtimeSinceStartup + 60 * n; else if (kv[0] == "reserve") _reserve = n; else if (kv[0] == "ops") _ops = n > 0; else if (kv[0] == "captives") _captivesWanted = (int)n; else if (kv[0] == "freed") _freed = (int)n; else throw new UsageException("minutes= reserve= ops= captives= freed=");
                }
                On = s == "on"; L.Info(A, On ? "on, day " + Day(w).ToString("0.0") + ", difficulty " + Difficulty(w) + ", money " + Cash(Money(w)) : "off");
                if (On && Day(w) < 1) GiveBackDefeat(w);
                if (On) { var over = w.GetSystem<StrategyGameOverSystem>().GetGameOvers().Select(e => StrategyTools.VarName(e)).ToList(); L.Info(A, over.Count + " ways to end the campaign: " + string.Join(", ", over)); Tick(w); }
            });
            Commands.Register("honest.start", "<research/file> the free lab takes it up: the game must offer it and take it into the normal queue. Done already = only a line in the log", (w, a) =>
            {
                NeedStrategy(w); Entity p = FindProject(w, Arg(a, 0)); string s = State(p); if (s == "done") { L.Info(A, a[0] + " was done before"); return; }
                if (s == "locked") throw new UsageException(a[0] + " is locked, missing: " + Missing(p, Prerequisite.Types.Unlocks));
                Entity q = Queues(w, "research").FirstOrDefault() ?? throw new UsageException("no research queue");
                if (q.ProjectQueue().Count > 0) throw new UsageException("the lab still works on " + (q.ProjectQueue().ActiveProjectTask() is Entity t && t != null ? Name((Entity)t.Project()) : "something"));
                if (!Enqueue(q, p, Day(w))) throw new UsageException(a[0] + " " + _stuck[Name(p)]);
                L.Info(A, "the lab starts " + a[0]);
            });
            Commands.Register("honest.report", "[full] money, research offered, done, locked and why, things built; full = every locked project", (w, a) => { NeedStrategy(w); Look(w); Report(w, a.Length > 0 && a[0] == "full"); });
            Commands.Register("honest.due", "<day> <research/file ...> each must be offered (or done) by that day; asked with honest.due?", (w, a) =>
            {
                foreach (string p in a.Skip(1)) { FindProject(w, p); _dues.Add(new Due { Day = Num(a, 0), Project = p }); }
            });
            Commands.Register("honest.least", "<day> offered|finished <n> at least so many of our projects offered so far, or research with lab time finished, by that day; asked with honest.due?", (w, a) =>
            {
                string k = Arg(a, 1); if (k != "offered" && k != "finished") throw new UsageException("offered|finished");
                _dues.Add(new Due { Day = Num(a, 0), Kind = k, N = (int)Num(a, 2) });
            });
            RegisterCheck("honest.due?", "none of the dates of honest.due and honest.least was missed; a date that did not come yet is a warning, not a pass in silence", (w, a) =>
            {
                NeedStrategy(w); Judge(w);
                foreach (var d in _dues) if (d.Result == null) L.Warn(A, "NOT REACHED, says nothing: " + d); else L.Info(A, d + ": " + d.Result);
                var bad = _dues.Where(d => d.Result != null && !d.Result.StartsWith("held")).ToList();
                if (bad.Count > 0) Commands.Reason = string.Join("; ", bad.Select(d => d + " " + d.Result)); return bad.Count == 0 && _dues.Count > 0;
            });
            RegisterCheck("honest.idle?", "<op> <days> the longest time the lab stood still because the game offered no research", (w, a) => { Commands.Reason = _idleWhen; return Compare((float)_idleMax, a, 0); });
            RegisterCheck("honest.stuck?", "<op> <n> projects the game offered and then refused, or that stood still in the queue for two days", (w, a) =>
            {
                Commands.Reason = string.Join("; ", _stuck.Select(k => k.Key + ": " + k.Value)); return Compare(_stuck.Count, a, 0);
            });
            RegisterCheck("honest.lacks?", "<engineering/file> nothing | <regex> what the first base still lacks to start this offered project, as honest.stuck? sees it: a free hangar, money .., item ..", (w, a) =>
            {
                NeedStrategy(w); Entity p = FindProject(w, Arg(a, 0)); if (State(p) != "open") { Commands.Reason = a[0] + " is " + State(p); return false; }
                Entity q = Queues(w, "engineering").FirstOrDefault() ?? throw new UsageException("no workshop queue");
                string no = CanPay(q, p, out var why) ? "nothing" : string.Join(", ", why.Select(Say)); Commands.Reason = a[0] + " lacks " + no; L.Info(A, Commands.Reason);
                string want = string.Join(" ", a.Skip(1)); if (want == "") throw new UsageException("nothing | <regex>");
                return want == "nothing" ? no == "nothing" : no != "nothing" && System.Text.RegularExpressions.Regex.IsMatch(no, want);
            });
            Commands.Register("honest.block", "<engineering/file> TEST OF THE TEST: one more condition of the price that never holds, asked of every building like the free hangar; honest.stuck? must report it", (w, a) =>
            {
                NeedStrategy(w); Entity p = FindProject(w, Arg(a, 0)); const Prerequisite.Types COST = Prerequisite.Types.Cost;
                var old = p.Prerequisites().OfType<CustomMessagePrerequisite>().Select(m => m.Prerequisite).OfType<ADelegatePrerequisite>().FirstOrDefault(d => d.prerequisites.OfType<AManyDelegatePrerequisite>().Any()) ?? throw new UsageException(a[0] + " asks for no hangar");
                var hangar = old.prerequisites.OfType<AManyDelegatePrerequisite>().First();
                var never = new AManyDelegatePrerequisite(hangar.selector, hangar.Operator, hangar.Number, new BlockPrerequisite { Variant = COST }) { Variant = COST };
                var all = p.Prerequisites().Copy(); all.Add(new ADelegatePrerequisite(old.selector, new IPrerequisite[] { never }) { Variant = COST }); p.Add(all);
                L.Info(A, a[0] + " can never be started now");
            });
            RegisterCheck("honest.built?", "<op> <n> workshop projects finished in this campaign, repeated ones counted each time", (w, a) => { NeedStrategy(w); return Compare(Built(w).Sum(b => b.Value), a, 0); });
            RegisterCheck("honest.doomsday?", "<op> <n> the doomsday counter now; 100 ends the campaign", (w, a) => { NeedStrategy(w); Commands.Reason = Ledger(); return Compare(Doom(w), a, 0); });
            Commands.Register("honest.calm", "<day> <n> on that day the doomsday counter may not be higher; asked with honest.due?", (w, a) => _dues.Add(new Due { Day = Num(a, 0), Kind = "doomsday", N = (int)Num(a, 1) }));
            RegisterCheck("honest.full?", "<op> <days> the longest time the stores of the first base held more than they can and the workshop stood still for it", (w, a) => { Commands.Reason = _overWhen; return Compare((float)_overMax, a, 0); });
            RegisterCheck("honest.lost?", "<op> <n> missions of this script that were not won", (w, a) => Compare(Results.Missions - Results.Won, a, 0));
            RegisterCheck("honest.day?", "<op> <n> days since 1 January", (w, a) => { NeedStrategy(w); return Compare((float)Day(w), a, 0); });
            RegisterCheck("honest.difficulty?", "<regex> file name of the campaign's difficulty", (w, a) => { NeedStrategy(w); string d = Difficulty(w); Commands.Reason = d; return Rx(Arg(a, 0)).IsMatch(d); });
            RegisterCheck("honest.lab?", "the lab works on a project from the normal queue and has made progress", (w, a) =>
            {
                NeedStrategy(w); Entity t = Queues(w, "research").Select(q => q.ProjectQueue().ActiveProjectTask()).FirstOrDefault(x => x != null); Commands.Reason = t == null ? "the queue is empty" : Name((Entity)t.Project()) + " at " + t.ProgressPoints().Value;
                return t != null && t.ProgressPoints().Value > 0;
            });
            Commands.Register("@reset honest", "", (w, a) => Reset());
        }

        /// <summary>`new` of the harness leaves out the defeat for a missed first mission; this campaign flies there, so the rule belongs back.</summary>
        private static void GiveBackDefeat(World w)
        {
            var sys = w.GetSystem<StrategyGameOverSystem>(); if (sys.GetGameOvers().Any(e => StrategyTools.VarName(e).Contains("atlas_reclaim"))) return;
            var t = XenonautsConstants.GAME_OVERS.Cast<IReference<Template>>().FirstOrDefault(r => (StrategyTools.RelPath(r) ?? r.ToString()).Contains("atlas_reclaim"));
            if (t == null) { L.Warn(A, "the defeat of the first mission was not found, the campaign runs without it"); return; }
            t.Get().Create(w); L.Info(A, "the defeat for a missed first mission is back");
        }

        private static void Reset()
        {
            On = false; _freed = 0; _ops = true; _captivesWanted = 2; _doom = -1; _overFrom = -1; _overMax = 0; _overWhen = ""; _sold = 0; _doomParts.Clear(); _ufos.Clear(); _until = float.MaxValue; _reserve = 1000000f; _world = null; _pending = false; _troubles = 0; _report = 0; _idleFrom = -1; _idleMax = 0; _idleWhen = ""; _seeded = false; _money = 0; _winWorld = null; _tailed = -9; _airWon = 0; _airText = null;
            _offered.Clear(); _done.Clear(); _stuck.Clear(); _finds.Clear(); _told.Clear(); _sent.Clear(); _work.Clear(); _dues.Clear();
        }

        // ---- the hour hand
        internal static void Trouble(string where, Exception e)
        {
            if (_troubles++ < 5) L.Ex(A + " " + where, e);
            if (_troubles == 5) { On = false; L.Fail(A, "five errors, the campaign is not played any further"); }
        }
        internal static void Frame()
        {
            if (!On || _pending || Clock.Stopped || Game.Transitioning || Game.Screen != GameScreens.Strategy || !Game.StrategyEntered) return;
            World w = Game.World; if (!Game.IsStrategy(w) || UiPilot.InModal(w) || UiPilot.DialogOpen(w) || UiPilot.StoryOpen(w)) return;
            DateTime now = Game.Now(w); if (w == _world && (now - _last).TotalHours < 1) return;
            _world = w; _last = now; _pending = true;
            w.QueueTask(delegate { try { if (w == Game.World && On) Tick(w); } catch (Exception e) { Trouble("hour", e); } finally { _pending = false; } });
        }

        private static void Tick(World w)
        {
            double day = Day(w);
            Doomsday(w, day); Look(w); Judge(w); Part("operations", () => Operations(w, day));
            Part("lab", () => Lab(w, day)); Part("stores", () => Stores(w, day)); Part("workshop", () => Shop(w, day)); Part("sites", () => Sites(w, day)); Part("air", () => Air(w, day));
            if (day >= _report) { if (_report > 0) Report(w, false); _report = 10 * (Math.Floor(day / 10) + 1); }
        }
        private static void Part(string what, Action a) { try { a(); } catch (Exception e) { Trouble(what, e); } }

        /// <summary>What is new since the hour before: offered, done, found.</summary>
        private static void Look(World w)
        {
            double day = Day(w); var log = new List<string>();
            foreach (var p in All(w))
            {
                string n = Name(p), s = State(p); if (!n.StartsWith("research/") && !n.StartsWith("engineering/")) continue;
                if (s != "locked" && !_offered.ContainsKey(n)) { _offered[n] = day; if (_seeded && s == "open") log.Add("offered " + n); }
                if (s == "done" && !_done.ContainsKey(n)) { _done[n] = day; if (_seeded) log.Add("done " + n); }
            }
            foreach (string i in Stock(w)) if (_finds.Add(i) && _seeded) log.Add("found " + i);
            _seeded = true;
            for (int i = 0; i < log.Count; i += 12) L.Info(A, "day " + day.ToString("0.0") + ": " + string.Join(", ", log.Skip(i).Take(12)));
        }

        private static void Judge(World w)
        {
            double day = Day(w);
            foreach (var d in _dues.Where(x => x.Result == null).ToList())
            {
                int n = 0; bool ok;
                if (d.Kind == "doomsday")
                {
                    if (day < d.Day) continue;
                    float x = Doom(w); d.Result = (x <= d.N ? "held" : "MISSED") + " on day " + day.ToString("0.0") + " (counter " + x + ")"; L.Info(A, d + ": " + d.Result + ", " + Ledger()); continue;
                }
                if (d.Project != null) ok = State(FindProject(w, d.Project)) != "locked";
                else
                {
                    n = d.Kind == "offered" ? All(w).Count(p => Name(p).StartsWith("research/xo_") && State(p) != "locked") : All(w).Count(p => Name(p).StartsWith("research/") && State(p) == "done" && p.ProgressPoints().Maximum > 1);
                    ok = n >= d.N;
                }
                string seen = d.Project == null ? n + " " + d.Kind : ok ? "offered" : "still locked, missing: " + Missing(FindProject(w, d.Project), Prerequisite.Types.Unlocks);
                if (ok) d.Result = "held on day " + day.ToString("0.0") + " (" + seen + ")"; else if (day >= d.Day) { d.Result = "MISSED on day " + day.ToString("0.0") + " (" + seen + ")"; L.Warn(A, d + " " + d.Result); }
            }
        }

        // ---- lab and workshop: the game's own gate, price and queue
        private static IEnumerable<Entity> Queues(World w, string kind)
        {
            Entity site = Game.FirstBase(w); Entity any = All(w).First(p => Name(p).StartsWith(kind + "/"));
            return new[] { site, Game.Player(w) }.Where(e => e != null && e.HasProjectQueues()).SelectMany(e => e.ProjectQueues()).Where(q => q.ProjectType().Is(any.ProjectType()));
        }
        private static List<Entity> Offered(World w, string kind) => All(w).Where(p => Name(p).StartsWith(kind + "/") && State(p) == "open" && !p.ProjectMeta().Has(ProjectMetaComponent.Type.Automatic)).ToList();
        private static bool Running(Entity p) => p.HasProjectTasks() && p.ProjectTasks().Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.InProgress) || t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Setup));

        private static void Lab(World w, double day)
        {
            Entity q = Queues(w, "research").FirstOrDefault() ?? throw new Exception("no research queue");
            Progress(q, day); if (q.ProjectQueue().Count > 0) { Idle(day, false); return; }
            var open = Offered(w, "research").Where(p => !Running(p)).OrderBy(p => { string n = Name(p).Substring(9); int i = First.IndexOf(n); return _ops && n == "interrogation_commander" ? -1 : i < 0 ? 999 : i; }).ThenBy(p => p.ProgressPoints().Maximum).ToList();
            Idle(day, open.Count == 0);
            foreach (var p in open) if (Enqueue(q, p, day)) { L.Info(A, "day " + day.ToString("0.0") + ": the lab starts " + Name(p) + " (" + p.ProgressPoints().Maximum + " points), " + open.Count + " were offered"); break; }
        }
        private static void Idle(double day, bool idle)
        {
            if (!idle) { _idleFrom = -1; return; }
            if (_idleFrom < 0) { _idleFrom = day; L.Info(A, "day " + day.ToString("0.0") + ": the lab stands still, nothing is offered"); }
            if (day - _idleFrom > _idleMax) { _idleMax = day - _idleFrom; _idleWhen = "day " + _idleFrom.ToString("0.0") + " to " + day.ToString("0.0"); }
        }
        /// <summary>The active task of a queue must move; two days without a point are a fault.</summary>
        private static void Progress(Entity q, double day)
        {
            Entity t = q.ProjectQueue().ActiveProjectTask(); if (t == null) return;
            string n = Name((Entity)t.Project()) + "#" + t.ID; float x = t.ProgressPoints().Value + 1e6f * t.Quantity().Value;
            if (!_work.TryGetValue(n, out var old) || x != old.Points) { _work[n] = (x, day); return; }
            if (day - old.Since > 2 && !_stuck.ContainsKey(n)) Stuck(n, "in the queue, but no progress from day " + old.Since.ToString("0.0") + " to " + day.ToString("0.0"));
        }
        private static void Stuck(string n, string why) { if (_stuck.ContainsKey(n)) return; _stuck[n] = why; L.Warn(A, "STUCK " + n + ": " + why); }

        private static bool Enqueue(Entity q, Entity p, double day)
        {
            var can = q.ProjectQueue().CanEnqueueProjectSlow(q, p);
            if (can.Failed || !q.ProjectQueue().CanEnqueueProjectFast(q, p)) { Stuck(Name(p), "offered, but cannot be started: " + can); return false; }
            Entity t = q.ProjectQueue().EnqueueProject(q, p);
            // some projects fill the queue with as many as the money allows; a player turns that down to one
            var sys = q.World.GetSystem<ProjectSystem>(); for (int i = 0; i < 200 && sys.CanDecreaseProjectTaskQuantity(t); i++) t.DeltaQuantityMaximum(-1f);
            return true;
        }

        private static void Shop(World w, double day)
        {
            Entity q = Queues(w, "engineering").FirstOrDefault() ?? throw new Exception("no workshop queue");
            Progress(q, day); if (q.ProjectQueue().Count >= Math.Min(2, (int)q.ProjectQueueCapacity())) return;
            var built = Built(w); float money = Money(w);
            int Had(Entity p) => built.TryGetValue(Name(p), out int n) ? n : 0;
            var open = Offered(w, "engineering").Where(p => !Running(p) && Had(p) < (Name(p).StartsWith("engineering/xo_") ? 2 : 1)).ToList();
            foreach (var p in open)   // offered, everything the player can bring is there, and the game still says no
                if (!CanPay(q, p, out var why))
                {
                    if (why.All(Buyable)) { if (why.Any(x => x is HasEmptyHangarPrerequisite)) Once("hangar " + Name(p), "day " + day.ToString("0.0") + ": " + Name(p) + " waits for " + string.Join(", ", why.Select(Say))); continue; }
                    string no = "offered, but cannot be started: " + string.Join(", ", why.Select(Say));
                    if (Name(p).StartsWith("engineering/xo_")) Stuck(Name(p), no); else Once("shop " + Name(p), Name(p) + " (vanilla) " + no);
                }
            var next = open.Where(p => money - Price(p) >= _reserve && CanPay(q, p, out _)).OrderBy(Had).ThenBy(p => Name(p).StartsWith("engineering/xo_") ? 0 : 1).ThenBy(Price).FirstOrDefault();
            if (next != null && Enqueue(q, next, day)) L.Info(A, "day " + day.ToString("0.0") + ": the workshop starts " + Name(next) + " for " + Cash(Price(next)) + ", money " + Cash(money));
        }
        private static bool Buyable(IPrerequisite x) => x is CashPrerequisite || x is AbstractItemsPrerequisite || x is HasEmptyHangarPrerequisite || x is ProjectPrerequisite;

        /// <summary>The conditions of the price that do not hold, asked for the base of this queue as the workshop does.</summary>
        private static bool CanPay(Entity q, Entity p, out List<IPrerequisite> why)
        {
            why = new List<IPrerequisite>(); Entity owner = q.ProjectQueueOwner(); var all = p.Prerequisites();
            Xenonauts.Strategy.Data.EntitySelectors.MyOneSelector.Set<Xenonauts.Strategy.Data.EntitySelectors.MyGeoBaseSelector>(all, owner);
            try { if (all.ApplyFast(Prerequisite.Types.Cost, p)) return true; foreach (var x in all.Where(x => (x.Variant & Prerequisite.Types.Cost) != 0)) Leaves(x, p, why); return false; }
            finally { Xenonauts.Strategy.Data.EntitySelectors.MyOneSelector.Set<Xenonauts.Strategy.Data.EntitySelectors.MyGeoBaseSelector>(all, null); }
        }
        private static void Leaves(IPrerequisite x, Entity on, List<IPrerequisite> bad)
        {
            if (Holds(x, on)) return;
            if (x is LogicPrerequisite l) { foreach (var c in l.Children) Leaves(c, on, bad); if (l.Operator != LogicPrerequisite.Operators.All && l.Operator != LogicPrerequisite.Operators.Any) bad.Add(x); }
            else if (x is ADelegatePrerequisite d) { Entity to = d.selector.Apply(on); foreach (var c in d.prerequisites) Leaves(c, to, bad); }
            else if (x is CustomMessagePrerequisite m) { int n = bad.Count; Leaves(m.Prerequisite, on, bad); if (bad.Count == n) bad.Add(x); }
            else if (x is AManyDelegatePrerequisite many) bad.Add(FreeHangar(many) ? many.prerequisite : x);   // asked of every building of the base
            else bad.Add(x);
        }
        /// <summary>One free hangar: every aircraft project of the plain game asks for it too, and a player builds a hangar or sells an aircraft. Two or more, or anything else asked of many, stays a reason to report.</summary>
        private static bool FreeHangar(AManyDelegatePrerequisite m) => m.prerequisite is HasEmptyHangarPrerequisite && m.Operator == LogicPrerequisite.Operators.AtLeast && m.Number <= 1;
        private static bool Holds(IPrerequisite x, Entity on) { try { return x.ApplyFast(on); } catch { return false; } }
        private static float Price(Entity p) => p.Prerequisites().Where(x => (x.Variant & Prerequisite.Types.Cost) != 0).Sum(Price);
        private static float Price(IPrerequisite x) => x is CashPrerequisite c ? c.Value : x is ADelegatePrerequisite d ? d.prerequisites.Sum(Price) : x is LogicPrerequisite l && l.Operator == LogicPrerequisite.Operators.All ? l.Children.Sum(Price) : x is CustomMessagePrerequisite m ? Price(m.Prerequisite) : 0;

        // ---- why a project is locked
        private static string Missing(Entity p, Prerequisite.Types kind)
        {
            var l = p.Prerequisites().Where(x => (x.Variant & kind) != 0).Select(x => Why(x, p)).Where(s => s != null).ToList(); return l.Count == 0 ? "nothing (opens with the next hour)" : string.Join(" + ", l);
        }
        private static int Gates(Entity p) => p.Prerequisites().Count(x => (x.Variant & Prerequisite.Types.Unlocks) != 0 && !Holds(x, p));
        private static string Why(IPrerequisite x, Entity on)
        {
            if (Holds(x, on)) return null;
            if (x is LogicPrerequisite l) return Why(l.Children, l.Operator, on);
            if (x is ADelegatePrerequisite d) return Why(d.prerequisites, d.Operator, d.selector.Apply(on));
            return Say(x);
        }
        private static string Why(List<IPrerequisite> kids, LogicPrerequisite.Operators op, Entity on)
        {
            if (op == LogicPrerequisite.Operators.None) return "hidden by " + string.Join(", ", kids.Where(k => Holds(k, on)).Select(Say));
            var l = kids.Select(k => Why(k, on)).Where(s => s != null).ToList(); if (l.Count == 1) return l[0];
            return op == LogicPrerequisite.Operators.Any ? "(" + string.Join(" or ", l) + ")" : string.Join(" + ", l);
        }
        private static string Say(IPrerequisite x) => x is ProjectPrerequisite p ? "project " + StrategyTools.Stem(p.Project) : x is AbstractItemsPrerequisite i ? "item " + (i.Quantity > 1 ? i.Quantity + " " : "") + StrategyTools.Stem(i.Item)
            : x is CashPrerequisite c ? "money " + Cash(c.Value) : x is BlockPrerequisite ? "BLOCKED for good" : x is GeoscapeDateTimeRangePrerequisite ? "a date" : x is HasEmptyHangarPrerequisite ? "a free hangar"
            : x is AManyDelegatePrerequisite m ? m.Operator + " " + m.Number + " of many: " + Say(m.prerequisite) : x.GetType().Name.Replace("Prerequisite", "");

        // ---- the stores: a player sells what nothing needs any more and builds a storeroom in time
        private const float FULL = 0.85f;
        private static double _overFrom = -1, _overMax; private static string _overWhen = ""; private static int _sold;
        private static float Used(Entity site) => BaseStoresSystem.GetUsedCapacity(site);
        private static float Room(Entity site) => BaseStoresSystem.GetMaximumCapacity(site);
        private static List<Entity> Goods(Entity site) => site.GetInventoryOfSlot(MainBaseSlots.Stores()).Where(i => i.HasQuantity() && i.HasWeight() && !float.IsInfinity(i.Quantity().Value) && !float.IsInfinity(i.Weight().Value) && i.Quantity().Value >= 1 && i.HasTemplateReference()).ToList();
        private static string Stem(Entity i) => StrategyTools.Stem(i.TemplateReference().value) ?? "?";
        private static string StoresText(Entity site)
        {
            float used = Used(site), room = Room(site);
            return "stores " + used.ToString("0.0") + " of " + room.ToString("0.0") + " (" + (room > 0 ? 100 * used / room : 0).ToString("0") + "%), most room: " + string.Join(", ", Goods(site).GroupBy(Stem).Select(g => new { g.Key, N = g.Sum(i => i.Quantity().Value), S = g.Sum(i => i.Quantity().Value * i.Weight().Value) }).Where(g => g.S > 0).OrderByDescending(g => g.S).Take(8).Select(g => g.N + " " + g.Key + " " + g.S.ToString("0.#")));
        }
        private static void Needs(IPrerequisite x, Dictionary<string, int> need)
        {
            if (x is AbstractItemsPrerequisite i) { string s = i.Item == null ? null : StrategyTools.Stem(i.Item); if (s != null) need[s] = Math.Max(need.TryGetValue(s, out int n) ? n : 0, i.Quantity); }
            else if (x is LogicPrerequisite l) { if (l.Operator != LogicPrerequisite.Operators.None) foreach (var c in l.Children) Needs(c, need); }
            else if (x is ADelegatePrerequisite d) foreach (var c in d.prerequisites) Needs(c, need);
            else if (x is CustomMessagePrerequisite m) Needs(m.Prerequisite, need);
            else if (x is AManyDelegatePrerequisite many) Needs(many.prerequisite, need);
        }
        /// <summary>What stays: enough for every project that is offered, all together, and for the dearest one that is still locked. Serums and weapons of ours are projects too.</summary>
        private static Dictionary<string, int> Keep(World w)
        {
            var open = new Dictionary<string, int>(); var locked = new Dictionary<string, int>();
            foreach (var p in All(w))
            {
                string s = State(p); if (s == "done" || !p.HasPrerequisites()) continue; var need = new Dictionary<string, int>(); foreach (var x in p.Prerequisites()) Needs(x, need);
                foreach (var n in need) if (s == "open") open[n.Key] = (open.TryGetValue(n.Key, out int o) ? o : 0) + n.Value; else locked[n.Key] = Math.Max(locked.TryGetValue(n.Key, out int m) ? m : 0, n.Value);
            }
            foreach (var n in locked) open[n.Key] = Math.Max(open.TryGetValue(n.Key, out int o) ? o : 0, n.Value);
            return open;
        }
        private static void Stores(World w, double day)
        {
            Entity site = Game.FirstBase(w); if (site == null) return; float room = Room(site), used = Used(site); if (room <= 0) return;
            if (used > room * FULL)
            {
                var keep = Keep(w); float before = used, cash = Money(w); var sold = new List<string>();
                Sell(w, site, keep, s => !s.StartsWith("captured_"), sold); if (Used(site) > room * FULL) Sell(w, site, keep, s => s.StartsWith("captured_"), sold);
                used = Used(site); if (sold.Count > 0) { _sold++; L.Info(A, "day " + day.ToString("0.0") + ": stores " + before.ToString("0.0") + " of " + room.ToString("0.0") + ", sold " + string.Join(", ", sold) + " for " + Cash(Money(w) - cash) + ", now " + used.ToString("0.0")); }
                if (used > room * FULL) Once("full " + (int)day, "day " + day.ToString("0.0") + ": nothing more to sell, " + StoresText(site));
                Part("storeroom", () => Storeroom(w, site, day));
            }
            if (used <= room) { _overFrom = -1; return; }
            if (_overFrom < 0) _overFrom = day; if (day - _overFrom > _overMax) { _overMax = day - _overFrom; _overWhen = "day " + _overFrom.ToString("0.0") + " to " + day.ToString("0.0") + ", " + StoresText(site); }
        }
        /// <summary>Corpses, alien and Cleaner guns and ammunition and what the game itself calls junk, by the call behind the sell button.</summary>
        private static void Sell(World w, Entity site, Dictionary<string, int> keep, Func<string, bool> which, List<string> sold)
        {
            var sys = w.GetSystem<TradingSystem>(); Entity shop = sys.GetMainShop();
            foreach (var g in Goods(site).Where(i => i.Weight().Value > 0 && i.HasStrategyItemMeta()).GroupBy(Stem).ToList())
            {
                var meta = g.First().StrategyItemMeta(); string s = g.Key, path = Gear.PathOf(g.First()) ?? "";
                if (!meta.Has(StrategyItemMetaComponent.Type.Sellable) || meta.Has(StrategyItemMetaComponent.Type.ExcludeFromBaseStoresSell) || !which(s)) continue;
                if (!meta.Has(StrategyItemMetaComponent.Type.Junk) && !path.Contains("item/corpse/") && !((path.Contains("item/weapon/") || path.Contains("item/ammo/")) && (s.StartsWith("alien_") || s.EndsWith("_local")))) continue;
                int left = (int)g.Sum(i => i.Quantity().Value) - (keep.TryGetValue(s, out int k) ? k : 0); if (left <= 0) continue; sold.Add(left + " " + s + (k > 0 ? " (" + k + " kept)" : ""));
                foreach (var i in g.ToList()) { int n = Math.Min(left, (int)i.Quantity().Value); if (n <= 0) break; sys.Sell(Game.Player(w), site, MainBaseSlots.Stores(), shop, i.TemplateReference().value, n, i); left -= n; }
            }
        }
        /// <summary>As the build screen does it: price paid, normal building time. Only the three questions about the grid are asked here, the game asks them of its open screen.</summary>
        private static void Storeroom(World w, Entity site, double day)
        {
            if (site.Buildings().Any(b => Stem(b) == "storeroom" && b.IsInBuildingStateMachine(BuildingStateMachineComponent.States.Constructing))) return;
            var t = AssetReference.Asset<Template>("construction/building/storeroom", GameScreens.Strategy).Get(); var sys = w.GetSystem<BuildingsManagementSystem>(); var grid = site.BuildingGrid().value;
            const float PRICE = 200000; float cash = Money(w); if (cash - PRICE < _reserve) { Once("storeroom money", "day " + day.ToString("0.0") + ": no money for a storeroom, " + Cash(cash)); return; }
            bool Taken(int x, int y) => (grid.GetCell(new Vector3(x, y, 0))?.Count ?? 0) > 0;
            for (int x = 0; x < grid.Width; x++) for (int y = 0; y < grid.Depth; y++)
            {
                if (grid.GetCell(new Vector3(x, y, 0)) == null || Taken(x, y) || !(x > 0 && Taken(x - 1, y) || x + 1 < grid.Width && Taken(x + 1, y) || y > 0 && Taken(x, y - 1) || y + 1 < grid.Depth && Taken(x, y + 1))) continue;
                var way = new OrientationComponent { value = OrientationComponent.Orientation.Horizontal }; var at = new Vector3(x, y, 0);
                Entity b = t.Create(w).AddBuildingGrid(site.BuildingGrid()).AddOrientation(way).AddPosition(at).AddRotation(way.ToRotation());
                var can = sys.CanUnlockStateSlow(site, b, BuildingStateMachineComponent.States.Constructing); if (can.Failed) { b.Delete(); Once("storeroom locked", "the game offers no storeroom: " + can); return; }
                sys.ConstructBuilding(site, b, at, way.ToRotation(), false);
                bool runs = b.IsInBuildingStateMachine(BuildingStateMachineComponent.States.Constructing); L.Info(A, "day " + day.ToString("0.0") + ": storeroom " + (runs ? "under construction" : "NOT under construction") + " at " + x + "," + y + ", paid " + Cash(cash - Money(w)) + ", " + sys.CalculateTimeToComplete(b).TotalDays.ToString("0.0") + " days");
                if (!runs || Math.Abs(cash - Money(w) - PRICE) > 1) L.Warn(A, "the storeroom was not built like the build screen does it, trust nothing about stores after this"); return;
            }
            Once("storeroom place", "day " + day.ToString("0.0") + ": no free cell for a storeroom");
        }

        // ---- the doomsday counter and what a player does about it
        private static float _doom = -1; private static double _doomDay; private static int _doomMissions, _doomShot;
        private static readonly Dictionary<string, float> _doomParts = new Dictionary<string, float>();
        private static float Doom(World w) => w.GetSystem<GlobalVariableSystem>().Get<DoomsdayCounter>(XenonautsConstants.GlobalVariables.DOOMSDAY_COUNTER);
        private static float Rate(World w) => w.GetSystem<DoomsdayCounterSystem>().CalculateDoomsdayCounterDailyModifier();
        private static List<Entity> Supporters(World w) => (AccessTools.Field(typeof(RegionalSupportersSystem), "_regionalSupporters").GetValue(w.GetSystem<RegionalSupportersSystem>()) as IEnumerable<Entity>).ToList();
        private static string Ledger() => "doomsday counter: " + string.Join(", ", _doomParts.Select(p => p.Key + " " + (p.Value > 0 ? "+" : "") + p.Value));
        private static void Doomsday(World w, double day)
        {
            float now = Doom(w);
            if (_doom < 0) { _doomParts["at the start of this script"] = now; L.Info(A, "day " + day.ToString("0.0") + ": doomsday counter " + now + ", " + Rate(w) + " a day, operation points " + Game.Player(w).OperationPoints().Value); }
            else if (now != _doom)
            {
                void Add(string k, float x) { if (x != 0) _doomParts[k] = (_doomParts.TryGetValue(k, out float o) ? o : 0) + x; }
                int nights = (int)(Math.Floor(day) - Math.Floor(_doomDay)); float rate = Rate(w), rest = now - _doom - nights * rate; int spies = Supporters(w).Count(s => s.IsInSupporterStateMachine(SupporterState.Alien));
                Add("by itself", nights * (rate - 0.5f * spies)); Add("infiltrators", nights * 0.5f * spies);
                string why = Results.Missions != _doomMissions ? "ground missions" : _ufos.Values.Count(u => u.Gone == "shot down") != _doomShot ? "UFOs shot down" : "other (probes in the air, questioning, sites not visited)";
                Add(why, rest); if (rest != 0 || nights > 0 && (int)Math.Floor(day) % 5 == 0) L.Info(A, "day " + day.ToString("0.0") + ": doomsday counter " + _doom + " -> " + now + (rest != 0 ? ", " + (rest > 0 ? "+" : "") + rest + " " + why : "") + ", " + rate + " a day, " + spies + " infiltrator(s), operation points " + Game.Player(w).OperationPoints().Value);
            }
            _doom = now; _doomDay = day; _doomMissions = Results.Missions; _doomShot = _ufos.Values.Count(u => u.Gone == "shot down");
        }
        /// <summary>The buttons of the region window: first every infiltrator the points pay for, and only when none is left a supporter of our own.</summary>
        private static void Operations(World w, double day)
        {
            if (!_ops) return;
            var sys = w.GetSystem<RegionalSupportersSystem>(); var all = Supporters(w); bool spies = all.Any(s => s.IsInSupporterStateMachine(SupporterState.Alien));
            foreach (var s in all.Where(s => s.IsInSupporterStateMachine(SupporterState.Alien)))
                if (sys.CanEliminateSupporterFast(s, Prerequisite.Types.All)) { float had = Game.Player(w).OperationPoints().Value; sys.EliminateSupporter(s); L.Info(A, "day " + day.ToString("0.0") + ": infiltrator removed (" + s.Name().value + "), operation points " + had + " -> " + Game.Player(w).OperationPoints().Value + ", counter " + Doom(w) + ", " + Rate(w) + " a day"); return; }
            if (spies || day < 12) return;
            foreach (var s in all) if (sys.CanRecruitSupporterFast(s, Prerequisite.Types.All)) { sys.RecruitSupporter(s); L.Info(A, "day " + day.ToString("0.0") + ": supporter recruited (" + s.Name().value + ")"); return; }
        }

        private sealed class Ufo { public string Name; public double From, Seen = -1; public int Sent; public string Gone, Why = "never seen by our radar"; }
        private static readonly Dictionary<int, Ufo> _ufos = new Dictionary<int, Ufo>();
        /// <summary>Every UFO of the timeline, also those the player never sees.</summary>
        private static void CountUfos(World w, double day)
        {
            var now = new HashSet<int>();
            foreach (var u in w.GetSystem<AlienSquadronSystem>().GetSquadrons().ToList())
            {
                now.Add(u.ID); if (!_ufos.TryGetValue(u.ID, out var r)) _ufos[u.ID] = r = new Ufo { From = day, Name = string.Join("+", u.SquadronMembers().Select(s => s.HasUFOType() ? s.UFOType().value.ToString() : "?")) };
                if (r.Seen < 0 && u.HasDetectionState() && u.DetectionState().isDetected) { r.Seen = day; r.Why = "seen, no fighter sent"; }
            }
            foreach (var r in _ufos.Where(r => r.Value.Gone == null && !now.Contains(r.Key)).Select(r => r.Value))
            {
                r.Gone = r.Sent > 0 && _airWon > 0 ? "shot down" : "left"; if (r.Gone == "shot down") _airWon--;
                L.Info(A, "day " + day.ToString("0.0") + ": UFO gone, " + r.Name + ", here since day " + r.From.ToString("0.0") + ": " + r.Gone + (r.Gone == "left" ? ", " + r.Why : ""));
            }
        }
        private static int _airWon;

        // ---- sites and UFOs: the calls behind the launch window
        private static void Sites(World w, double day)
        {
            foreach (var m in Missions.OnMap(w))
            {
                var mission = m.Mission(); var icon = mission.TryGetActivity(StrategyConstants.ACTIVITY_KEY_GEOSCAPE_ICON); if (!icon.IsSet) icon = mission.TryGetActivity(StrategyConstants.ACTIVITY_KEY_UI_ICON);
                if (!icon.IsSet || !StrategyArchetypes.InitializedActivity.Accepts(icon.Value) || icon.Value.HasDetectionState() && !icon.Value.DetectionState().isDetected) continue;
                if (_sent.TryGetValue(m.ID, out double when) && day - when < 1.5) continue;
                string name = mission.GetRawDefinition().ToString();
                if (mission.Is<IMissionWithCustomStrikeTeam>() && mission.As<IMissionWithCustomStrikeTeam>().CustomStrikeTeam.IsSet)
                {
                    _sent[m.ID] = day; string no = Missions.LaunchTeam(w, m); L.Info(A, "day " + day.ToString("0.0") + ": " + name + " with its own team" + (no == null ? "" : " refused: " + no)); return;
                }
                Entity ship = Missions.ReadyDropship(w, out string why); if (ship == null) { Once("site " + m.ID + why, "day " + day.ToString("0.0") + ": " + name + " waits: " + why); return; }
                var can = AlienGroundMission.OnCanLaunch(new[] { ship }, icon.Value);
                if (can.Failed) { Once("site " + m.ID + can, "day " + day.ToString("0.0") + ": the game does not let us fly to " + name + ": " + can); continue; }
                _sent[m.ID] = day; AlienGroundMission.OnLaunch(new[] { ship }, icon.Value); L.Info(A, "day " + day.ToString("0.0") + ": dropship to " + name); return;
            }
        }
        private static void Air(World w, double day)
        {
            CountUfos(w, day);
            foreach (var ufo in w.GetSystem<AlienSquadronSystem>().GetSquadrons().ToList())
            {
                if (!ufo.IsAlive() || !ufo.HasDetectionState() || !ufo.DetectionState().isDetected || !ufo.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Airborne)) continue;
                if (_sent.TryGetValue(ufo.ID, out double when) && day - when < 0.4) continue;
                var wing = new List<Entity>();   // as the launch window ticks them for a UFO
                foreach (var x in w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => x.HasHomeBase() && x.HasFuel()).ToList()) if (XenonautSquadronSystem.AirCombatStartSelector(wing, x, ufo, true)) wing.Add(x);
                if (wing.Count == 0) { if (_ufos.TryGetValue(ufo.ID, out var left)) left.Why = "seen, no fighter ready or in reach"; Once("ufo " + ufo.ID, "day " + day.ToString("0.0") + ": UFO " + ufo.Name().value + ", no fighter is ready"); continue; }
                var can = AlienGroundMission.OnCanLaunch(wing, ufo); if (can.Failed) { Once("ufo " + ufo.ID + can, "day " + day.ToString("0.0") + ": no take-off against " + ufo.Name().value + ": " + can); continue; }
                _sent[ufo.ID] = day; if (_ufos.TryGetValue(ufo.ID, out var hunted)) { hunted.Sent++; hunted.Why = "fighters sent, not shot down"; } AlienGroundMission.OnLaunch(wing, ufo); L.Info(A, "day " + day.ToString("0.0") + ": " + wing.Count + " fighter(s) against " + ufo.Name().value + " (" + string.Join(", ", ufo.SquadronMembers().Select(s => s.HasUFOType() ? s.UFOType().value : "?")) + ")");
            }
        }
        private static void Once(string key, string line) { if (_told.Add(key)) L.Info(A, line); }

        // ---- Harmony
        private static double _tailed = -9; private static string _airText;
        /// <summary>The two windows a player answers with yes: land and fight, and engage (over land if it can wait) by the game's auto-resolve.</summary>
        internal static bool ModalPre(World w, ref bool __result)
        {
            if (!On || !UiPilot.InModal(w)) return true;
            try
            {
                var s = w.GetSystem<StrategyUISystem>().StateMachine.State; string[] buttons;
                switch (s)
                {
                    case StrategyUIStates.LaunchGCMission: buttons = new[] { "startButton" }; break;
                    case StrategyUIStates.AirUFOIntercepted: buttons = Day(w) - _tailed < 0.4 ? new[] { "simulateButton" } : new[] { "tailUntilOverLandButton", "simulateButton" }; break;
                    case StrategyUIStates.AirUFORetaliationIntercepted: case StrategyUIStates.AirSquadronIntercepted: buttons = new[] { "simulateButton" }; break;
                    case StrategyUIStates.AirMissionResult:
                        string shown = string.Join(" ", (UiPilot.StrategyElement(w, s) as Component)?.GetComponentsInChildren<TMPro.TMP_Text>().Select(t => t.text) ?? new string[0]);
                        if (shown != _airText) { _airText = shown; if (shown.Contains("Interception Successful")) _airWon++; }
                        return true;
                    case StrategyUIStates.EngineeringProjectHalted: Entity site = Game.FirstBase(w); Once("halted " + Day(w).ToString("0.0"), "day " + Day(w).ToString("0.0") + ": the workshop halts, no room in the stores; " + StoresText(site)); return true;
                    default: return true;
                }
                object el = UiPilot.StrategyElement(w, s); if (el == null) return true;
                foreach (string b in buttons)
                    if (UiPilot.Click(AccessTools.Field(el.GetType(), b)?.GetValue(el) as Button)) { if (b.StartsWith("tail")) _tailed = Day(w); L.Info(A, "day " + Day(w).ToString("0.0") + ": " + s + " -> " + b); __result = true; return false; }
                Once("modal " + s, s + ": none of " + string.Join(", ", buttons) + " can be pressed");
            }
            catch (Exception e) { Trouble("window", e); }
            return true;
        }

        internal static bool DaysPre(float n, ref IEnumerator __result)
        {
            if (!On || Time.realtimeSinceStartup < _until) return true;
            __result = Skip(n); return false;
        }
        private static IEnumerator Skip(float n) { Once("time", "the minutes of this script are used up on day " + Day(Game.World).ToString("0.0") + ": the `days` lines from here on are skipped"); yield break; }

        private static World _winWorld; private static int _winCalls; private static List<Entity> _captives = new List<Entity>();
        private static int _tubesDone, _leaves, _tubeTries, _busy; private static bool _own;
        private static int _freed = 0;   // of the ten people in an abduction: what an average player brings home (each +2 doomsday when left, -3 when freed)
        /// <summary>`win` calls this every five seconds until the mission is over. The shooting is by command, but captives stay alive, and a mission that is not
        /// won by killing is ended as the game wants it: abducted people are let out of their tubes, data and VIPs are brought into the extraction zone and the team leaves
        /// with the command behind the evacuate button.</summary>
        internal static bool WinPre(World w, ref bool __result)
        {
            if (!On) return true;
            try
            {
                Entity alien = w.GetPlayer(XenonautsConstants.Players.ALIEN), me = Game.Player(w); var goals = me.HasObjectives() ? me.Objectives().Cast<object>().ToList() : new List<object>();
                if (w != _winWorld)
                {
                    _winWorld = w; _winCalls = _tubesDone = _tubeTries = _leaves = _busy = 0;
                    _captives = Tac.UnitsOf(alien).Where(u => Tac.Alive(u) && u.HasStun() && u.HasRecoveredBody() && u.RecoveredBody().ContainsKey(LifeStatusComponent.Status.Unconscious)).OrderByDescending(Rank).Take(_captivesWanted).ToList();
                    _own = !goals.OfType<EliminateTeamGCObjective>().Any() && goals.OfType<AbortMissionGCObjective>().Any() && !goals.OfType<ICheatWin>().Any();
                    L.Info(A, "mission: " + string.Join(", ", Tac.UnitsOf(alien).GroupBy(u => Kind(u)).Select(g => g.Count() + " " + g.Key)) + "; taken alive: " + (_captives.Count == 0 ? "nobody" : string.Join(", ", _captives.Select(Kind)))
                        + "; to do: " + string.Join(", ", goals.Select(g => g.GetType().Name.Replace("GCObjective", ""))) + (_own ? "; killing does not end it, we have to leave" : ""));
                }
                if (!_own && _winCalls >= 10) { if (_winCalls++ == 10) L.Warn(A, "the mission does not end with captives, the plain win kills them too"); return true; }
                foreach (var u in _captives.Where(Tac.Alive)) { var s = u.Stun(); if (s.Value < s.Maximum) u.AddStun(s.Minimum, s.Maximum, s.Maximum); }
                int killed = 0; foreach (var side in new[] { alien, w.GetPlayer(XenonautsConstants.Players.ENEMY_VIP) }) foreach (var u in Tac.UnitsOf(side).Where(u => Tac.Alive(u) && !_captives.Contains(u)).ToList()) { u.HitPointsToMinimum(); killed++; }
                if (killed > 0) L.Info(A, "win: " + killed + " killed, " + _captives.Count(Tac.Alive) + " stunned");
                if (w.GetSystem<ActionSystem>().IsBusy && _busy++ < 6) { __result = false; return false; }
                _busy = 0;
                if (goals.OfType<ObjectInteractionGCObjective>().Any() && FreePeople(w)) { __result = false; return false; }
                // three tries to leave, then a turn: the death of a VIP and the like is only counted when the game goes on
                if (_own && killed == 0 && ++_leaves % 4 != 0) { Leave(w, me, goals); __result = false; return false; }
                foreach (var o in goals.OfType<ICheatWin>().ToList()) o.CheatWin();
                __result = w.GetSystem<GroundCombatUIStateSystem>().TryEndTurn(w, me); if (__result) _winCalls++;
                L.Info(A, "win: turn ended=" + __result);
                if (_leaves == 12) L.Warn(A, "the mission does not let us leave: " + string.Join(", ", goals.Select(g => g.GetType().Name)));
                return false;
            }
            catch (Exception e) { Trouble("win", e); return true; }
        }

        private static List<Entity> Men(World w) => Tac.Soldiers(w).Where(u => Tac.Alive(u) && u.IsCombatantConscious()).ToList();
        /// <summary>Men step beside closed tubes and open them, as the click does. True while there is something to wait for.</summary>
        private static bool FreePeople(World w)
        {
            bool Shut(Entity t) => !(t.HasInteractiveState() && t.InteractiveState().IsInInteractedState()) && !(t.HasDamageState() && t.DamageState().IsInState(DamageStateComponent.DESTROYED));
            var all = w.FindGroup<MissionTargetGroup>().Where(t => !t.IsMemberOfItems()).ToList();
            int open = all.Count(t => !Shut(t)), want = Math.Min(_freed, all.Count);
            if (open != _tubesDone) { _tubesDone = open; L.Info(A, open + " of " + all.Count + " tubes are open"); }
            if (open >= want) return false;
            if (++_tubeTries > 6) { if (_tubeTries == 7) L.Warn(A, "only " + open + " of " + all.Count + " tubes could be opened"); return false; }
            var men = Men(w).Where(u => !HomeCrew.Machine(u)).ToList(); int sent = 0;
            foreach (Entity t in all.Where(Shut).ToList())
            {
                if (sent >= want - open || men.Count == 0) break;
                Entity man = men[0]; Address was = Tac.Where(man); bool ok = false;
                foreach (Address at in Tac.FreeTilesAround(w, t.Address().value, 3, 24))
                {
                    if (!t.Footprint().value.Any(f => f.IsTileAdjacent(at) || f.IsAdjacent(at))) continue;
                    Tac.Put(man, at); man.TimeUnitsToMaximum(); if (!InteractiveItemsSystem.CanInteract(man, t)) continue;
                    InteractItemFragment.HandleObjectInteraction(t, man); ok = true; break;
                }
                if (ok) { men.RemoveAt(0); sent++; } else Tac.Put(man, was);
            }
            L.Info(A, sent + " men open tubes"); return true;
        }

        private static bool HasData(World w, Entity u) => w.FindGroup<MissionTargetGroup>().Any(i => i.IsMemberOfItems() && i.RetrieveSlotOwner().IsSet && i.RetrieveSlotOwner().Value == u);
        /// <summary>One step of the way out: data into the bags, everybody into the zone, evacuate. Asked again until the mission is over.</summary>
        private static void Leave(World w, Entity me, List<object> goals)
        {
            var zone = CaptureResourcesPlayerGCObjective.UnionExtractionRegions(w).Where(t => t.addressType == AddressType.Centre).ToList(); if (zone.Count == 0) { L.Warn(A, "this map has no extraction zone"); return; }
            var men = Men(w); var raid = goals.OfType<CaptureResourcesPlayerGCObjective>().FirstOrDefault();
            var hunt = w.GetMission().HasObjectives() ? w.GetMission().Objectives().OfType<VipEliminationMissionGCObjective>().FirstOrDefault() : null;
            if (hunt != null && !hunt._vipsGotKilledOrStunned) { L.Info(A, "the game has not counted the death of the VIP yet, one more turn"); w.GetSystem<GroundCombatUIStateSystem>().TryEndTurn(w, me); return; }
            if (raid != null && _leaves == 1)
            {
                int got = 0;
                for (int round = 0; round < 3; round++) for (int i = 0; i < men.Count && got < raid.ResourcesRequired; i++)
                {
                    if (HomeCrew.Machine(men[i])) continue;
                    try { Tac.Name("honest" + i, men[i]); Commands.All["raid.give"].DynamicInvoke(w, new[] { "honest" + i, "1" }); got++; }
                    catch (Exception e) { Once("bag " + w.GetHashCode() + " " + i, "no data for " + Tac.Describe(men[i]) + ": " + (e.InnerException ?? e).Message); }
                }
                L.Info(A, "data taken: " + got + " of " + raid.ResourcesRequired);
            }
            // whom we came for: he is ours as soon as a man of ours stands beside him
            foreach (var vip in Tac.UnitsOf(w.GetPlayer(XenonautsConstants.Players.FRIENDLY_VIP)).Where(u => Tac.Alive(u) && !u.IsLinkedToController(me)).ToList())
            {
                Entity man = men.FirstOrDefault(u => !HomeCrew.Machine(u)); if (man == null) return;
                foreach (Address at in Tac.FreeTilesAround(w, vip.Address().value, 1, 1)) { Address was = Tac.Where(man); Tac.Put(man, at); w.HandleEvent(new MovedToReport(man, was, default, at, default, default)); }
                bool ours = vip.IsLinkedToController(me); L.Info(A, Tac.Describe(vip) + (ours ? " comes with us" : " does not come yet")); if (!ours) return; if (!men.Contains(vip)) men.Add(vip);
            }
            men = men.OrderBy(u => HasData(w, u) || !u.IsLinkedToOwner(me) ? 0 : 1).ToList();
            int outside = 0;
            foreach (var u in men)   // one after the other, whoever carries something first: with all of us inside and data missing the game would ask whether we give up
            {
                Address was = Tac.Where(u); if (zone.Any(z => z.Equals(was)) && !(raid != null && HasData(w, u))) continue;
                int k = zone.FindIndex(t => Tac.Free(w, t)); if (k < 0) { outside++; continue; }
                Tac.Put(u, zone[k]); if (raid != null) w.HandleEvent(new MovementFinishedReport(u, zone[k], was));   // the end of a walk into the zone: there the game takes the data out of the bags
            }
            L.Info(A, men.Count - outside + " of " + men.Count + " stand in the extraction zone (" + zone.Count + " tiles)"); if (outside > 0) L.Warn(A, outside + " have no room in the zone and stay behind");
            if (raid != null && _leaves == 1) return;   // all inside with all data: the game ends it by itself
            w.QueueEvent(new AbortMissionObjectiveCommand(me)); L.Info(A, "evacuate");
        }
        private static string Kind(Entity u) { string p = Gear.PathOf(u); if (p == null) return Tac.UnitName(u); p = p.Replace(".json", ""); int i = p.IndexOf("combatant/", StringComparison.Ordinal); return i >= 0 ? p.Substring(i + 10).Replace("/default", "") : p; }
        private static int Rank(Entity u) { string k = Kind(u) + " " + Tac.UnitName(u).ToLowerInvariant(); return Rx("leader|commander|eternal").IsMatch(k) ? 3 : Rx("officer").IsMatch(k) ? 2 : 1; }

        // ---- the log
        private static void Report(World w, bool full)
        {
            double day = Day(w); float money = Money(w); var res = All(w).Where(p => Name(p).StartsWith("research/")).ToList();
            List<Entity> locked = res.Where(p => State(p) == "locked").ToList(), open = Offered(w, "research"), shop = Offered(w, "engineering");
            L.Info(A, "=== day " + day.ToString("0") + ", " + Game.Now(w).ToString("yyyy-MM-dd") + ": money " + Cash(money) + (_money != 0 ? " (" + (money >= _money ? "+" : "") + Cash(money - _money) + " since the last report)" : "") + ", missions won in this script " + Results.Won + " of " + Results.Missions
                + ", research done " + res.Count(p => State(p) == "done") + ", offered " + open.Count + ", locked " + locked.Count + ", longest idle time of the lab " + _idleMax.ToString("0.0") + " days"); _money = money;
            L.Info(A, "doomsday " + Doom(w) + " of 100, " + Rate(w) + " a day, operation points " + Game.Player(w).OperationPoints().Value + ". " + Ledger());
            if (Game.FirstBase(w) != null) L.Info(A, StoresText(Game.FirstBase(w)) + "; sold " + _sold + " times, longest time over the limit " + _overMax.ToString("0.0") + " days");
            L.Info(A, "UFOs so far in this script " + _ufos.Count + ": " + string.Join(", ", _ufos.Values.GroupBy(u => u.Gone == null ? "still here" : u.Gone == "left" ? "left, " + u.Why : u.Gone).Select(g => g.Count() + " " + g.Key)));
            string since(Entity p) => _offered.TryGetValue(Name(p), out double d) ? " since day " + d.ToString("0") : "";
            List("research done", res.Where(p => State(p) == "done").Select(p => Short(p) + (_done.TryGetValue(Name(p), out double d) ? " " + d.ToString("0") : "")));
            List("research offered", open.Select(p => Short(p) + (Running(p) ? " (in work)" : "") + since(p)));
            List("things built", Built(w).Select(b => b.Key.Substring(12) + (b.Value > 1 ? " x" + b.Value : "")));
            Entity q = Queues(w, "engineering").FirstOrDefault();
            List("workshop offers", shop.Select(p => Short(p) + (Running(p) ? " (in work)" : q == null || CanPay(q, p, out var why) ? "" : " (needs " + string.Join(", ", why.Select(Say).Distinct()) + ")")));
            if (full) foreach (var p in locked.OrderBy(Name)) L.Info(A, "locked " + Short(p) + ": " + Missing(p, Prerequisite.Types.Unlocks));
            else foreach (var p in locked.Where(p => Gates(p) == 1).OrderBy(Name)) L.Info(A, "one condition away " + Short(p) + ": " + Missing(p, Prerequisite.Types.Unlocks));
        }
        private static void List(string what, IEnumerable<string> items) { var l = items.ToList(); L.Info(A, what + ": " + l.Count); for (int i = 0; i < l.Count; i += 10) L.Info(A, "   " + string.Join(", ", l.Skip(i).Take(10))); }

        // ---- small things
        private static IEnumerable<Entity> All(World w) => w.GetSystem<ProjectSystem>().Projects.ToList();
        private static readonly Dictionary<string, string> _names = new Dictionary<string, string>();
        private static string Name(Entity p) { string s = Gear.PathOf(p) ?? "?"; if (_names.TryGetValue(s, out string n)) return n; int i = s.IndexOf("projects/", StringComparison.OrdinalIgnoreCase); return _names[s] = (i >= 0 ? s.Substring(i + 9) : s).Replace(".json", ""); }
        private static string Short(Entity p) { string n = Name(p); return n.Substring(n.LastIndexOf('/') + 1); }
        private static Entity FindProject(World w, string name) => All(w).FirstOrDefault(p => Name(p) == name) ?? throw new UsageException("no project " + name);
        private static string State(Entity p) => p.HasProjectTasks() && !p.ProjectMeta().Has(ProjectMetaComponent.Type.Repeatable) && p.ProjectTasks().Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished)) ? "done"
            : p.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Unlocked) ? "open" : "locked";
        private static Dictionary<string, int> Built(World w) => All(w).Where(p => Name(p).StartsWith("engineering/") && p.HasProjectTasks()).Select(p => new { N = Name(p), C = (int)p.ProjectTasks().Where(t => t.HasQuantity() && !t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Cancelled)).Sum(t => t.Quantity().Value) }).Where(x => x.C > 0).ToDictionary(x => x.N, x => x.C);
        private static IEnumerable<string> Stock(World w) { Entity b = Game.FirstBase(w); return b == null ? new List<string>() : b.GetInventoryOfSlot(MainBaseSlots.Stores()).Select(i => Gear.PathOf(i)).Where(s => s != null).Select(s => s.Replace(".json", "").Replace("item/", "")).Distinct().ToList(); }
        private static double Day(World w) => (Game.Now(w) - XenonautsConstants.INITIAL_DATE).TotalDays;
        private static float Money(World w) => Game.Player(w).Cash().Value;
        private static string Cash(float x) => x.ToString("#,0", CultureInfo.InvariantCulture);
        private static string Difficulty(World w) { try { var c = w.GetSystem<Xenonauts.Common.Systems.DifficultyConfigSystem>().DifficultyConfig; return c.HasTemplateReference() ? Gear.PathOf(c) ?? c.Name().value : c.Name().value; } catch (Exception e) { return "unknown (" + e.Message + ")"; } }
    }
}
