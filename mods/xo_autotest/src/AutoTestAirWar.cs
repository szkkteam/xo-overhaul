using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Content;
using Common.Content.DataStructures;
using Common.Components;
using Common.FSM.Events;
using Common.Mechanics.Factions;
using Common.RPG;
using Common.UI.DataStructures;
using Artitas.Systems;
using Common.Content.Lifecycle;
using Common.Systems;
using HarmonyLib;
using Strategy.Data;
using Strategy.Data.EntityEffects;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.AirCombat;
using Xenonauts.AirCombat.Abilities;
using Xenonauts.AirCombat.Factories;
using Xenonauts.AirCombat.Mechanics;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Item;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Events;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.Utils;
using Section = Common.Content.Lifecycle.IContentPackLifecycle.Section;

namespace XoAutoTest
{
    /// <summary>Commands aw.… for the air war scripts (w*.txt): one weapon's own hits, radar, patrols, the launch window, wings the campaign sent. Registers itself, no other file knows it.</summary>
    public sealed class AirWarTestMod : IContentPackLifecycle
    {
        private static bool Wanted => !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"));

        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (!Wanted) return;
            try
            {
                AirWar.Register();
                patcher.Patch(AccessTools.Method(typeof(ACProjectileAbility), "CreateProjectile") ?? throw new MissingMethodException("ACProjectileAbility.CreateProjectile"), postfix: new HarmonyMethod(typeof(Tally), nameof(Tally.FiredPost)));
                patcher.Patch(AccessTools.Method(typeof(ACDamageSystem), nameof(ACDamageSystem.ApplyDamage)) ?? throw new MissingMethodException("ACDamageSystem.ApplyDamage"), postfix: new HarmonyMethod(typeof(Tally), nameof(Tally.HitPost)));
                patcher.Patch(AccessTools.Method(typeof(ACAIBaseBehaviour), "TryCastAbilities") ?? throw new MissingMethodException("ACAIBaseBehaviour.TryCastAbilities"), postfix: new HarmonyMethod(typeof(Tally), nameof(Tally.AimPost)));
            }
            catch (Exception e) { L.Ex("BOOT airwar", e); }
        }
        public void Destroy() { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(Section section) => Enumerable.Empty<Common.Content.Descriptor>();
        public void OnWorldCreate(Section section, WeakReference<World> world)
        {
            if (!Wanted || !world.TryGetTarget(out World w)) return;
            try { if (section == Section.Strategy) w.RegisterSystem<AirWarWatch>(); }
            catch (Exception e) { L.Ex("BOOT airwar " + section, e); }
        }
        public void OnWorldDispose(Section section, WeakReference<World> world) { }
    }

    /// <summary>Per weapon and side, since the last `aw.forget`: rounds fired, what they hit, damage done. Counted where the game itself fires and hurts.</summary>
    internal static class Tally
    {
        internal sealed class Row { public int Fired, Choice, Aircraft, Missiles, Own; public float Harm; public readonly HashSet<Entity> Who = new HashSet<Entity>(); }
        internal static bool On; // from the first `aw.forget` of a script to its end, the other scripts are not watched
        internal static readonly SortedDictionary<string, Row> Rows = new SortedDictionary<string, Row>();
        private static Row Of(Entity weapon, Entity owner)
        {
            string key = (owner != null && owner.Equals(owner.World.GetPlayer(XenonautsConstants.Players.XENONAUT)) ? "ours/" : "alien/") + (weapon?.Name()?.value ?? "?");
            return Rows.TryGetValue(key, out var r) ? r : Rows[key] = new Row();
        }
        public static void FiredPost(AbilityState state)
        {
            if (!On) return;
            try
            {
                Entity plane = state.Source.Carrier().Value.InventorySlotOwner().Value; var r = Of(state.Source, plane.Owner().Value); r.Fired++;
                int reach = Reach(plane, state.Source); if (reach > 1) r.Choice++;
                if (state.Source.AirCombatAttackMode().Is(AirCombatAttackMode.RandomEnemy()) && r.Fired <= 40) L.Info("AIRWAR", state.Source.Name().value + " shot " + r.Fired + " at " + state.Target.Name().value + " #" + state.Target.ID + ", " + reach + " enemies in its reach");
            }
            catch (Exception e) { L.Ex("AIRWAR fired", e); }
        }
        internal static int Reach(Entity plane, Entity weapon) => !plane.HasGameObject() ? 0 : plane.GameObject().GetOrCacheComponent<Xenonauts.Strategy.Scripts.AirCombatAircraftDataBehaviour>().GetAllTargetsInFireRangeOfWeapon(weapon).Count(x => x.ACActorIsActive() && plane.IsHostileTo(x));
        internal static float Closest = float.MaxValue; // between one of ours and an enemy, both flying
        public static void AimPost(Entity aircraft)
        {
            if (!On) return;
            try
            {
                if (!aircraft.ACActorIsActive() || !aircraft.Owner().Value.Equals(aircraft.World.GetPlayer(XenonautsConstants.Players.XENONAUT))) return;
                var foe = Xenonauts.AirCombat.Core.ACCollisionSystem.GetDistanceSortedEnemies(aircraft).FirstOrDefault(); if (foe != null) Closest = Math.Min(Closest, Vector3.Distance(foe.Transformation().position, aircraft.Transformation().position));
            }
            catch (Exception e) { L.Ex("AIRWAR aim", e); }
        }
        public static void HitPost(Entity us, Entity them)
        {
            if (!On) return;
            try
            {
                var r = Of(us.HasController() ? us.Controller().Value : us, us.Owner().Value);
                if (!AirCombatArchetypes.Aircraft.Accepts(them)) { r.Missiles++; return; }
                if (them.Owner().Value.Equals(us.Owner().Value)) { r.Own++; return; }
                var row = them.AirCombatDamageHistory().Last(); r.Aircraft++; r.Harm += row.ArmorDamage + row.HealthDamage + row.ShieldDamage; r.Who.Add(them);
            }
            catch (Exception e) { L.Ex("AIRWAR hit", e); }
        }
        internal static string Text() => Rows.Count == 0 ? "nobody fired" : string.Join("; ", Rows.Select(k => $"{k.Key}: {k.Value.Fired} fired, {k.Value.Aircraft} hits on {k.Value.Who.Count} enemy aircraft for {k.Value.Harm:0}, {k.Value.Missiles} missiles shot down, {k.Value.Own} hits on own aircraft"));
    }

