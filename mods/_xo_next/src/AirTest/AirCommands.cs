using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Content;
using Common.FSM.Events;
using Common.Input;
using Common.Input.DataStructures;
using Common.Mechanics.Factions;
using Common.Systems;
using Common.Util;
using HarmonyLib;
using Strategy.Data;
using Strategy.UI.Components;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Common.Components.Item;
using Xenonauts.AirCombat;
using Xenonauts.AirCombat.Core;
using Xenonauts.AirCombat.Factories;
using Xenonauts.AirCombat.UI;
using Xenonauts.Common;
using Xenonauts.Common.Components;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.UI.Components.AirCombat;
using XoOverhaul.BigWings;
using XoOverhaul.OwnPlanes;
using Xenonauts.Strategy.Scripts;
using Common.Graphic;
using Common.UI.DataStructures;
using Xenonauts.AirCombat.Mechanics;
using Xenonauts.Strategy.UI.Components;

namespace XoOverhaul.AirTest
{
    /// <summary>Steps for the test harness (`cmd air.…`, `assert air.…?`), see docs/tools.md. A command throws when it cannot, a check logs one line with what it saw.</summary>
    internal static class AirCommands
    {
        private static Dictionary<string, Delegate> _d;
        private static bool _on, _bound;
        private static void C(string name, Action<World, string[]> f) => _d[name] = f;
        private static void Q(string name, Func<World, string[], bool> f) => _d[name] = f;
        private static void Say(string s) => Overhaul.Log.Error("[xoair] " + s);
        private static Exception No(string s) => new InvalidOperationException(s);

