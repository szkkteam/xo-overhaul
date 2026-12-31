using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Events;
using Common.Mechanics.Factions;
using Common.Scripts;
using Common.Systems;
using Common.Taxonomies;
using Common.Util;
using HarmonyLib;
using Strategy.Components.Aircraft;
using Strategy.Data.Missions.General;
using Strategy.Systems;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.GameOvers;
using Xenonauts.Common.Systems;
using Xenonauts.Common.UI.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Events;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.UI.Components.AirCombat;
using Xenonauts.UI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Puts the commands `mm.*` (MissionSteps) into the shared dictionary. The game starts every lifecycle class of a DLL, so no other file has to know this one.</summary>
    public sealed class MissionStepsMod : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { MissionSteps.Register(); } catch (Exception e) { L.Ex("BOOT mission steps", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    /// <summary>
    /// Missions the way a player gets into them and out of them: the attack on a base, the windows from the site to the start, the result window, the wreck of a dropship,
    /// the end of the campaign, and what a save keeps in the middle of a fight. Used by tools/harness/scripts/n*.txt.
    /// </summary>
    internal static class MissionSteps
    {
        private static World _old;                                             // mm.here
        private static Entity _site;                                           // mm.new
        private static string _where; private static float _beat, _speedAt, _tubesAt;    // mm.see?
        private static readonly HashSet<Guid> _men = new HashSet<Guid>();      // mm.men
        private static readonly Dictionary<string, float> _gear = new Dictionary<string, float>();
        private static int _crew = -1;                                         // mm.crew
        private static List<string> _snap;                                     // mm.snap
        private static World _outWorld; private static string _outSide; private static float _outAt;    // mm.out?
        private static List<(Entity who, Address from)> _outLeft; private static readonly List<(Entity who, Address from)> _outGone = new List<(Entity, Address)>();

        private static void Reset() { _old = null; _site = null; _where = null; _beat = _speedAt = _tubesAt = 0; _men.Clear(); _gear.Clear(); _crew = -1; _snap = null; _outWorld = null; _outAt = 0; _outGone.Clear(); }

        internal static void Register()
        {
            All["@reset mm"] = new Action<World, string[]>((w, a) => Reset());

            // ---- windows
            RegisterCheck("mm.see?", "STATE  until 300 mm.see? X: lets the time run and answers every other window until X is on the screen (StrategyUIStates name, gc:<GroundCombatUIState>, or a page of the campaign's end: Cinematic GameOverMain GameOverStats Credits)", (w, a) => See(w, Arg(a, 0)));
            Commands.Register("mm.press", "FIELD [right] a real click on this button of the window on the screen (on a man's page in the armoury also the buttons of its frame, acceptButton)", (w, a) => Press(w, Arg(a, 0), Arg(a, 1, "left") == "right"));
            RegisterCheck("mm.dialog?", "<regex> a message box is open whose text matches", (w, a) => { string s = UiPilot.DialogOpen(w) ? Words(Top(w) as Component) : null; if (s != null) L.Info("CHECK", "message box: " + s); return s != null && Rx(Arg(a, 0)).IsMatch(s); });
            Commands.Register("mm.answer", "accept|cancel|0|1 the button of the open message box", (w, a) =>
            {
                if (!UiPilot.DialogOpen(w)) throw new UsageException("no message box is open");
                string k = Arg(a, 0); Taxonomy t = k == "accept" ? DialogSystem.ACCEPT : k == "cancel" ? DialogSystem.CANCEL : DialogSystem.OPTION + k; var top = Top(w);
                if (!top.CanResolve(t) || !top.Resolve(t)) throw new UsageException("the message box has no answer " + k + ": " + Words(top as Component));
            });
            RegisterCheck("mm.text?", "<regex> the texts of the window on the screen match", (w, a) => { string s = Words(Window(w) as Component); L.Info("CHECK", Where(w) + ": " + s); return Rx(Arg(a, 0)).IsMatch(s); });
            RegisterCheck("mm.field?", "FIELD <regex> this text of the window on the screen", (w, a) => { string s = Text(Window(w), Arg(a, 0)); L.Info("CHECK", a[0] + " = \"" + s + "\""); return Rx(Arg(a, 1)).IsMatch(s ?? ""); });
            RegisterCheck("mm.filled?", "FIELD.. each of these texts of the window is there and no placeholder", (w, a) =>
            {
                object el = Window(w); bool ok = a.Length > 0;
                foreach (string f in a) { string s = Text(el, f); bool good = !string.IsNullOrWhiteSpace(s) && !Regex.IsMatch(s, @"\{\d|MISSING|Missing Translation|^[A-Z0-9]+(_[A-Z0-9]+)+$|NaN"); ok &= good; L.Info("CHECK", f + " = \"" + s + "\"" + (good ? "" : "  <- NOT A TEXT")); }
                return ok;
            });

            // ---- from the geoscape into a mission
            Commands.Register("mm.new", "<definition or regex over the map> a mission site; the clock runs on", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0)); _site = Missions.OnMap(w).FirstOrDefault(m => re.IsMatch(m.Mission().GetRawDefinition().ToString())) ?? Missions.Create(w, a[0]);
                L.Info("MISSION", "site: " + _site.Mission().GetRawDefinition());
            });
            Commands.Register("mm.open", "the player's click on the site of mm.new", (w, a) =>
            {
                Entity icon = Icon();
                if (!icon.CanTriggerGeoscapeInteractStateMachine(GeoscapeInteractStateMachineComponent.Triggers.Interact)) throw new UsageException("the site cannot be clicked now");
                icon.TriggerGeoscapeInteractStateMachine(GeoscapeInteractStateMachineComponent.Triggers.Interact);
            });
            Commands.Register("mm.pick", "TYPE in the launch window the row of this dropship (Skyhawk, Dragonfly, Pegasus), nothing else", (w, a) =>
            {
                var el = Window(w) as AirLaunchControlElement ?? throw new UsageException("the launch window is not open, but " + Where(w));
                var rows = Traverse.Create(el).Field("_rows").GetValue<List<ACMissionStagingSquadronRowController>>(); var row = rows.FirstOrDefault(r => Type(r.Target.Aircraft, Arg(a, 0))) ?? throw new UsageException("no row for a " + a[0]);
                foreach (var r in rows) if (r != row && r.rowToggle.isOn) r.rowToggle.isOn = false;
                if (!row.rowToggle.isOn) row.rowToggle.isOn = true;
                var chosen = Traverse.Create(el).Field("_selectedAircraft").GetValue<List<Entity>>(); if (chosen.Count != 1 || chosen[0] != row.Target.Aircraft) throw new UsageException(chosen.Count + " aircraft chosen");
            });
            Commands.Register("mm.fly", "TYPE sends this dropship to the site of mm.new, as the launch window does with it", (w, a) =>
            {
                Entity ship = Ship(w, Arg(a, 0)), to = Icon(); var l = new List<Entity> { ship }; var can = AlienGroundMission.OnCanLaunch(l, to); if (can.Failed) throw new UsageException("the game refuses the launch: " + can);
                AlienGroundMission.OnLaunch(l, to); L.Info("MISSION", a[0] + " flies with " + StrikeTeamSystem.GetMembersOfStrikeTeam(ship).Count() + " aboard");
            });
            Commands.Register("mm.raid", "<definition of a retaliation> [crew regex] a UFO flies against the first base, by the game's own mission: flight, air defence, window, armoury, fight", Raid);
            Commands.Register("mm.crew", "in the armoury before the defence of a base: remember how many aliens landed", (w, a) =>
            {
                NeedStrategy(w); Entity me = Game.Player(w); var m = w.GetSystem<MissionSystem>().GetMissions().FirstOrDefault(x => x.HasMission() && x.Mission().Is<XenonautBaseMission>()) ?? throw new UsageException("nobody attacks a base");
                _crew = m.HasMissionCombatants() ? m.MissionCombatants().Count(x => !x.IsLinkedToOwner(me)) : 0;
                L.Info("MISSION", "aliens that landed: " + _crew); if (_crew < 1) throw new UsageException("no aliens in this mission");
            });
            RegisterCheck("mm.crew?", "every alien counted by mm.crew was placed in this mission", (w, a) => { if (_crew < 1) throw new UsageException("mm.crew first"); L.Info("MISSION", Crews.Placed(w, "alien").Count + " aliens placed of " + _crew + " that landed"); return Compare(Crews.Placed(w, "alien").Count, new[] { ">=", _crew.ToString() }, 0); });
            RegisterCheck("mm.bases?", "<op> <n> living bases of the player", (w, a) => { NeedStrategy(w); return Compare(w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().Count(), a, 0); });
            RegisterCheck("mm.map?", "<regex> <op> <n> missions of this kind on the geoscape", (w, a) => { NeedStrategy(w); var re = Rx(Arg(a, 0)); return Compare(Missions.OnMap(w).Count(m => re.IsMatch(m.Mission().GetRawDefinition().ToString()) || re.IsMatch(m.Mission().value.DefinitionType.Name)), a, 1); });

            // ---- dropships by type (seat, unseat and dress only know the first one)
            Commands.Register("mm.fill", "TYPE <n> puts free soldiers into the dropship of this type until n are aboard, as the armoury does", (w, a) =>
            {
                Entity ship = Ship(w, Arg(a, 0)), home = ship.HomeBase(); int n = (int)Num(a, 1); var sts = w.GetSystem<StrikeTeamSystem>();
                foreach (Entity e in HomeCrew.All(w).Where(e => !HomeCrew.Machine(e) && !e.HasAssignedStrikeTeamSlot()).ToList())
                {
                    if (StrikeTeamSystem.GetMembersOfStrikeTeam(ship).Count() >= n) break;
                    Entity seat = StrikeTeamSystem.GetEmptyStrikeTeamSlots(ship).FirstOrDefault(s => sts.CanAssignActorToStrikeTeamSlot(ship, s, e)); if (seat == null) continue;
                    sts.AssignActorToStrikeTeamSlot(e, seat, home, MainBaseSlots.Stores(), true, true);
                }
                int have = StrikeTeamSystem.GetMembersOfStrikeTeam(ship).Count(); L.Info("HOME", a[0] + ": " + have + " aboard, " + StrikeTeamSystem.GetEmptyStrikeTeamSlots(ship).Count() + " seats empty"); if (have != n) throw new UsageException(have + " aboard instead of " + n);
            });
            RegisterCheck("mm.aboard?", "TYPE <op> <n>", (w, a) => Compare(StrikeTeamSystem.GetMembersOfStrikeTeam(Ship(w, Arg(a, 0))).Count(), a, 1));
            RegisterCheck("mm.ship?", "TYPE <op> <n> dropships of this type the player owns", (w, a) => { NeedStrategy(w); return Compare(Ships(w, Arg(a, 0)).Count, a, 1); });
            Commands.Register("mm.dress", "TYPE last:<n>|first:<n> primary|secondary|armour <item> these men of the dropship, each as `cmd dress`", (w, a) =>
            {
                var men = StrikeTeamSystem.GetMembersOfStrikeTeam(Ship(w, Arg(a, 0))).Where(e => !HomeCrew.Machine(e)).ToList(); var k = Arg(a, 1).Split(':');
                if (k.Length != 2 || !int.TryParse(k[1], out int n) || n < 1 || n > men.Count || k[0] != "last" && k[0] != "first") throw new UsageException("last:<n> or first:<n>, there are " + men.Count + " men"); men = k[0] == "last" ? men.Skip(men.Count - n).ToList() : men.Take(n).ToList();
                foreach (var e in men) { string bad = Run("dress \"^" + Regex.Escape(Tac.UnitName(e)) + "$\" " + Arg(a, 2) + " " + Arg(a, 3)); if (bad != null) throw new UsageException(bad); }
            });

            // ---- who and what is at home
            Commands.Register("mm.men", "remember who of ours lives, for mm.lost? mm.away? mm.newmen?", (w, a) => { NeedStrategy(w); _men.Clear(); foreach (var e in HomeCrew.All(w)) _men.Add(e.Guid().value); L.Info("HOME", _men.Count + " soldiers and machines remembered"); });
            RegisterCheck("mm.lost?", "<op> <n> of the remembered ones who are dead, missing or gone", (w, a) =>
            {
                NeedStrategy(w); if (_men.Count == 0) throw new UsageException("mm.men first"); var alive = new HashSet<Guid>(HomeCrew.All(w).Select(e => e.Guid().value)); var ours = HomeCrew.Ours(w);
                var gone = _men.Where(g => !alive.Contains(g)).Select(g => { var e = ours.FirstOrDefault(x => x.Guid().value == g); return e == null ? "gone" : Tac.UnitName(e) + " " + HomeCrew.State(e); }).ToList();
                if (gone.Count > 0) L.Info("HOME", "lost: " + string.Join(", ", gone)); return Compare(gone.Count, a, 0);
            });
            RegisterCheck("mm.away?", "<op> <n> living men of ours who are not back at the base (Available or Recovering)", (w, a) =>
            {
                NeedStrategy(w); var l = HomeCrew.All(w).Where(e => e.HasActorAssignmentStateMachine() && !e.IsInActorAssignmentStateMachine(ActorAssignment.Available) && !e.IsInActorAssignmentStateMachine(ActorAssignment.Recovering)).ToList();
                if (l.Count > 0) L.Info("HOME", "away: " + string.Join(", ", l.Select(e => Tac.UnitName(e) + " " + HomeCrew.State(e)))); return Compare(l.Count, a, 0);
            });
            RegisterCheck("mm.newmen?", "<op> <n> living men of ours who were not there at mm.men", (w, a) => { NeedStrategy(w); var l = HomeCrew.All(w).Where(e => !_men.Contains(e.Guid().value)).ToList(); L.Info("HOME", "new: " + string.Join(", ", l.Select(e => Tac.UnitName(e) + " " + HomeCrew.State(e)))); return Compare(l.Count, a, 0); });
            Commands.Register("mm.gear", "<regex> remember how many of these things lie in the stores or are worn at home", (w, a) => { float n = GearSum(w, Arg(a, 0), out string s); if (n <= 0 || float.IsInfinity(n)) throw new UsageException(a[0] + ": " + s + ", nothing that can be counted"); _gear[a[0]] = n; L.Info("HOME", a[0] + ": " + s); });
            RegisterCheck("mm.gear?", "<regex> <op> as many as at mm.gear", (w, a) => { if (!_gear.TryGetValue(Arg(a, 0), out float was)) throw new UsageException("mm.gear " + a[0] + " first"); float n = GearSum(w, a[0], out string s); L.Info("HOME", a[0] + ": " + s + ", before " + was); return Compare(n, new[] { Arg(a, 1), was.ToString(System.Globalization.CultureInfo.InvariantCulture) }, 0); });
            RegisterCheck("mm.wreck?", "<op> <n> soldiers in the team of the wreck on the geoscape", (w, a) =>
            {
                NeedStrategy(w); var m = w.GetSystem<MissionSystem>().GetMissions().FirstOrDefault(x => x.HasMission() && x.Mission().Is<WreckageSiteMission>()); if (m == null) { Reason = "no wreck"; return false; }
                Entity team = m.Mission().As<WreckageSiteMission>().StrikeTeam; L.Info("HOME", "wreck: " + StrikeTeamSystem.GetMembersOfStrikeTeam(team).Count() + " in " + StrikeTeamSystem.GetStrikeTeamSlots(team).Count() + " seats"); return Compare(StrikeTeamSystem.GetMembersOfStrikeTeam(team).Count(), a, 0);
            });

            // ---- in the mission
            Commands.Register("mm.here", "remember this mission, for mm.next?", (w, a) => { NeedTactical(w); _old = w; });
            RegisterCheck("mm.next?", "until 400 mm.next?: the next mission of the chain is on and the player can act; answers every window on the way", (w, a) =>
            {
                if (Game.IsTactical(w) && w != _old && !Game.Transitioning && !Game.MissionOver && Game.TacticalUi(w) == GroundCombatUIState.PlayerControl) return true;
                Beat(w); UiPilot.Tick(w); Reason = "on the screen: " + Where(w); return false;
            });
            RegisterCheck("mm.out?", "<side> until 40 mm.out? soldier: everybody can walk away from where the side stands now, 4 tiles or more from every start, one after the other: who has a way is put there and leaves his tile free for the next. Then all stand again where they stood", Out);
            Commands.Register("mm.finish", "[species regex] every living enemy (of this species) dies, by owner: a man of ours under mind control lives. No victory by command, the game has to see it itself", (w, a) =>
            {
                NeedTactical(w); var re = Rx(Arg(a, 0, ".")); Entity me = Game.Player(w); var l = Foes(w).Where(u => re.IsMatch(Kind(u))).ToList(); if (l.Count == 0) throw new UsageException("no living enemy");
                Tac.Killed.Clear(); foreach (var u in l) { u.HitPointsToMinimum(); Tac.Killed.Add(u); } L.Info("TACTICAL", l.Count + " enemies killed: " + string.Join(", ", l.GroupBy(Kind).Select(g => g.Key + "=" + g.Count())));
            });
            RegisterCheck("mm.foes?", "<op> <n> [species regex] living enemies, by owner", (w, a) => { NeedTactical(w); var re = Rx(Arg(a, 2, ".")); return Compare(Foes(w).Count(u => re.IsMatch(Kind(u))), a, 0); });
            Commands.Register("mm.name", "<name> <species.rank regex> a living enemy of this kind gets a name", (w, a) => { NeedTactical(w); var re = Rx(Arg(a, 1)); var u = Foes(w).FirstOrDefault(x => re.IsMatch(Kind(x))) ?? throw new UsageException("no living " + a[1]); Tac.Name(Arg(a, 0), u); L.Info("TACTICAL", a[0] + " = " + Tac.Describe(u)); });
            Commands.Register("mm.tubes", "as many of ours as there are closed abduction tubes step beside them and open them, as the player's click does; then until 90 mm.opened?", Tubes);
            RegisterCheck("mm.tubes?", "closed|all <op> <n> abduction tubes", (w, a) => { NeedTactical(w); var l = AllTubes(w); return Compare(Arg(a, 0) == "all" ? l.Count : l.Count(Closed), a, 1); });
            RegisterCheck("mm.opened?", "until 90 mm.opened?: no closed tube is left; sends the next men when the first are done", (w, a) =>
            {
                NeedTactical(w); int left = AllTubes(w).Count(Closed); if (left == 0) return true;
                Beat(w); if (Time.realtimeSinceStartup > _tubesAt && !w.GetSystem<ActionSystem>().IsBusy) Tubes(w, a); Reason = left + " tubes closed"; return false;
            });
            Commands.Register("mm.fell", "UNIT after the shot at him: dead is good, else he dies now, with a warning that it was not the shot", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); if (!Tac.Alive(u)) { L.Info("TACTICAL", Tac.Describe(u) + " fell to the shot"); return; }
                L.Warn("TACTICAL", Tac.Describe(u) + " survived the shot and is killed by command"); u.HitPointsToMinimum();
            });
            Commands.Register("mm.snap", "remember everything a save has to keep: round, every unit with owner, controller, tile, health, TU, armour, gear, rounds, stun, suppression, morale; things on the ground", (w, a) => { NeedTactical(w); _snap = Snap(w); L.Info("NOTE", _snap.Count + " lines remembered"); });
            RegisterCheck("mm.same?", "[numbers to ignore: hp tu ..] all of it is the same as at mm.snap (after load)", (w, a) =>
            {
                NeedTactical(w); if (_snap == null) throw new UsageException("mm.snap first"); var now = Snap(w); var gone = Minus(_snap, now); var extra = Minus(now, _snap);
                foreach (var s in gone.Take(8)) L.Info("CHECK", "before: " + s); foreach (var s in extra.Take(8)) L.Info("CHECK", "after:  " + s);
                L.Info("CHECK", _snap.Count + " lines before, " + now.Count + " after, " + gone.Count + " differ"); Reason = gone.Count + " of " + _snap.Count + " lines differ"; return gone.Count == 0 && extra.Count == 0;
            });

            // ---- the result window
            RegisterCheck("mm.result?", "won|lost what the result window on the screen stands for", (w, a) =>
            {
                Entity m = Result(w); var o = (m.MissionResult().value as MissionCombatResult)?.Outcome as GroundCombatOutcome; L.Info("CHECK", "result window: " + Words(Window(w) as Component));
                return (o?.IsXenonautVictory() ?? false) == (Arg(a, 0) == "won");
            });
            RegisterCheck("mm.rows?", "<op> <n> soldiers listed in the result window", (w, a) => { Result(w); var c = Traverse.Create(Window(w)).Field("_combatantControllers").GetValue() as System.Collections.IEnumerable; return Compare(c.Cast<object>().Count(), a, 0); });
        }

        // ---- windows
        private static GroundCombatGameOverSystem Ending(World w) { try { return Game.IsTactical(w) && w.HasSystem<GroundCombatGameOverSystem>() ? w.GetSystem<GroundCombatGameOverSystem>() : null; } catch { return null; } }
        private static GameOverUIState? EndPage(World w) { try { var s = Ending(w)?.StateMachine.State; return s == null || s == GameOverUIState.Setup || s == GameOverUIState.Wait || s == GameOverUIState.Disposed ? null : s; } catch { return null; } }
        private static string Where(World w) => EndPage(w)?.ToString() ?? (Game.IsStrategy(w) ? Game.StrategyUi(w)?.ToString() ?? "?" : Game.IsTactical(w) ? "gc:" + Game.TacticalUi(w) : "?");
        private static object Window(World w)
        {
            var page = EndPage(w); if (page != null) return Ending(w).GetElement(page.Value);
            if (Game.IsStrategy(w)) return UiPilot.StrategyElement(w, w.GetSystem<StrategyUISystem>().StateMachine.State);
            return UiPilot.TacticalElement(w, Game.TacticalUi(w) ?? throw new UsageException("no window"));
        }
        private static IDialogBoxController Top(World w) => ((List<IDialogBoxController>)AccessTools.Field(typeof(DialogSystem), "_controllerStack").GetValue(w.GetSystem<DialogSystem>())).Last();
        private static string Words(Component c) => c == null ? "" : string.Join(" | ", c.GetComponentsInChildren<TMP_Text>(false).Select(t => t.text?.Replace("\n", " ").Trim()).Where(s => !string.IsNullOrEmpty(s)).Take(80));
        private static object Member(object el, string field)
        {
            if (el == null) throw new UsageException("no window is open");
            var f = AccessTools.Field(el.GetType(), field) ?? throw new UsageException(el.GetType().Name + " has no " + field); return f.GetValue(el);
        }
        private static string Text(object el, string field) => (Member(el, field) as TMP_Text ?? throw new UsageException(field + " is no text")).text;

        private static void Press(World w, string field, bool right)
        {
            object el = Window(w);
            // a man's page lies on top of the armoury, whose frame keeps the button that starts the mission: the player sees and clicks it there
            if (el is SoldierEditorElement && AccessTools.Field(el.GetType(), field) == null) el = UiPilot.StrategyElement(w, StrategyUIStates.Armory);
            var b = Member(el, field) as Button ?? throw new UsageException(field + " is no button");
            if (!b.IsActive() || !b.IsInteractable()) throw new UsageException("the button " + field + " of " + Where(w) + " cannot be pressed");
            L.Info("WINDOW", Where(w) + ": " + (right ? "right " : "") + "click on " + field);
            b.OnPointerClick(new PointerEventData(EventSystem.current) { button = right ? PointerEventData.InputButton.Right : PointerEventData.InputButton.Left, clickCount = 1 });
        }

        /// <summary>run.py takes silence for a hang, so a check that is asked again and again writes a line on every change and every 25 s.</summary>
        private static void Beat(World w)
        {
            string now = Where(w); float t = Time.realtimeSinceStartup;
            if (now == _where && t < _beat) return;
            _where = now; _beat = t + 25; L.Info("WINDOW", "on the screen: " + now + (Game.IsStrategy(w) ? ", " + Game.Now(w).ToString("yyyy-MM-dd HH:mm") : ""));
        }
        private static void Drive(World w)
        {
            if (Game.IsStrategy(w) && Game.StrategyUi(w) == StrategyUIStates.GeoscapeMain && !UiPilot.InModal(w) && !UiPilot.DialogOpen(w) && !UiPilot.StoryOpen(w) && Time.realtimeSinceStartup > _speedAt)
            { _speedAt = Time.realtimeSinceStartup + 1; w.HandleEvent(TimeControlCommand.SetSpeedTo(3)); w.HandleEvent(TimeControlCommand.Resume(true)); }
            UiPilot.Tick(w);
        }
        private static bool See(World w, string want)
        {
            Beat(w); bool there = string.Equals(Where(w), want, StringComparison.OrdinalIgnoreCase);
            if (there && !UiPilot.DialogOpen(w) && !UiPilot.StoryOpen(w)) return true;
            Drive(w); Reason = "on the screen: " + Where(w); return false;
        }

        // ---- geoscape
        private static Entity Icon()
        {
            if (_site == null) throw new UsageException("mm.new first"); var m = _site.Mission().value;
            var icon = m.TryGetActivity(StrategyConstants.ACTIVITY_KEY_GEOSCAPE_ICON); if (!icon.IsSet) icon = m.TryGetActivity(StrategyConstants.ACTIVITY_KEY_UI_ICON);
            return icon.IsSet ? icon.Value : throw new UsageException("the site has no icon");
        }
        private static bool Type(Entity ship, string type) => ship.HasDropshipIdentifier() && string.Equals(ship.DropshipIdentifier().value, type, StringComparison.OrdinalIgnoreCase);
        private static List<Entity> Ships(World w, string type) => w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Where(x => Type(x, type)).ToList();
        private static Entity Ship(World w, string type) { NeedStrategy(w); return Missions.Dropships(w, out string why).Select(x => x.ship).FirstOrDefault(x => Type(x, type)) ?? throw new UsageException("no " + type + " ready: " + (why ?? "") + string.Join(", ", Ships(w, type).Select(x => x.AircraftStateMachine().State.ToString()))); }

        private static void Raid(World w, string[] a)
        {
            NeedStrategy(w); Entity me = Game.Player(w), home = Game.FirstBase(w);
            // the game draws the base by its share of the threat, and 0 of 0 is none
            me.Add(new AlienThreat(0, 100, float.MaxValue)); home.Add(new AlienThreat(0, 100, float.MaxValue));
            var def = (RetaliationMissionDefinition)AssetReference.Asset<MissionDefinition>(Arg(a, 0), GameScreens.Strategy).Get().Copy();
            if (a.Length > 1)
            {
                var re = Rx(a[1]); var table = new PlayerSpawnTable(); var seen = new List<string>();
                foreach (var kv in def.Participants.Value.Get().value)
                {
                    var all = kv.Value.Get() as OddmentTableTemplateProducer ?? throw new UsageException("this mission has no choice of crews"); var pick = new OddmentTableTemplateProducer();
                    foreach (var x in all.ToList())
                    {
                        string name = string.Join("+", ((x.Y.Get() as SquadronProducer)?.value ?? new List<IReference<ITemplateProducer>>()).Select(p => (p as AssetReference<ITemplateProducer>)?.Descriptor.AsAssetDescriptor().GetRelativePath() ?? "?")); seen.Add(name);
                        if (re.IsMatch(name)) pick.Add(Math.Max(1f, x.X), x.Y);
                    }
                    if (pick.Count() == 0) throw new UsageException("no crew matches " + a[1] + ": " + string.Join(", ", seen)); table.value[kv.Key] = Reference.Live<ITemplateProducer>(pick);
                }
                def.Participants = Reference.Live(table).AsOptional<IReference<PlayerSpawnTable>>();
            }
            def.Initialize(w); _site = def.CreateInstance(w, Reference.Live((MissionDefinition)def), Optional<Entity>.None); _site.Mission().Start();
            L.Info("MISSION", a[0] + " flies against " + _site.MissionCreator().Value.Name().value + " with " + _site.MissionParticipants().SelectMany(s => s.SquadronMembers()).Select(u => u.GetInventorysOfSlots(AircraftSlots.Crew()).Count() + " aliens in " + u.Name().value).Aggregate((x, y) => x + ", " + y));
        }

        private static float GearSum(World w, string rx, out string said)
        {
            NeedStrategy(w); var re = Rx(rx); float stores = 0, worn = 0;
            float N(Entity i) => i.HasQuantity() ? i.Quantity().Value : 1;
            foreach (Entity b in w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().ToList()) foreach (Entity i in Gear.Slot(b, MainBaseSlots.Stores()).GetContentsOfInventorySlot()) if (re.IsMatch(Gear.PathOf(i) ?? "")) stores += N(i);
            foreach (Entity e in HomeCrew.All(w)) foreach (Entity i in Gear.Items(e)) if (!i.HasItemRequest() && re.IsMatch(Gear.PathOf(i) ?? "")) worn += N(i);
            said = stores + " in the stores, " + worn + " on our men"; return stores + worn;
        }

        // ---- mission
        private static string Kind(Entity e) => (e.HasBodyIdentifier() ? e.BodyIdentifier().species?.value ?? "?" : "?") + "." + (e.HasRank() ? e.Rank().value : "?");
        private static List<Entity> Foes(World w) { Entity me = Game.Player(w); return w.FindGroup<CombatantsGroup>().Where(u => Tac.Alive(u) && u.HasOwner() && u.Owner().Value != me && u.Owner().Value.IsHostileTo(me)).ToList(); }

        /// <summary>A full ship: only the men at the ramp can move at once, those behind them after they have left. One round a second, the board has to see who is gone.</summary>
        private static bool Out(World w, string[] a)
        {
            NeedTactical(w); string side = Arg(a, 0); if (Time.realtimeSinceStartup < _outAt) { Reason = "waiting for the next round"; return false; }
            if (_outWorld != w || _outSide != side) { _outWorld = w; _outSide = side; _outLeft = Tac.Units(w, side + ":*").Where(Tac.Alive).Select(u => (u, Tac.Where(u))).ToList(); _outGone.Clear(); if (_outLeft.Count == 0) throw new UsageException("nobody lives on this side"); }
            int Apart(Address x, Address y) => x.floor != y.floor ? 99 : Math.Max(Math.Abs(Tac.X(x) - Tac.X(y)), Math.Abs(Tac.Z(x) - Tac.Z(y)));
            var starts = _outLeft.Concat(_outGone).Select(x => x.from).ToList(); var go = new List<((Entity who, Address from) man, Address to)>();
            foreach (var m in _outLeft)   // all ways are asked for while everybody of this round still stands
            {
                var t = Tac.FreeTilesAround(w, m.from, 25, int.MaxValue).Where(x => starts.All(s => Apart(x, s) >= 4) && go.All(g => !Tac.SameTile(g.to, x))).Take(60).Cast<Address?>().FirstOrDefault(x => Tac.PathCost(w, m.who, x.Value) != null);
                if (t != null) go.Add((m, t.Value));
            }
            foreach (var g in go) { Tac.Put(g.man.who, g.to); _outLeft.Remove(g.man); _outGone.Add(g.man); }
            L.Info("CHECK", go.Count + " can walk away, " + _outLeft.Count + " left" + (go.Count == 0 && _outLeft.Count > 0 ? ", shut in: " + string.Join(", ", _outLeft.Select(m => Tac.Describe(m.who) + " at " + Tac.Str(m.from))) : ""));
            _outAt = Time.realtimeSinceStartup + 1; Reason = _outLeft.Count + " have no way out";
            if (go.Count > 0 && _outLeft.Count > 0) return false;
            bool ok = _outLeft.Count == 0; foreach (var m in _outGone) { Tac.NobodyThere(w, m.who, m.from); Tac.Put(m.who, m.from); }
            _outWorld = null; if (!ok) throw new UsageException(Reason); return true;
        }

        private static List<Entity> AllTubes(World w) => w.FindGroup<MissionTargetGroup>().ToList();
        private static bool Closed(Entity t) => !(t.HasInteractiveState() && t.InteractiveState().IsInInteractedState()) && !(t.HasDamageState() && t.DamageState().IsInState(DamageStateComponent.DESTROYED));
        private static void Tubes(World w, string[] a)
        {
            NeedTactical(w); var men = Tac.Soldiers(w).Where(u => Tac.Alive(u) && !HomeCrew.Machine(u) && u.IsCombatantConscious()).ToList(); int n = 0; var open = AllTubes(w).Where(Closed).ToList();
            foreach (Entity t in open)
            {
                Entity man = men.FirstOrDefault(); if (man == null) break;
                foreach (Address at in Tac.FreeTilesAround(w, t.Address().value, 3, 24))
                {
                    if (!t.Footprint().value.Any(f => f.IsTileAdjacent(at) || f.IsAdjacent(at))) continue;
                    Tac.Put(man, at); man.TimeUnitsToMaximum();
                    if (!InteractiveItemsSystem.CanInteract(man, t)) continue;
                    InteractItemFragment.HandleObjectInteraction(t, man); men.Remove(man); n++; break;
                }
            }
            _tubesAt = Time.realtimeSinceStartup + 10; L.Info("TACTICAL", n + " of " + open.Count + " closed tubes are being opened"); if (open.Count > 0 && n == 0) throw new UsageException("nobody can get at a tube");
        }

        private static string F(float x) => x.ToString("0.#", System.Globalization.CultureInfo.InvariantCulture);
        // A man who dropped his main gun in a panic has empty hands until he acts. Loading a save draws his other gun by itself (plain game: SwitchItemAct.AutoEquip,
        // rule of EquipSet.GetCurrentEquipSetFromInventory, which is not called here because it also changes the quick item). So empty hands count as that gun, before and after.
        private static Entity Drawn(Entity u)
        {
            if (!Tac.Alive(u) || !u.IsCombatantConscious() || !u.HasInventorySlots()) return null;
            Entity Of(IInventorySlotType slot) => u.GetSlot(slot).IsSet ? u.InventorySlots().GetInventoryOfSlot(slot).FirstOrDefault(i => i.IsMemberOfWeapons() && i.HasHands() && !i.Hands().IsOffHand()) : null;
            Entity gun = Of(CombatantSlots.Primary()) ?? Of(CombatantSlots.Secondary()); if (gun != null) L.Info("NOTE", Tac.UnitName(u) + " has empty hands, counted as " + Gear.PathOf(gun) + ", the gun a load puts there"); return gun;
        }
        private static List<string> Snap(World w)
        {
            var l = new List<string> { "round " + w.GetMission().Rounds().Value.Round(), "player turn of " + w.FindTagged<TurnOwnerPlayerTag>()?.Name().value };
            foreach (Entity u in w.FindGroup<CombatantsGroup>())
            {
                var s = new StringBuilder(Tac.UnitName(u)).Append(' ').Append(Kind(u)); Entity gun = u.HasActiveItem() ? u.ActiveItem().Value : u.HasMainHand() ? u.MainHand().Value : Drawn(u);
                s.Append(", of ").Append(u.HasOwner() ? u.Owner().Value.Name().value : "nobody").Append(" led by ").Append(Tac.SideName(u)).Append(Tac.Alive(u) ? u.IsCombatantConscious() ? " awake" : " unconscious" : " dead");
                if (Tac.Alive(u)) s.Append(" at ").Append(u.HasAddress() ? Tac.Str(u.Address().value) : "no tile");
                if (u.HasHitPoints()) s.Append(" hp ").Append(F(u.HitPoints().Value)).Append('/').Append(F(u.HitPoints().Maximum));
                if (Tac.Alive(u))
                {
                    if (u.HasTimeUnits()) s.Append(" tu ").Append(F(u.TimeUnits().Value)); s.Append(" armour ").Append(F(Tac.Armour(u)));
                    if (u.HasSuppression()) s.Append(" suppression ").Append(F(u.Suppression().Value)); if (u.HasMorale()) s.Append(" morale ").Append(F(u.Morale().Value));
                    s.Append(" holds ").Append(gun == null ? "nothing" : Gear.PathOf(gun)); Entity clip = gun != null && gun.HasLoadedAmmo() ? gun.LoadedAmmo().Value : null; if (clip != null && clip.HasShots()) s.Append(" with ").Append(F(clip.Shots().Value));
                    s.Append(" carries ").Append(string.Join("+", Gear.Items(u).Select(i => System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(i) ?? "?")).OrderBy(x => x, StringComparer.Ordinal)));
                }
                l.Add(s.ToString());
            }
            return l;
        }
        private static List<string> Minus(List<string> x, List<string> y) { var rest = new List<string>(y); return x.Where(s => !rest.Remove(s)).ToList(); }

        private static Entity Result(World w)
        {
            var el = Window(w) as GroundMissionResultAllElement ?? throw new UsageException("the result window is not on the screen, but " + Where(w));
            return AccessTools.Property(typeof(GroundMissionResultAllElement), "Mission").GetValue(el) as Entity;
        }
    }
}