    /// <summary>Stops the geoscape on the very tick something holds, not half a second later (hours at full speed), and notes every wing the aliens had in the air.</summary>
    public sealed class AirWarWatch : Artitas.Systems.EventSystem
    {
        internal static Func<World, bool> Stop;
        private int _n;
        [Subscriber]
        public void OnTick(PostGeoscapeTickReport r)
        {
            try
            {
                if (Tally.On && ++_n % 12 == 0) AirWar.Note(World);
                if (Stop == null || !Stop(World)) return;
                Stop = null; Clock.Set(true, "aw"); World.HandleEvent(TimeControlCommand.Pause());
            }
            catch (Exception e) { Stop = null; L.Ex("AIRWAR tick", e); }
        }
    }

    internal static class AirWar
    {
        private static readonly HashSet<string> _windows = new HashSet<string>(), _wings = new HashSet<string>();
        private static float _trip; private static Vector3 _dir; private static Entity _site;
        private static List<string> _picked = new List<string>();
        private static string _step; private static DateTime _until;
        private static string _stage; private static float _stageAt; private static Entity _prey;

        private static UsageException No(string s) => new UsageException(s);
        private static void Say(string s) => L.Info("AIRWAR", s);
        private static string N(float x) => x.ToString("0.0", CultureInfo.InvariantCulture);
        private static bool Said(bool ok, string s) { Commands.Reason = s; Say(s + (ok ? ": yes" : ": NO")); return ok; }