        /// <summary>Only with our test harness (TestHooks).</summary>
        internal static void Bind(Dictionary<string, Delegate> all)
        {
            _d = all;
            if (!_bound) { _bound = true; _on = BigWingsModule.On; }

            // ---- geoscape
            C("air.build", Build);                                           // <n> [template under aircraft/]: up to n fighters into empty hangars, ready to fly
            C("air.ufo", Ufo);                                               // <n> [lead producer] [escort producer]: a UFO wing beside the first base
            C("air.ready", (w, a) => Fill(Ready(w)));                        // weapons, plating, health and fuel of all our fighters at the bases full, nothing left to rearm
            // <n> [type ...]: n of our fighters, or one of each type named, (filled up) take off after the UFO, no window; without a number: the launch window
            C("air.launch", (w, a) => { if (a.Length > 0) Launch(w, (int)Num(a, 0), a.Skip(1).ToArray()); else Show(w, new AirLaunchControlElement.Parameters(Wing(w), XenonautSquadronSystem.AirCombatStartSelector, () => true, () => { }, AlienGroundMission.OnAssign, AlienGroundMission.OnCanLaunch, AlienGroundMission.OnLaunch), StrategyUIStates.AirLaunchControl); });
            C("air.engage", Engage);                                         // [auto]: squadron and UFO fight at once, no interception window
            C("air.pick", (w, a) => Pick(w, (int)Num(a, 0), a.Length > 1 ? a[1] : null)); // <n> [type]: click rows of the launch window until n are chosen
            C("air.go", (w, a) => Press(Window<AirLaunchControlElement>(w).launchButton));
            C("air.info", (w, a) => Show(w, new AirSquadronInfoElement.Parameters(Squad(w)), StrategyUIStates.AirSquadronInfo));
            C("air.meet", Meet);                                             // [ufo|hunted|retaliation]: the interception window
            C("air.fight", (w, a) => Press(Meeting(w).Engage));
            C("air.auto", (w, a) => Press(Meeting(w).Auto));
            C("air.done", (w, a) => Press(Window<AirMissionResultElement>(w).acceptButton));
            C("air.close", (w, a) => w.QueueTrigger(StrategyUITriggers.Hide));

            C("air.max", (w, a) => BigWingsModule.On = Num(a, 0) > WingsModule.VANILLA);   // 3 or 5: as if the switch bigwings were off or on, until the script ends
            Q("air.gate?", Gate);                                            // <n>: both gates let an n-th aircraft in and refuse one more
            Q("air.squad?", (w, a) => Cmp("squadron", Squad(w).SquadronMembers().Count(), a));
            Q("air.wing?", (w, a) => Cmp("ufo wing", Wing(w).SquadronMembers().Count(), a));
            Q("air.cards?", (w, a) => Cmp("places in the window", Places(w).Count(p => p.activeInHierarchy && p.transform.childCount == 1), a));
            Q("air.filled?", (w, a) => Cmp("cards with an aircraft", Places(w).Count(p => p.activeInHierarchy && WingRow.Occupied(p)), a));
            Q("air.rows?", (w, a) => Cmp("table rows", Ui(w).GetComponentsInChildren<ACMissionUFOInterceptAircraftRow>(false).Length + Ui(w).GetComponentsInChildren<ACMissionResultAircraftRow>(false).Length, a));
            Q("air.fits?", Fits);                                            // cards in one line, no overlap, inside their window, window on the screen
            Q("air.ui?", (w, a) => Is("window", w.GetSystem<StrategyUISystem>().StateMachine.State.ToString(), a));

            // ---- one own aircraft
            C("air.construct", Construct);                                   // [project under projects/engineering/]: the player's way, into the base's queue; the plane is under construction
            C("air.finish", (w, a) => { foreach (Entity x in Mine(w, AircraftStateMachineComponent.States.UnderConstruction)) ((Entity)x.Constructor()).ProgressPointsToMaximum(); });
            C("air.hangar", (w, a) => { Entity x = Own(w, a[0]).First(); w.QueueTrigger(StrategyUITriggers.MoveTo, new HangaredAircraftParameters(x.HomeBase(), x), StrategyUIStates.AircraftOverview); });
            C("air.map", (w, a) => w.QueueTrigger<StrategyUITriggers, IUIParameters, StrategyUIStates>(StrategyUITriggers.MoveTo, null, StrategyUIStates.GeoscapeMain));
            C("air.base", (w, a) => w.QueueTrigger(StrategyUITriggers.MoveTo, new GeoBaseContextParameters(Base(w)), StrategyUIStates.MainBase));
            Q("air.ready?", (w, a) => Cmp("fighters ready to fly", Ready(w).Count, a));
            Q("air.own?", (w, a) => Cmp(a[0] + " at the bases", Own(w, a[0]).Count, a.Skip(1).ToArray()));   // <type> [op] n
            Q("air.state?", (w, a) => Is(a[0], Own(w, a[0]).First().AircraftStateMachine().State.ToString(), a.Skip(1).ToArray()));
            Q("air.doll?", Doll);                                            // <type> <file name>: the hangar window shows this picture, with all layers of the equipment

            // ---- in the fight
            C("air.attack", Attack);                                         // [spread]: all of ours at the first UFO, or each at one of its own among the UFOs with the least plating; nothing when a side or the fight is gone
            C("air.turn", (w, a) => Send(w, a, new Vector3(0.5f, 0, -8), "sent round"));       // <n>: our n-th plane turns to a point behind it (a little aside, so that it goes round one way)
            C("air.keep", (w, a) => FightWatch.Keep(Live(w, "xenonaut")[(int)Num(a, 0) - 1]));   // <n>: our n-th plane is repaired at half health until air.hp or air.kill is used on it
            C("air.straight", (w, a) => Send(w, a, new Vector3(0, 0, 14), "sent straight on")); // <n>: our n-th plane flies straight across the field, at nobody
            C("air.over", (w, a) => { if (AirOrNull(w) != null) foreach (Entity x in Live(w, a[0])) { FightWatch.Touched(x); ACDamageSystem.SelfDestruct(x, AirCombatDamageHistoryComponent.Tag.OutOfFuel); } });   // <side>: what is left of it falls
            C("air.report", (w, a) => FightWatch.Lines().ForEach(Say));       // the measurements of the last fight, also after it
            Q("air.measured?", (w, a) => Cmp($"{a[1]} aircraft, {a[0]} seen in the fight", FightWatch.Count(a[0], a[1]), a.Skip(2).ToArray()));   // turn|behind|lost <side> [op] n: planes with a half turn, behind an enemy, shot down
            C("air.hp", (w, a) => { Entity x = Planes(w, a[0])[(int)Num(a, 1) - 1]; FightWatch.Touched(x); var hp = x.HitPoints().Copy(); hp.Value = hp.Maximum * Num(a, 2) / 100; x.Add(hp); });   // <side> <n> <percent>
            C("air.kill", (w, a) => { Entity x = Planes(w, a[0])[(int)Num(a, 1) - 1]; FightWatch.Touched(x); ACDamageSystem.SelfDestruct(x, AirCombatDamageHistoryComponent.Tag.OutOfFuel); });   // <side> <n>
            Q("air.living?", (w, a) => Cmp(a[0] + " aircraft alive", Live(w, a[0]).Count, a.Skip(1).ToArray()));
            Q("air.spent?", (w, a) => Cmp("rounds spent by " + a[0], (int)FightWatch.Of(a[0]).Sum(s => s.Spent), a.Skip(1).ToArray()));
            Q("air.hurt?", (w, a) => Cmp("damage taken by " + a[0], (int)FightWatch.Of(a[0]).Sum(s => s.Harm), a.Skip(1).ToArray()));   // both: seen in the last fight, without what a command did
            Q("air.look?", Look);                                            // <icon file name>: our first plane wears its own pictures, size, muzzles
            Q("air.health?", Health);                                        // <file name>: the card of the plane with this icon (before the ^), else of our first one, shows this picture
            C("air.begin", (w, a) => Speed(w, a.Length > 0 ? (int)Num(a, 0) : 1));
            C("air.speed", (w, a) => { if (AirOrNull(w) == null) Say("the fight is over already"); else Speed(w, (int)Num(a, 0)); });   // 0 = pause, 1 half speed, 2 normal, 3 double
            C("air.formations", Formations);                                 // select every formation once
            C("air.key", (w, a) => Air(w).HandleEvent(new KeyboardCodeStateReport(Vector2.zero, KeyState.Down, (KeyCode)((int)KeyCode.Alpha0 + (int)Num(a, 0)), Modifiers.None)));
            C("air.hud", (w, a) => { Hud.Scale = Num(a, 0); Hud.Arrange(HudOf(w)); });
            C("air.end", (w, a) => Air(w).HandleEvent(new TerminateACCombatCommand(new AirCombatOutcome((AirCombatOutcome.Condition)Enum.Parse(typeof(AirCombatOutcome.Condition), a.Length > 0 ? a[0] : "UfoDestroyed", true)))));

            Q("air.phase?", (w, a) => Is("phase", AirOrNull(w)?.GetSystem<ACLogicSystem>().StateMachine.State.ToString() ?? "none", a));
            Q("air.planes?", (w, a) => Cmp(a[0] + " aircraft in the fight", Planes(w, a[0]).Count, a.Skip(1).ToArray()));
            Q("air.points?", PointsOk);                                      // <n>: every formation of both sides that is in the fight has n places, all apart and on the field
            Q("air.selected?", (w, a) => Cmp("selected aircraft", Air(w).FindTagged<ActivePlayerTag>()?.SelectedCombatant()?.Value.SortOrder().value.Floor() + 1 ?? 0, a));
            Q("air.hud?", (w, a) => Cmp("cards on the fight's screen", HudCards(w).Count(OnScreen), a) & HudApart(w));
            _d["@reset air"] = new Action<World, string[]>((w, a) => { Hud.Scale = 0.72f; BigWingsModule.On = _on; });
        }