        internal static void Register()
        {
            void C(string n, string h, Action<World, string[]> f) => Commands.Register(n, h, (w, a) => { if (n != "aw.forget" && n != "aw.tally") Commands.NeedStrategy(w); f(w, a); });
            void Q(string n, string h, Func<World, string[], bool> f) => Commands.RegisterCheck(n, h, f);

            // ---- the fight, weapon by weapon
            C("aw.forget", "the counts of the air fight, the windows and the wings seen start again at nothing", (w, a) => { Tally.On = true; Tally.Closest = float.MaxValue; Tally.Rows.Clear(); _windows.Clear(); _wings.Clear(); _stage = null; });
            C("aw.tally", "every weapon of the fight: rounds, hits, damage", (w, a) => Say(Tally.Text()));
            Q("aw.fired?", "<regex on ours/<weapon> or alien/<weapon>> <op> <n> rounds fired", (w, a) => Sum(a, r => r.Fired));
            Q("aw.hits?", "<regex> <op> <n> hits on enemy aircraft", (w, a) => Sum(a, r => r.Aircraft));
            Q("aw.missiles?", "<regex> <op> <n> enemy missiles destroyed by it", (w, a) => Sum(a, r => r.Missiles));
            Q("aw.own?", "<regex> <op> <n> hits on the shooter's own side", (w, a) => Sum(a, r => r.Own));
            Q("aw.harm?", "<regex> <op> <n> damage to enemy aircraft, health and plating", (w, a) => Sum(a, r => r.Harm));
            Q("aw.victims?", "<regex> <op> <n> different enemy aircraft hit", (w, a) => Sum(a, r => r.Who.Count));
            Q("aw.choice?", "<regex> <op> <n> rounds fired while two or more enemies were in reach of the weapon", (w, a) => Sum(a, r => r.Choice));
            Q("aw.closest?", "<op> <n> the nearest an enemy came to one of our flying aircraft since aw.forget", (w, a) => Said(Commands.Compare(Tally.Closest, a, 0), "the nearest enemy was " + N(Tally.Closest) + " away, asked " + a[0] + " " + a[1]));
            C("aw.tough", "<n> <health>: our n-th aircraft in the fight gets so much health, so that no volley ends the scene (air.keep repairs between two volleys only)", (w, a) =>
            {
                Entity x = Ours(w).ElementAtOrDefault((int)Commands.Num(a, 0) - 1) ?? throw No("no such aircraft");
                var hp = x.HitPoints().Copy(); hp.Maximum = Commands.Num(a, 1); hp.Value = hp.Maximum; x.Add(hp); Say(x.Name().value + " has " + N(x.HitPoints().Value) + " health now");
            });
            C("aw.guns", "on|off: every weapon of our aircraft may fire, or holds its fire, as the switch on its card", (w, a) =>
            {
                string on = Commands.Arg(a, 0); if (on != "on" && on != "off") throw No("on or off"); int n = 0;
                foreach (var g in Ours(w).SelectMany(x => x.ACUnitAllWeapons()).ToList()) { g.AddAirCombatFirePermission(on == "on"); n++; } Say(n + " weapons " + on);
            });
            Q("aw.reached?", "<regex on the weapon> <op> <n> enemies in the reach of one of our weapons now, the most of all", (w, a) =>
            {
                var re = Commands.Rx(Commands.Arg(a, 0)); int n = Ours(w).Where(x => x.ACActorIsActive()).SelectMany(x => x.ACUnitAllWeapons().Where(g => re.IsMatch(g.Name().value)).Select(g => Tally.Reach(x, g))).DefaultIfEmpty(0).Max();
                return Said(Commands.Compare(n, a, 1), n + " enemies in reach, asked " + a[1] + " " + a[2]);
            });
            C("aw.reach", "the reach of the airstrike as the mod ships it: its own @reset s8 leaves 13 behind before every script", (w, a) =>
            {
                var t = AccessTools.TypeByName("XoOverhaul.Strikes.AirSupportModule") ?? throw No("the mod has no AirSupportModule"); var near = AccessTools.Field(t, "Near");
                object was = near.GetValue(null); t.TypeInitializer.Invoke(null, null); Say("reach of the airstrike " + N((float)near.GetValue(null)) + " as shipped, was " + N((float)was));
            });
            C("aw.mount", "<item stem> <n> [<item stem> <n> ...] on the open hangar page: every weapon slot emptied, then each item into the first n free slots whose own list offers it", Mount);
            C("aw.hangar", "<type> <n>: the hangar page of our n-th aircraft of this type", (w, a) => { Entity x = w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(p => Is(p, Commands.Arg(a, 0))).ElementAtOrDefault((int)Commands.Num(a, 1, 1) - 1) ?? throw No("no such " + a[0]); Say("hangar page of " + x.Name().value); w.QueueTrigger(StrategyUITriggers.MoveTo, new HangaredAircraftParameters(x.HomeBase(), x), StrategyUIStates.AircraftOverview); });

            // ---- the geoscape
            Q("aw.run?", "<speed 1..3> patrol <type> | window <name[|name]> | minutes <n>: lets time pass and closes other windows until it holds, then the clock stands still. Only with until", Run);
            Q("aw.opened?", "<window> has opened by itself during aw.run? or aw.chase? since aw.forget", (w, a) => Said(_windows.Contains(Commands.Arg(a, 0)), "windows opened: " + (_windows.Count == 0 ? "none" : string.Join(", ", _windows)) + "; asked " + a[0]));
            C("aw.site", "<distance>|+<n beyond the last aw.trip>: a terror site on land in a fixed direction from the base", Site);
            C("aw.order", "site | before <n> | at <distance>: the map's own 'send aircraft' button, then a click on the site, on a point n before it as seen from the base, or on a point at that distance. Opens the launch window", Order);
            C("aw.trip", "<type>: remembers how far from the base this patrol stands", (w, a) => { _trip = Off(Squad(w, Commands.Arg(a, 0)).Position().value, Home(w)); Say("the " + a[0] + " stands " + N(_trip) + " from the base"); });
            Q("aw.off?", "<type> <op> <n> distance between this patrol and the site, as the airstrike measures it", (w, a) => { float d = Off(Squad(w, Commands.Arg(a, 0)).Position().value, SitePos(w)); return Said(Commands.Compare(d, a, 1), "the " + a[0] + " is " + N(d) + " from the site, asked " + a[1] + " " + a[2]); });
            Q("aw.pick?", "<type> <type> ... in the launch window: every chosen row clicked off, then one row per type clicked on; true when exactly these are chosen", Pick);
            Q("aw.chosen?", "<op> <n> aircraft chosen in the launch window", (w, a) => { int n = Chosen(w).Count; return Said(Commands.Compare(n, a, 0), n + " chosen: " + Names(Chosen(w))); });
            C("aw.row", "<type>: one click on the row of the first aircraft of this type that is not chosen", (w, a) => { Tap(Rows(w).FirstOrDefault(r => Is(r.Target.Aircraft, Commands.Arg(a, 0)) && !Chosen(w).Contains(r.Target.Aircraft)) ?? throw No("no row left for " + a[0])); Say("after the click: " + Names(Chosen(w))); });
            Q("aw.flies?", "one squadron holds exactly the aircraft of the last aw.pick?, by name, and all others are at the base", Flies);
            C("aw.dark", "<distance> [producer]: a UFO nobody has seen, that far beyond our patrol as seen from the base (the same one is put back there when it exists)", Dark);
            Q("aw.seen?", "the UFO of aw.dark is on our radar", (w, a) => { var d = Prey(w).DetectionState(); return Said(d.isDetected, "the UFO is " + N(Off(Prey(w).Position().value, Home(w))) + " from the base, " + string.Join(", ", Squads(w).Select(s => N(Off(s.Position().value, Prey(w).Position().value)) + " from " + Names(Members(s)))) + "; on the radar: " + d.isDetected); });
            Q("aw.radar?", "<type> <op> <n> radar range of the squadron with this aircraft in the air", (w, a) => { var s = Squad(w, Commands.Arg(a, 0)).DetectionStrategy().value as Xenonauts.Strategy.Components.Radar.ProximityDetectionStrategy ?? throw No("no radar"); return Said(s.IsActive && Commands.Compare(s.DetectionRange, a, 1), "radar of the " + a[0] + ": " + N(s.DetectionRange) + (s.IsActive ? "" : ", switched off")); });
            C("aw.hunters", "<definition> <distance>: the wing of this mission file starts that far from our patrol; it has to find us by itself", Hunters);
            Q("aw.apart?", "<op> <n> distance between our nearest squadron and the wing of aw.dark or aw.hunters", (w, a) => { float d = Squads(w).Min(s => Off(s.Position().value, Prey(w).Position().value)); return Said(Commands.Compare(d, a, 0), "the wing is " + N(d) + " away"); });

            // ---- wings of the campaign
            Q("aw.chase?", "<n> [regex]: waits for a wing of n or more that the campaign sent and we see (regex on its description), opens it on the map, presses intercept and launch, flies until the interception window. Lost ones: the next. Only with until", Chase);
            Q("aw.sent?", "<regex> a wing with this description was in the air since aw.forget", (w, a) => { var re = Commands.Rx(Commands.Arg(a, 0)); return Said(_wings.Any(x => re.IsMatch(x)), _wings.Count + " kinds of wings seen: " + string.Join("; ", _wings)); });
            Q("aw.fight?", "the air fight has opened; says yes to the question about a wreck in the sea. Use with until after air.fight", (w, a) => { if (UiPilot.DialogOpen(w)) UiPilot.Tick(w); return Said(Game.StrategyUi(w) == StrategyUIStates.AirCombat, "open is " + Game.StrategyUi(w)); });
            Q("aw.window?", "<name[|name]> is open", (w, a) => { string s = Game.StrategyUi(w).ToString(); return Said(Commands.Arg(a, 0).Split('|').Contains(s), "open is " + s); });
            Commands.All["@reset airwar"] = new Action<World, string[]>((w, a) => { Tally.On = false; Tally.Rows.Clear(); _windows.Clear(); _wings.Clear(); AirWarWatch.Stop = null; _step = null; _stage = null; _prey = _site = null; _dir = Vector3.zero; _trip = 0; _picked.Clear(); });
        }

        // ---- small things
        private static List<Entity> Ours(World w)
        {
            var driver = AccessTools.Field(typeof(AirCombatDriverSystem), "_acDriver").GetValue(w.GetSystem<AirCombatDriverSystem>()); var air = (driver == null ? null : AccessTools.Field(driver.GetType(), "_acWorld")?.GetValue(driver)) as World ?? throw No("no fight is running");
            Entity us = air.GetPlayer(XenonautsConstants.Players.XENONAUT); return air.FindAllEntitiesMatching(AirCombatArchetypes.Aircraft).Where(p => p.IsLinkedToOwner(us)).ToList();
        }
        private static bool Sum(string[] a, Func<Tally.Row, float> f)
        {
            var re = Commands.Rx(Commands.Arg(a, 0)); float n = Tally.Rows.Where(k => re.IsMatch(k.Key)).Sum(k => f(k.Value));
            return Said(Commands.Compare(n, a, 1), a[0] + ": " + N(n) + ", asked " + a[1] + " " + a[2] + " (" + Tally.Text() + ")");
        }
        private static float Off(Vector3 a, Vector3 b) => GeoscapeNavigationSystem.DistanceToTarget(a, b).magnitude;
        private static Vector3 Home(World w) => (Game.FirstBase(w) ?? throw No("no base")).Position().value;
        private static bool Is(Entity plane, string type) => string.Equals(plane.XenonautAircraftType()?.value, type, StringComparison.OrdinalIgnoreCase);
        private static List<Entity> Members(Entity squad) => squad.SquadronMembers().ToList();
        private static string Names(IEnumerable<Entity> planes) { var l = planes.Select(x => x.Name().value).ToList(); return l.Count == 0 ? "none" : string.Join(" + ", l); }
        private static List<Entity> Squads(World w) => w.GetSystem<XenonautSquadronSystem>().GetSquadrons().Where(s => s.IsAlive() && s.HasPosition() && s.HasSquadronMembers()).ToList();
        private static Entity Squad(World w, string type) => Squads(w).FirstOrDefault(s => Members(s).Any(m => Is(m, type))) ?? throw No("no " + type + " in the air");
        private static void Press(Button b) { if (!UiPilot.Click(b)) throw No("the button cannot be pressed: " + (b == null ? "none" : b.name)); }
        private static T Window<T>(World w) where T : class => UiPilot.StrategyElement(w, Game.StrategyUi(w) ?? throw No("no window")) as T ?? throw No("open is " + Game.StrategyUi(w) + ", not " + typeof(T).Name);
        private static void Go(World w, int speed) { Clock.Set(false, "aw"); w.HandleEvent(TimeControlCommand.SetSpeedTo(speed)); w.HandleEvent(TimeControlCommand.Resume(true)); }
        private static void Halt(World w) { AirWarWatch.Stop = null; Clock.Set(true, "aw"); }