        // ---- small things
        private static float Num(string[] a, int i) => a.Length > i && float.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out float f) ? f : throw No("number expected as argument " + (i + 1));
        private static bool Is(string what, string have, string[] a) { bool ok = a.Length > 0 && string.Equals(have, a[0], StringComparison.OrdinalIgnoreCase); Say($"{what} is {have}, asked {string.Join(" ", a)}: {(ok ? "yes" : "NO")}"); return ok; }
        private static bool Cmp(string what, int have, string[] a)
        {
            string op = a.Length > 1 ? a[0] : "=="; float n = Num(a, a.Length > 1 ? 1 : 0);
            bool ok = op == "==" ? have == n : op == ">=" ? have >= n : op == "<=" ? have <= n : op == ">" ? have > n : op == "<" ? have < n : throw No("operator " + op);
            Say($"{what}: {have}, asked {op} {n}: {(ok ? "yes" : "NO")}"); return ok;
        }
        private static void Press(Button b)
        {
            if (b == null || !b.IsActive() || !b.IsInteractable()) throw No("the button cannot be pressed: " + (b == null ? "none" : b.name));
            b.OnPointerClick(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
        }
        private static void Show<T>(World w, T p, StrategyUIStates s) => w.QueueTrigger(StrategyUITriggers.ShowModal, p, s, StrategyUISystem.ShowModalParameters.Default());

        private static Component Ui(World w) { var s = w.GetSystem<StrategyUISystem>(); return s.GetElement(s.StateMachine.State) as Component ?? throw No("no window is open"); }
        private static T Window<T>(World w) where T : Component => Ui(w) as T ?? throw No("open is " + Ui(w).GetType().Name + ", not " + typeof(T).Name);
        private static (Button Engage, Button Auto) Meeting(World w)
        {
            var t = Traverse.Create(Ui(w)); var e = t.Field("engageButton").GetValue<Button>();
            return e == null || t.Field("simulateButton").FieldExists() == false ? throw No("no interception window is open") : (e, t.Field("simulateButton").GetValue<Button>());
        }
        private static List<GameObject> Places(World w) => Traverse.Create(Ui(w)).Field("memberInfoContainers").GetValue<List<GameObject>>() ?? throw No(Ui(w).GetType().Name + " has no aircraft cards");

        private static Entity Base(World w) => w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().FirstOrDefault() ?? throw No("no base");
        private static Entity Squad(World w) => w.GetSystem<XenonautSquadronSystem>().GetSquadrons().OrderByDescending(s => s.SquadronMembers().Count()).FirstOrDefault() ?? throw No("no squadron in the air");
        // found again after loading: the wing with the most aircraft
        private static Entity Wing(World w) => w.FindAllEntitiesMatching(StrategyAircraftArchetypes.AlienSquadron).Where(s => s.HasSquadronMembers() && s.HasParticipatingMission()).OrderByDescending(s => s.SquadronMembers().Count()).FirstOrDefault() ?? throw No("no UFO, use air.ufo");
        private static List<Entity> Ready(World w) => w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => x.DropshipIdentifier().Is(DropshipIdentifier.None()) && x.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Grounded)).ToList();

        // ---- geoscape
        private static void Build(World w, string[] a)
        {
            int n = (int)Num(a, 0); Entity site = Base(w); var sys = w.GetSystem<XenonautAircraftSystem>(); Entity me = w.GetPlayer(XenonautsConstants.Players.XENONAUT);
            var hangars = w.FindAllEntitiesMatching(StrategyArchetypes.EmptyEnabledHangarOnSite).Where(h => h.IsLinkedToBuildSite(site)).Take(n).ToList();
            if (hangars.Count == 0) throw No($"no empty hangar, use `cmd hangar {n}` first");
            var t = AssetReference.Asset<Template>("aircraft/" + (a.Length > 1 ? a[1] : "starting_pool/interceptor_starting1"), GameScreens.Strategy).Get();
            foreach (Entity h in hangars) sys.RequisitionAircraft(me, h, sys.GenerateAircraft(me, t), true);
            Say($"{hangars.Count} of {n} aircraft delivered, {Ready(w).Count} fighters ready");
        }

        // A delivered aircraft has empty weapons and no plating: the base fills them within hours, but the clock stands still in a test.
        private static void Fill(List<Entity> planes)
        {
            if (planes.Count == 0) throw No("no fighter at the bases");
            foreach (Entity x in planes)
            {
                var guns = x.ACUnitAllWeapons().Where(g => g.HasAirCombatAmmo()).ToList();
                if (guns.Count == 0 && x.InventorySlots().GetSlots(AircraftSlots.Hardpoint()).Any(q => q.HardpointType()?.value == "Weapon")) throw No(x.Name().value + " has no weapon yet, `wait 1` first");
                foreach (Entity g in guns) g.AirCombatAmmoToMaximum();
                x.AirCombatArmorToMaximum(); x.HitPointsToMaximum(); x.FuelToMaximum();
                Say($"{x.Name().value} ready: {string.Join(", ", guns.Select(g => $"{g.Name()?.value} {g.AirCombatAmmo().Value:0}/{g.AirCombatAmmo().Maximum:0}"))}, plating {x.AirCombatArmor().Value:0}/{x.AirCombatArmor().Maximum:0}, health {x.HitPoints().Value:0}/{x.HitPoints().Maximum:0}, fuel {x.Fuel().Value:0}/{x.Fuel().Maximum:0}");
                if (guns.Any(g => !g.AirCombatAmmo().AtMaximum())) throw No(x.Name().value + " could not be armed");
            }
        }

        private static void Ufo(World w, string[] a)
        {
            int n = (int)Num(a, 0); string lead = a.Length > 1 ? a[1] : "destroyer^psyon", escort = a.Length > 2 ? a[2] : "fighter^escort^psyon";
            IReference<ITemplateProducer> P(string s) => AssetReference.Asset<ITemplateProducer>(s, GameScreens.Strategy);
            var wing = new AlienSquadronProducer { value = new List<IReference<ITemplateProducer>> { P(lead) } };
            for (int i = 1; i < n; i++) wing.value.Add(P(escort));
            var table = new PlayerSpawnTable(); table.value[XenonautsConstants.Players.ALIEN] = Reference.Live<ITemplateProducer>(wing);
            var def = (UFOMissionDefinition)AssetReference.Asset<MissionDefinition>("ufo/ufo^ground_attack_destroyer", GameScreens.Strategy).Get().Copy();
            def.Participants = Reference.Live(table).AsOptional<IReference<PlayerSpawnTable>>();
            def.SpawnRule = MissionSpawnRule.TargetPosition(Base(w).Position().value + new Vector3(20, 0, 0));
            def.LandChance = 0; def.IsDetected = true; def.IsDetectionPermanent = true;
            def.Initialize(w);
            Entity m = def.CreateInstance(w, Reference.Live((MissionDefinition)def), Optional<Entity>.None);
            m.Mission().Start();
            Say($"UFO wing of {m.MissionParticipants().Single().SquadronMembers().Count()}: " + string.Join(", ", m.MissionParticipants().Single().SquadronMembers().Select(x => x.UFOType().ToString())));
        }

        private static void Pick(World w, int n, string type)
        {
            var win = Window<AirLaunchControlElement>(w); var t = Traverse.Create(win);
            var chosen = t.Field("_selectedAircraft").GetValue<List<Entity>>(); var rows = t.Field("_rows").GetValue<List<ACMissionStagingSquadronRowController>>();
            foreach (var r in rows) if (r.rowToggle.isOn) r.rowToggle.isOn = false;
            foreach (var r in rows) if (chosen.Count < n && r.Target.Aircraft.DropshipIdentifier().Is(DropshipIdentifier.None()) && (type == null || string.Equals(r.Target.Aircraft.XenonautAircraftType().value, type, StringComparison.OrdinalIgnoreCase))) r.rowToggle.isOn = true;
            if (chosen.Count != n) throw No($"{chosen.Count} aircraft chosen instead of {n}");
        }

        // the launch window's button without the window (AirLaunchControlElement.OnSlowLaunch)
        private static void Launch(World w, int n, string[] types)
        {
            Entity target = Wing(w);
            bool Is(Entity x, string type) => string.Equals(x.XenonautAircraftType().value, type, StringComparison.OrdinalIgnoreCase);
            var ready = Ready(w); string type = types.Length == 0 ? null : string.Join(", ", types);
            var squad = types.Length > 1 ? types.Select(t => ready.FirstOrDefault(x => Is(x, t)) ?? throw No("no " + t + " ready to fly")).ToList() : ready.Where(x => type == null || Is(x, type)).Take(n).ToList();
            if (n < 1 || squad.Count != n) throw No($"{squad.Count} {type ?? "fighters"} ready to fly instead of {n}");
            Fill(squad);
            var can = AlienGroundMission.OnCanLaunch(squad, target); if (can.Failed) throw No("the game refuses the launch: " + can);
            AlienGroundMission.OnLaunch(squad, target);
            Say($"launched without a window: {string.Join(", ", squad.Select(x => x.Name().value))}, after {target.Name().value}");
        }

        // the interception window's two buttons without the window (AirInterceptedElement.Intercept)
        private static void Engage(World w, string[] a)
        {
            bool auto = a.Length > 0 && (a[0] == "auto" ? true : throw No("only `auto` or nothing"));
            Entity squad = Squad(w), wing = Wing(w);
            if (squad.SquadronMembers().Any(x => x.HasMissionController())) throw No("the squadron is in a fight already");
            squad.AddPosition(wing.Position().value + new Vector3(1, 0, 0));
            // as when the squadron has arrived, else the game opens its own interception window later
            squad.AddRulesOfEngagement(squad.RulesOfEngagement().value | RulesOfEngagementComponent.Rules.InRange);
            Say($"{(auto ? "auto-resolve" : "fight")} without a window: {squad.SquadronMembers().Count()} against {wing.SquadronMembers().Count()}, screen {w.GetSystem<StrategyUISystem>().StateMachine.State}");
            AirCombatMission.Create(squad, wing, auto);
        }

        private static void Meet(World w, string[] a)
        {
            Entity squad = Squad(w), wing = Wing(w); string how = a.Length > 0 ? a[0] : "ufo";
            squad.AddPosition(wing.Position().value + new Vector3(1, 0, 0));
            switch (how)
            {
                case "ufo": Show(w, new AirInterceptedParameters(true, false, false, squad, wing, AirCombatMission.Create), StrategyUIStates.AirUFOIntercepted); break;
                case "hunted": Show(w, new AirInterceptedParameters(true, false, false, squad, wing, AirCombatMission.Create), StrategyUIStates.AirSquadronIntercepted); break;
                case "retaliation": Show(w, new AirUFORetaliationInterceptedElement.Parameters(true, false, false, squad, wing, AirCombatMission.Create, (x, y) => { }), StrategyUIStates.AirUFORetaliationIntercepted); break;
                default: throw No("ufo, hunted or retaliation");
            }
        }

        private static bool Gate(World w, string[] a)
        {
            int n = (int)Num(a, 0); var ready = Ready(w); if (ready.Count <= n) throw No($"{ready.Count} fighters at the base, {n + 1} needed");
            Entity target = Wing(w); bool all = true;
            foreach (int have in new[] { n - 1, n })
            {
                var squad = ready.Take(have).ToList(); Entity next = ready[have];
                bool fast = XenonautSquadronSystem.CanAddAircraftToSquadronFast(squad, next, target, true); var slow = XenonautSquadronSystem.CanAddToSquadronSlow(squad, next, target, true);
                Say($"aircraft {have + 1}: fast gate {fast}, slow gate {(slow.Failed ? slow.ToString() : "yes")}, asked {have < n}");
                all &= fast == have < n && slow.Failed == !(have < n);
            }
            return all;
        }

        private static Rect Area(Component c)
        {
            var p = new Vector3[4]; ((RectTransform)c.transform).GetWorldCorners(p);
            var canvas = c.GetComponentInParent<Canvas>(); var cam = canvas == null ? null : canvas.rootCanvas.renderMode == RenderMode.ScreenSpaceOverlay ? null : canvas.rootCanvas.worldCamera;
            Vector2 lo = RectTransformUtility.WorldToScreenPoint(cam, p[0]), hi = RectTransformUtility.WorldToScreenPoint(cam, p[2]);
            return Rect.MinMaxRect(lo.x, lo.y, hi.x, hi.y);
        }
        private static string R(Rect r) => $"{r.xMin:0}..{r.xMax:0} x {r.yMin:0}..{r.yMax:0}";
        private static bool Within(Rect r, Rect by) => r.xMin >= by.xMin - 1 && r.xMax <= by.xMax + 1 && r.yMin >= by.yMin - 1 && r.yMax <= by.yMax + 1;
        private static Rect Screen => new Rect(0, 0, UnityEngine.Screen.width, UnityEngine.Screen.height);
        private static bool OnScreen(Component c) => Within(Area(c), Screen);

        private static bool Fits(World w, string[] a)
        {
            var window = Ui(w); var places = Places(w).Where(p => p.activeInHierarchy).Select(p => Area(p.transform)).OrderBy(r => r.xMin).ToList();
            var frame = window.transform.Cast<Transform>().FirstOrDefault(t => t.name == "container") ?? throw No("the window has no container"); var f = Area(frame);
            bool ok = places.All(p => p.width > 10 && Within(p, f)) && Within(f, Screen);
            for (int i = 1; i < places.Count; i++) ok &= places[i].xMin >= places[i - 1].xMax - 1 && Math.Abs(places[i].yMax - places[0].yMax) < 2;
            var side = window is AirLaunchControlElement l ? Area(l.aircraftInfoController) : (Rect?)null; if (side.HasValue) ok &= side.Value.xMax <= f.xMin + 1 && side.Value.xMin >= -1;
            ok &= Columns(window);
            Say($"window {R(f)}{(side.HasValue ? ", info beside it " + R(side.Value) : "")}, cards {string.Join(" | ", places.Select(R))}, screen {R(Screen)}: {(ok ? "fits" : "DOES NOT FIT")}");
            return ok;
        }

        // every heading of the table stands over its column
        private static bool Columns(Component window)
        {
            var heads = window.GetComponentsInChildren<HorizontalLayoutGroup>(false).FirstOrDefault(g => g.name == "headers");
            var row = window.GetComponentsInChildren<ACMissionUFOInterceptAircraftRow>(false).Select(r => r.transform).Concat(window.GetComponentsInChildren<ACMissionStagingSquadronRowController>(false).Select(r => r.transform)).FirstOrDefault();
            if (heads == null || row == null) return true;
            List<Rect> Cells(Transform t) => t.Cast<Transform>().Where(c => c.gameObject.activeSelf && c.GetComponent<LayoutElement>() is LayoutElement e && !e.ignoreLayout).Select(c => Area(c)).ToList();
            var h = Cells(heads.transform); var r = Cells(row.Find("text_row") ?? throw No("the table's row has no text_row")); bool ok = h.Count == r.Count;
            for (int i = 0; ok && i < h.Count; i++) ok &= Math.Abs(h[i].center.x - r[i].center.x) < 8;
            Say($"headings at {string.Join(" ", h.Select(c => c.center.x.ToString("0")))}, columns at {string.Join(" ", r.Select(c => c.center.x.ToString("0")))}: {(ok ? "in line" : "SHIFTED")}");
            return ok;
        }

        // ---- one own aircraft
        private static List<Entity> Mine(World w, AircraftStateMachineComponent.States s) => w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => x.IsInAircraftStateMachine(s)).ToList();
        private static List<Entity> Own(World w, string type)
        {
            var l = w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => string.Equals(x.XenonautAircraftType().value, type, StringComparison.OrdinalIgnoreCase)).ToList();
            foreach (Entity x in l) Say($"{x.Name().value}: {x.AircraftStateMachine().State}, HP {x.HitPoints().Value:0}/{x.HitPoints().Maximum:0}");
            return l;
        }
        private static void Construct(World w, string[] a)
        {
            // XenonautAircraftSystem.BuildAircraft alone is not enough: three windows ask an unfinished aircraft for the project that builds it (Constructor) and throw without
            string name = "projects/engineering/" + (a.Length > 0 ? a[0] : "xo_air_corsair");
            var found = w.GetSystem<ProjectSystem>().GetProjectFromCache(name); if (!found.IsSet) throw No("no " + name);
            Entity p = found.Value, q = Base(w).ProjectQueues().FirstOrDefault(x => x.ProjectType().Is(p.ProjectType())) ?? throw No("the base has no queue for " + name);
            var can = q.ProjectQueue().CanEnqueueProjectSlow(q, p); if (can.Failed) throw No(name + " cannot start: " + can);
            q.ProjectQueue().EnqueueProject(q, p);
            Say("under construction: " + name);
        }
        private static string File<T>(AssetReference<T> r) => r?.Descriptor?.AsAssetDescriptor()?.GetFileNameWithoutExtension() ?? "none";

        private static bool Doll(World w, string[] a)
        {
            Entity x = Own(w, a[0]).First(); var sprite = x.Portrait().value.Get();
            var doll = UnityEngine.Object.FindObjectsOfType<XenonautAircraftController>().FirstOrDefault(c => c.isActiveAndEnabled && Equals(c.Target, x)) ?? throw No("the hangar window does not show this aircraft");
            var layers = Traverse.Create(doll.paperdollMerger).Field("_layers").GetValue<List<SpriteMerger.SpriteLayer>>() ?? new List<SpriteMerger.SpriteLayer>();
            // the list on the right; the panel on the left shows the pilot only
            var icon = UnityEngine.Object.FindObjectsOfType<AircraftOverviewController>().Where(c => c.isActiveAndEnabled && Equals(c.Target, x)).Select(c => c.aircraftPortrait.sprite).FirstOrDefault();
            int slots = x.GetSlots(AircraftSlots.Hardpoint()).Count(s => (s.InventorySlotMeta().value & InventorySlotMetaComponent.Type.Hidden) == 0 && s.HardpointType().Is(DataLoadedEnums.HardpointType.Weapon()));
            bool box = Windows.WeaponBox(doll)?.activeInHierarchy == slots > 0;
            bool main = layers.Any(l => l.Sprite == sprite), side = icon != null && icon == x.BuildingSprite()[OrientationComponent.Orientation.Horizontal].Get(), name = File(x.Portrait().value) == a[1];
            Say($"{x.Name().value}: picture {File(x.Portrait().value)}, asked {a[1]}; shown {main} with {layers.Count} layers ({layers.Count(l => l.Sprite == null)} empty), hangar icon {side}, {slots} weapon slots and the box for them {(box ? "right" : "WRONG")}");
            return name && main && side && box && layers.All(l => l.Sprite != null) && doll.paperdollMerger.Image.enabled;
        }

        private static bool Look(World w, string[] a)
        {
            Entity x = Planes(w, "xenonaut").FirstOrDefault(p => PlaneLooks.Of(p, out string k) != null && k == a[0]) ?? throw No("no plane with the icon " + a[0]);
            var look = PlaneLooks.Of(x, out _); var go = x.GameObject().value; var data = go.GetComponent<AirCombatAircraftDataBehaviour>();
            var sprite = AssetReference.Asset<Sprite>(look.sprite, GameScreens.Strategy).Get(); var r = new List<SpriteRenderer>(data.normalRenderers);
            foreach (var p in new[] { data.evasiveRollLeftPreview, data.evasiveRollRightPreview, data.wingoverPreview }) r.AddRange(p.GetComponentsInChildren<SpriteRenderer>(true));
            bool worn = go.GetComponent<OwnLook>() != null, all = r.Count == 4 && r.All(s => s.sprite == sprite && s.sharedMaterial.shader.name == "Sprites/Default");
            // measured along the plane's own axes, whatever way it flies
            var b = sprite.bounds.size; var t = data.normalRenderers[0].transform;
            float wide = t.TransformVector(new Vector3(b.x, 0, 0)).magnitude, far = t.TransformVector(new Vector3(0, b.y, 0)).magnitude;
            float ahead = Vector3.Dot(t.TransformDirection(Vector3.up), go.transform.forward);
            var guns = data.hardpointAnchorGOs.Select(g => go.transform.InverseTransformPoint(g.transform.position)).Select(p => $"({p.x:0.00},{p.z:0.00})");
            bool ok = worn && all && Math.Abs(wide - look.width) < 0.02f && ahead > 0.9f && data.normalRenderers[0].isVisible;
            Say($"{a[0]}: own look {worn}, 4 pictures {all}, {wide:0.000} x {far:0.000} units, nose ahead {ahead:0.0}, seen by a camera {data.normalRenderers[0].isVisible}, muzzles {string.Join(" ", guns)}: {(ok ? "ok" : "WRONG")}");
            return ok;
        }

        private static bool Health(World w, string[] a)
        {
            Entity x = Planes(w, "xenonaut").FirstOrDefault(p => PlaneLooks.Of(p, out string k) != null && k == a[0].Split('^')[0]) ?? Planes(w, "xenonaut")[0]; var card = HudCards(w).FirstOrDefault(c => Equals(c.Target, x)) ?? throw No("no card for " + x.Name().value);
            var want = LookupKeys<AirCombatAircraftPortraitKey>.INSTANCE.Construct(x).Target.GetOr(x.AirCombatUIPortrait().value); string name = File(want);
            bool ok = name == a[0] && card.aircraftImage.Count > 0 && card.aircraftImage.All(i => i.sprite == want.Get());
            Say($"{x.Name().value}, HP {x.HitPoints().Value:0}/{x.HitPoints().Maximum:0}: picture {name}, asked {a[0]}: {(ok ? "yes" : "NO")}"); return ok;
        }

        // ---- the fight
        private static void Attack(World w, string[] a)
        {
            bool spread = a.Length > 0 && (a[0] == "spread" ? true : throw No("only `spread` or nothing"));
            if (AirOrNull(w) == null) { Say("the fight is over already"); return; }
            var ours = Live(w, "xenonaut"); var ufos = Live(w, "alien"); if (ours.Count == 0 || ufos.Count == 0) { Say("nobody left to attack"); return; }
            // a Destroyer's plating of 20 stops every round of the first cannon (damage 4, penetration 1)
            if (spread) { float least = ufos.Min(x => x.AirCombatArmor().Value); ufos = ufos.Where(x => x.AirCombatArmor().Value <= least).ToList(); }
            for (int i = 0; i < ours.Count; i++) Air(w).GetSystem<ACDestinationSystem>().ACUnitProduceTargetUnitDestination(ours[i], spread ? ufos[i % ufos.Count] : ufos[0]);
        }

        private static void Send(World w, string[] a, Vector3 to, string order)
        {
            var ours = Live(w, "xenonaut"); int n = (int)Num(a, 0); if (n < 1 || n > ours.Count) throw No($"{ours.Count} of ours are flying, no number {n}");
            Entity x = ours[n - 1]; var at = x.Transformation();
            Air(w).GetSystem<ACDestinationSystem>().ACUnitProduceFreeDestination(x, at.position + at.rotation * to); FightWatch.Told(x, order);
            Say($"{x.Name().value} {order}; it turns at most {x.AirCombatTurnSpeed().Maximum:0} degrees a second, gaining {x.AirCombatTurnAcceleration().value:0} a second");
        }

        private static List<Entity> Live(World w, string side) => Planes(w, side).Where(x => x.ACActorIsActive()).ToList();
        private static World AirOrNull(World w)
        {
            var driver = AccessTools.Field(typeof(AirCombatDriverSystem), "_acDriver").GetValue(w.GetSystem<AirCombatDriverSystem>());
            return driver is AirCombatController ? AccessTools.Field(typeof(AirCombatController), "_acWorld").GetValue(driver) as World : null;
        }
        private static World Air(World w) => AirOrNull(w) ?? throw No("no fight is running");
        private static AirCombatElement HudOf(World w) => Air(w).GetSystem<ACUISystem>().GetElement(AirCombatUIStates.Active) as AirCombatElement ?? throw No("the fight has no screen");
        private static List<AirCombatAircraftController> HudCards(World w) => HudOf(w)._localPlayerPanel.GetComponentsInChildren<AirCombatAircraftController>(false).ToList();
        private static bool HudApart(World w)
        {
            var r = HudCards(w).Select(c => Area(c)).ToList(); bool ok = true;
            for (int i = 0; i < r.Count; i++) for (int k = 0; k < i; k++) { var x = r[i]; x.min += Vector2.one * 2; x.max -= Vector2.one * 2; ok &= !x.Overlaps(r[k]); }
            Say("cards " + string.Join(" | ", r.Select(R)) + $", screen {R(Screen)}: {(ok ? "apart" : "OVERLAP")}"); return ok & HudWeapons(w);
        }
        // every weapon of every living plane lies in its own card, and a click on its middle reaches it
        private static bool HudWeapons(World w)
        {
            var bad = new List<string>(); int n = 0;
            // the card of a plane that is down or has left the fight stays on the screen, but nobody can use its weapons
            foreach (var card in HudCards(w).Where(c => c.Target != null && c.Target.ACActorIsActive())) foreach (var weapon in card.weaponContainer.GetComponentsInChildren<AirCombatWeaponController>(false))
            {
                var r = Area(weapon); n++; var hits = new List<UnityEngine.EventSystems.RaycastResult>(); var events = UnityEngine.EventSystems.EventSystem.current;
                events.RaycastAll(new UnityEngine.EventSystems.PointerEventData(events) { position = r.center }, hits);
                bool within = Within(r, Area(card)) && Within(r, Screen), hit = hits.Count > 0 && hits[0].gameObject.GetComponentInParent<AirCombatWeaponController>() == weapon;
                if (!within || !hit) bad.Add($"{card.Target.Name().value}: {weapon.nameText.text} {R(r)}{(within ? "" : " outside its card")}{(hit ? "" : ", a click there hits " + (hits.Count > 0 ? hits[0].gameObject.name : "nothing"))}");
            }
            Say($"{n} weapons on the cards, {bad.Count} not usable{string.Concat(bad.Select(b => "; " + b))}"); return bad.Count == 0;
        }
        private static void Speed(World w, int n) => Air(w).HandleEvent(new ACChangeSpeedCommand(ACChangeSpeedCommand.Options.SpecifiedSpeed, n));
        private static XenonautsConstants.Players Side(string s) => s == "alien" ? XenonautsConstants.Players.ALIEN : s == "xenonaut" ? XenonautsConstants.Players.XENONAUT : throw No("xenonaut or alien");
        private static List<Entity> Planes(World w, string side) { Entity p = Air(w).GetPlayer(Side(side)); return Air(w).FindAllEntitiesMatching(AirCombatArchetypes.Aircraft).Where(x => x.IsLinkedToOwner(p)).ToList(); }
        private static List<Entity> FormationsOf(World air, Entity player) => air.FindAllEntitiesMatching(AirCombatArchetypes.Formation).Where(f => f.IsLinkedToOwner(player) && f.HasSpawnPoints()).ToList();

        private static bool PointsOk(World w, string[] a)
        {
            int n = (int)Num(a, 0); World air = Air(w); bool all = true; float field = air.ACWorldGetMainUfo().AirCombatBattlefieldSize();
            foreach (string side in new[] { "xenonaut", "alien" })
                foreach (Entity f in FormationsOf(air, air.GetPlayer(Side(side))))
                {
                    var at = f.SpawnPoints().Select(p => p.Transformation().position).ToList(); float near = 99;
                    for (int i = 0; i < at.Count; i++) for (int k = 0; k < i; k++) near = Math.Min(near, Vector3.Distance(at[i], at[k]));
                    bool ok = at.Count == n && near >= Points.APART && at.All(p => Math.Abs(p.x) < field && Math.Abs(p.z) < field); all &= ok;
                    Say($"{side} {f.Name().value}: {at.Count} places, closest {near:0.0}, {string.Join(" ", at.Select(p => $"({p.x:0.0},{p.z:0.0})"))}, field {field}: {(ok ? "ok" : "WRONG")}");
                }
            return all;
        }

        private static void Formations(World w, string[] a)
        {
            World air = Air(w); if (air.GetSystem<ACLogicSystem>().StateMachine.State != ACStates.Deploy) throw No("formations can only be chosen before the fight");
            foreach (Entity f in FormationsOf(air, air.GetPlayer(XenonautsConstants.Players.XENONAUT)))
            {
                f.AddSelected(true);
                var at = Planes(w, "xenonaut").Select(p => p.Transformation().position).ToList();
                if (at.Select(p => $"{p.x:0.0},{p.z:0.0}").Distinct().Count() != at.Count) throw No($"{f.Name().value}: two aircraft on one place");
                Say($"formation {f.Name().value}: " + string.Join(" ", at.Select(p => $"({p.x:0.0},{p.z:0.0})")));
            }
        }
    }
}