        private static List<Entity> AlienWings(World w) => w.FindAllEntitiesMatching(StrategyAircraftArchetypes.AlienSquadron).Where(s => s.IsAlive() && s.HasPosition() && s.HasSquadronMembers() && s.HasParticipatingMission()).ToList();
        private static string Describe(Entity wing)
        {
            string what = "?"; try { what = wing.ParticipatingMission().Value.Mission().value.GetType().Name; } catch { }
            return what + ": " + string.Join(" + ", Members(wing).Select(x => x.UFOType()?.value + " [" + string.Join(", ", x.ACUnitAllWeapons().Select(g => g.Name()?.value)) + "]"));
        }
        internal static void Note(World w)
        {
            foreach (Entity s in AlienWings(w)) { string d = Describe(s); if (_wings.Add(d)) Say("a wing of the aliens on " + Game.Now(w).ToString("yyyy-MM-dd HH:mm") + ": " + d); }
        }

        private static void Mount(World w, string[] a)
        {
            var page = UnityEngine.Object.FindObjectOfType<global::Strategy.UI.Components.XenonautAircraftController>() ?? throw No("no aircraft page is open");
            var slots = page.Target.GetSlots(AircraftSlots.Hardpoint()).Where(h => h.HardpointType().Is(DataLoadedEnums.HardpointType.Weapon())).ToList(); var sys = w.GetSystem<AircraftInventorySystem>(); var swap = Traverse.Create(page);
            if (a.Length < 2) throw No("<item stem> <n>");
            Entity Offer(Entity slot, System.Text.RegularExpressions.Regex x) => sys.GetAircraftEquipmentAtBase(page.Target.HomeBase(), slot).FirstOrDefault(i => x.IsMatch(Gear.PathOf(i) ?? ""));
            void Swap(Entity slot, Entity item) => swap.Method("OnSwapEquipment", new[] { typeof(Entity), typeof(Entity), typeof(bool) }, new object[] { slot, item, true }).GetValue();
            foreach (var slot in slots) Swap(slot, Offer(slot, Commands.Rx("empty")) ?? throw No("a slot offers no way to empty it"));
            var free = slots.ToList(); string bad = null;
            for (int k = 0; k < a.Length; k += 2)
            {
                var re = Commands.Rx("(^|/)" + a[k] + "(\\.json)?$"); int want = (int)Commands.Num(a, k + 1), done = 0;
                foreach (var slot in free.ToList()) { if (done == want) break; var item = Offer(slot, re); if (item == null) continue; Swap(slot, item); free.Remove(slot); done++; }
                if (done != want) bad = "only " + done + " of " + want + " slots offer " + a[k];
            }
            string now = string.Join(" | ", slots.Select(x => string.Join(", ", Gear.GetContentsOfInventorySlot(x).Select(Gear.PathOf))));
            Say(page.Target.Name().value + ": " + now);
            if (bad != null) throw No(bad);
        }

        // ---- time
        private static bool Run(World w, string[] a)
        {
            if (!Game.IsStrategy(w)) return false;
            int speed = (int)Commands.Num(a, 0); string what = Commands.Arg(a, 1), key = string.Join(" ", a), arg = Commands.Arg(a, 2);
            string ui = Game.StrategyUi(w).ToString(); if (UiPilot.InModal(w)) _windows.Add(ui);
            Func<World, bool> holds;
            switch (what)
            {
                case "patrol": holds = x => Squads(x).Any(s => s.IsOnMission<PatrolMission>() && Members(s).Any(m => Is(m, arg))); break;
                case "window": holds = null; if (arg.Split('|').Contains(ui)) { Halt(w); Say("the window " + ui + " is open, " + Game.Now(w).ToString("yyyy-MM-dd HH:mm")); return true; } break;
                case "minutes": if (_step != key) { _step = key; _until = Game.Now(w).AddMinutes(Commands.Num(a, 2)); } var end = _until; holds = x => Game.Now(x) >= end; break;
                default: throw No("patrol, window or minutes");
            }
            if (UiPilot.Tick(w)) { Commands.Reason = "a window is open: " + ui; return false; }
            if (holds != null && holds(w)) { Halt(w); _step = null; Say(what + " " + arg + " holds, " + Game.Now(w).ToString("yyyy-MM-dd HH:mm")); return true; }
            AirWarWatch.Stop = holds; Go(w, speed);
            Commands.Reason = "still waiting, " + Game.Now(w).ToString("yyyy-MM-dd HH:mm"); return false;
        }

        // ---- site and patrol
        private static Vector3 Direction(World w)
        {
            // land wherever a site may come to stand, and room on the map for a flight of 330
            var gps = w.GetSystem<GeoscapePositioningSystem>(); Vector3 home = Home(w); float best = -1; Vector3 dir = Vector3.right;
            for (int deg = 0; deg < 360; deg += 5)
            {
                var d = new Vector3(Mathf.Cos(deg * Mathf.Deg2Rad), Mathf.Sin(deg * Mathf.Deg2Rad), 0); float y = home.y + d.y * 330; if (y < 60 || y > StrategyConstants.GEOSCAPE_DIMENSIONS.y - 60) continue;
                int good = 0; foreach (int r in new[] { 95, 100, 105, 110, 115, 120, 125, 160 }) { Vector2 p = Wrap(home + d * r); if (gps.GetLegal(p) && !gps.GetBiome(p).Is(Biome.Ocean())) good++; }
                if (good > best) { best = good; dir = d; }
            }
            Say("direction " + dir + ", land on " + best + " of 8 places"); return dir;
        }
        private static Vector3 Wrap(Vector3 p) { float x = StrategyConstants.GEOSCAPE_DIMENSIONS.x; p.x = (p.x % x + x) % x; return p; }
        private static Vector3 Point(World w, float dist) { if (_dir == Vector3.zero) _dir = Direction(w); return Wrap(Home(w) + _dir * dist); }
        private static float Dist(string s) => s.StartsWith("+") ? (_trip > 0 ? _trip : throw No("no aw.trip before")) + Commands.Num(new[] { s.Substring(1) }, 0) : Commands.Num(new[] { s }, 0);

        private static Entity Mission(World w) => Missions.OnMap(w).FirstOrDefault(m => _site != null && m.Equals(_site)) ?? throw No("the site is gone, use aw.site");
        private static Vector3 SitePos(World w) => (Mission(w).Mission().value as IMissionWithPositionContext).GetPosition().Value;

        private static void Site(World w, string[] a)
        {
            float dist = Dist(Commands.Arg(a, 0));
            var def = (AlienGroundMissionDefinition)AssetReference.Asset<MissionDefinition>(Missions.DEFAULT, GameScreens.Strategy).Get().Copy();
            def.SpawnRule = MissionSpawnRule.TargetPosition(Point(w, dist)); def.IsDetected = true;
            def.Initialize(w); _site = def.CreateInstance(w, Reference.Live((MissionDefinition)def), Optional<Entity>.None); _site.Mission().Start();
            Say("terror site " + N(Off(SitePos(w), Home(w))) + " from the base, asked " + N(dist));
            if (Math.Abs(Off(SitePos(w), Home(w)) - dist) > 0.5f) throw No("the site is not where it was asked for");
        }

        private static void Order(World w, string[] a)
        {
            string how = Commands.Arg(a, 0); Entity target;
            var main = UiPilot.StrategyElement(w, StrategyUIStates.GeoscapeMain) as GeoscapeMainElement;
            if (Game.StrategyUi(w) != StrategyUIStates.GeoscapeMain || main == null) throw No("the map is not free, open is " + Game.StrategyUi(w));
            if (!main.selectTargetToggle.IsInteractable()) throw No("the map's 'send aircraft' button is switched off");
            if (how == "site") target = (Mission(w).Mission().value as IMissionWithGeoscapeIconActivity ?? throw No("this site has no icon")).GetGeoscapeIconActivity();
            else
            {
                Vector3 p = how == "before" ? Point(w, Off(SitePos(w), Home(w)) - Commands.Num(a, 1)) : how == "at" ? Point(w, Dist(Commands.Arg(a, 1))) : throw No("site, before or at");
                target = w.GetSystem<WaypointSystem>().CreateWaypoint(p).Create(w);
                Say("a point " + N(Off(p, Home(w))) + " from the base" + (_site != null && Missions.OnMap(w).Contains(_site) ? ", " + N(Off(p, SitePos(w))) + " from the site" : ""));
            }
            // the toggle's listener hands the map a callback that opens the launch window; the same callback gets the target, as after a click (GeoscapeSelectTargetElement.HandleMouseClick)
            main.selectTargetToggle.isOn = true;
            w.QueueTask(delegate
            {
                try
                {
                    var el = Window<GeoscapeSelectTargetElement>(w); var chosen = Traverse.Create(el).Property("Params").GetValue<GeoscapeSelectTargetElement.Parameters>() ?? throw No("the map does not wait for a target");
                    w.QueueTrigger(StrategyUITriggers.Hide); chosen.OnTargetSelected(target);
                }
                catch (Exception e) { L.Ex("AIRWAR order", e); }
            }, 0.5f);
        }

        // ---- the launch window
        private static List<ACMissionStagingSquadronRowController> Rows(World w) => Traverse.Create(Window<AirLaunchControlElement>(w)).Field("_rows").GetValue<List<ACMissionStagingSquadronRowController>>();
        private static List<Entity> Chosen(World w) => Traverse.Create(Window<AirLaunchControlElement>(w)).Field("_selectedAircraft").GetValue<List<Entity>>().ToList();
        private static void Tap(ACMissionStagingSquadronRowController row)
        {
            if (!row.rowToggle.IsActive() || !row.rowToggle.IsInteractable()) throw No("the row cannot be clicked: " + row.Target.Aircraft.Name().value);
            row.rowToggle.OnPointerClick(new PointerEventData(UnityEngine.EventSystems.EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
        }
        private static bool Pick(World w, string[] a)
        {
            foreach (var r in Rows(w).Where(r => r.rowToggle.isOn).ToList()) Tap(r);
            if (Chosen(w).Count != 0) return Said(false, "still chosen after every row was clicked off: " + Names(Chosen(w)));
            var want = new List<Entity>();
            foreach (string type in a)
            {
                // the last fitting row, so that nobody gets the five the window would take by itself
                var row = Rows(w).LastOrDefault(r => Is(r.Target.Aircraft, type) && !want.Contains(r.Target.Aircraft)) ?? throw No("no row left for " + type);
                Tap(row); want.Add(row.Target.Aircraft);
            }
            var have = Chosen(w); _picked = want.Select(x => x.Name().value).ToList();
            var on = Rows(w).Where(r => r.rowToggle.isOn).Select(r => r.Target.Aircraft).ToList();
            return Said(have.Count == want.Count && want.All(have.Contains) && on.Count == want.Count && on.All(want.Contains), "of " + Rows(w).Count + " rows clicked " + Names(want) + "; chosen " + Names(have) + "; rows lit " + Names(on));
        }
        private static bool Flies(World w, string[] a)
        {
            var all = Squads(w); var up = all.SelectMany(Members).Select(x => x.Name().value).ToList();
            return Said(_picked.Count > 0 && all.Count == 1 && up.Count == _picked.Count && _picked.All(up.Contains), all.Count + " squadron(s) in the air: " + string.Join("; ", all.Select(s => Names(Members(s)))) + "; picked " + string.Join(" + ", _picked));
        }

        // ---- wings of our own making, seen by nobody
        private static Entity Prey(World w) => _prey != null && _prey.IsAlive() && _prey.World == w ? _prey : throw No("the wing is gone");
        private static Vector3 Beyond(World w, float dist) { Vector3 at = Squads(w).OrderByDescending(s => Off(s.Position().value, Home(w))).First().Position().value; if (_dir == Vector3.zero) _dir = Direction(w); return Wrap(at + _dir * dist); }
        private static Entity Send(World w, AlienAirMissionDefinition def, Vector3 at)
        {
            def.SpawnRule = MissionSpawnRule.TargetPosition(at); def.IsDetected = false; def.IsDetectionPermanent = false; def.IsDetectionSticky = false; def.Initialize(w);
            Entity m = def.CreateInstance(w, Reference.Live((MissionDefinition)def), Optional<Entity>.None); m.Mission().Start();
            return _prey = m.MissionParticipants().Single();
        }
        private static void Dark(World w, string[] a)
        {
            float d = Commands.Num(a, 0); Vector3 at = Beyond(w, d);
            if (_prey != null && _prey.IsAlive() && _prey.World == w) { _prey.AddPosition(at); Say("the same UFO, back at " + N(d) + " from our patrol, on the radar: " + _prey.DetectionState().isDetected); return; }
            var wing = new AlienSquadronProducer { value = new List<IReference<ITemplateProducer>> { AssetReference.Asset<ITemplateProducer>(Commands.Arg(a, 1, "destroyer^psyon"), GameScreens.Strategy) } };
            var table = new PlayerSpawnTable(); table.value[XenonautsConstants.Players.ALIEN] = Reference.Live<ITemplateProducer>(wing);
            var def = (UFOMissionDefinition)AssetReference.Asset<MissionDefinition>("ufo/ufo^ground_attack_destroyer", GameScreens.Strategy).Get().Copy();
            def.Participants = Reference.Live(table).AsOptional<IReference<PlayerSpawnTable>>(); def.LandChance = 0;
            Send(w, def, at); Say("a UFO " + N(d) + " from our patrol and " + N(Off(at, Home(w))) + " from the base: " + Describe(_prey));
        }
        private static void Hunters(World w, string[] a)
        {
            float d = Commands.Num(a, 1); Vector3 at = Beyond(w, d);
            var def = (AirSuperiorityMissionDefinition)AssetReference.Asset<MissionDefinition>(Commands.Arg(a, 0), GameScreens.Strategy).Get().Copy();
            Send(w, def, at); Say(a[0] + " starts " + N(d) + " from our patrol: " + Describe(_prey) + ", looks for us within " + N(def.DetectionRange));
        }

        // ---- wings of the campaign, through the game's own windows
        private static void Stage(string s) { _stage = s; _stageAt = Time.realtimeSinceStartup; }
        private static bool Chase(World w, string[] a)
        {
            if (!Game.IsStrategy(w)) return false;
            int n = (int)Commands.Num(a, 0); var re = Commands.Rx(Commands.Arg(a, 1, ".")); var ui = Game.StrategyUi(w); float since = Time.realtimeSinceStartup - _stageAt;
            if (UiPilot.InModal(w)) _windows.Add(ui.ToString());
            bool gone = _prey == null || !_prey.IsAlive() || _prey.World != w;
            Commands.Reason = "stage " + (_stage ?? "waiting for a wing") + ", " + Game.Now(w).ToString("yyyy-MM-dd HH:mm") + ", wings seen: " + string.Join("; ", _wings);
            void Again(string why) { Say("start again: " + why); _stage = null; _prey = null; }
            switch (_stage)
            {
                case null:
                    if (UiPilot.Tick(w)) return false;
                    var home = w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => x.DropshipIdentifier().Is(DropshipIdentifier.None()) && x.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Grounded) && x.Fuel().Value > x.Fuel().Maximum * 0.9f && x.HitPoints().Value > x.HitPoints().Maximum * 0.9f).ToList();
                    Func<World, Entity> find = x => AlienWings(x).FirstOrDefault(s => s.DetectionState().isDetected && Members(s).Count >= n && re.IsMatch(Describe(s)) && Off(s.Position().value, Home(x)) < 260 && s.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Airborne));
                    Entity wing = home.Count >= 2 ? find(w) : null;
                    if (wing == null) { bool ready = home.Count >= 2; AirWarWatch.Stop = x => ready && find(x) != null; Go(w, ready ? 2 : 3); return false; }
                    Halt(w); _prey = wing; Say("the campaign sent " + wing.Name().value + ", " + Describe(wing) + ", " + N(Off(wing.Position().value, Home(w))) + " from the base; at home " + Names(home));
                    w.QueueTrigger(StrategyUITriggers.ShowModal, new AirUFOInfoElement.Parameters(wing), StrategyUIStates.AirUFOInfo, StrategyUISystem.ShowModalParameters.Default()); Stage("info"); return false;
                case "info":
                    if (gone) { Again("the wing is gone"); return false; }
                    if (ui == StrategyUIStates.AirUFOInfo && since > 1) { Press(Window<AirUFOInfoElement>(w).interceptButton); Say("intercept pressed"); Stage("launch"); }
                    else if (since > 15) Again("its window does not open, open is " + ui);
                    return false;
                case "launch":
                    if (ui == StrategyUIStates.AirLaunchControl && since > 1)
                    {
                        var c = Chosen(w); if (c.Count == 0) throw No("the launch window chose nobody");
                        _picked = c.Select(x => x.Name().value).ToList(); Say("the launch window chose " + Names(c)); Press(Window<AirLaunchControlElement>(w).launchButton); Stage("flight");
                    }
                    else if (since > 15) Again("the launch window does not open, open is " + ui);
                    return false;
                default:
                    if (ui == StrategyUIStates.AirUFOIntercepted) { Halt(w); Say("intercepted after " + N(since) + " s"); _stage = null; return true; }
                    if (since < 1.5f || UiPilot.Tick(w)) return false;
                    if (gone || !Squads(w).Any(s => Members(s).Any(m => _picked.Contains(m.Name().value)))) { Again(gone ? "the wing left before we reached it" : "our squadron is home again"); return false; }
                    if (since > 20) { foreach (var s in Squads(w).Where(s => Members(s).Any(m => _picked.Contains(m.Name().value)))) XenonautSquadronSystem.MoveTo(s, s.HomeBase()); Again("no interception in 20 seconds, sent home"); return false; }
                    AirWarWatch.Stop = null; Go(w, 1); return false;
            }
        }
    }
}
