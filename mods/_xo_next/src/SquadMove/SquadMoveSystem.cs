using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Input;
using Common.Input.DataStructures;
using Common.Mechanics.Factions;
using Common.Systems;
using Common.UI.Toasts;
using GroundCombat.Systems;
using RSG;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.UI.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Factories;
using Xenonauts.GroundCombat.Picking;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.UI.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.UI;
using XoOverhaul.SquadMove.Plan;
using XoOverhaul.Tactics.Plan;
using EventSystem = Artitas.Systems.EventSystem;
using Mouse = UnityEngine.EventSystems.EventSystem;
using Object = UnityEngine.Object;
using Spot = XoOverhaul.SquadMove.Plan.Spot;

namespace XoOverhaul.SquadMove
{
    // The choice, the plan and the march of one mission. The selected soldier leads and stays selected all the time; _extras are the others.
    // Everything here belongs to this world, so loading and leaving clear it by themselves.
    public class SquadMoveSystem : EventSystem
    {
        internal const float NEAR = 8;
        private const int TURNS = 3, DETOUR = 10; // time units

        private readonly HashSet<Entity> _extras = new HashSet<Entity>();
        private readonly Dictionary<int, Tile> _targets = new Dictionary<int, Tile>(); // the plan, by entity ID
        private readonly Dictionary<int, string> _why = new Dictionary<int, string>(); // who stays, and the reason in the message
        private readonly Dictionary<int, int> _price = new Dictionary<int, int>(); // time units each needs once those before him are gone, turning not counted
        private readonly Queue<int> _unchecked = new Queue<int>(); // planned men whose way is not looked at yet, one per frame
        private List<int> _order;
        private List<Spot> _spots;
        private Address? _goal;
        private Entity _leader;
        private SquadMarks _marks;
        private March _march;
        private Entity _walker;
        private Address _from;
        private Promise _promise;
        private bool _fast, _off;
        private float _portraits;

        internal readonly SquadNotes Notes = new SquadNotes();
        internal bool Choosing => _extras.Count > 0;
        internal bool Marching => _march != null;
        internal bool Planned => _goal != null;
        internal IEnumerable<Entity> Chosen => Choosing ? new[] { _leader }.Concat(_extras) : Enumerable.Empty<Entity>();
        internal SquadMarks Marks => _marks ?? (_marks = new SquadMarks(World));

        internal Entity Player => World.FindTagged<ActivePlayerTag>();
        private bool On => SquadMoveModule.Running && !_off;

        private static Entity Selected(Entity player) => player != null && player.HasSelectedCombatant() ? player.SelectedCombatant().Value : null;

        // The player's own turn, and the normal screen of it. The state can be away while the game loads (ScreenState).
        private bool Ours(Entity player) =>
            player != null && player.IsMemberOfLocalPlayers() && player.IsTaggedAsTurnOwnerPlayer() && World.GetSystem<GroundCombatLogicSystem>().IsInPhase(GCPhases.TURN_CONTROL);

        private enum View { Map, Reaction, Covered }

        // Map = he has control and nothing lies on top. Reaction = somebody shoots back, control comes again by itself. Covered = everything else: pause menu, load, save,
        // settings, briefing, Xenopedia, abort, inventory, landing. Message boxes, talking heads and the bug report do not change the state of the screen, they are asked for.
        private View Now()
        {
            if (!World.GetSystem<GroundCombatUIStateSystem>().TryState(out GroundCombatUIState state)) return View.Reaction; // between two states: wait
            if (World.GetSystem<DialogSystem>()?.Active == true
                || World.GetSystem<CharacterDialogueSystem>() is CharacterDialogueSystem talk && talk.TryState(out CharacterDialogueUIStates heads) && heads == CharacterDialogueUIStates.Active
                || World.GetSystem<BugReporterUISystem>() is BugReporterUISystem bugs && bugs.TryState(out BugReporterUIStates report) && report != BugReporterUIStates.Inactive) return View.Covered;
            return state == GroundCombatUIState.PlayerControl ? View.Map
                : state == GroundCombatUIState.PlayerOverwatch || state == GroundCombatUIState.EnemyOverwatch || state == GroundCombatUIState.AllyOverwatch || state == GroundCombatUIState.PlayerTurn ? View.Reaction : View.Covered;
        }

        private bool Screen => Now() == View.Map;

        // One of the player's own men, on his feet, on one tile, under his command and able to walk.
        internal static bool Fit(Entity man, Entity player) =>
            man != null && man.IsAlive() && man.IsMemberOfCombatants() && man.IsCombatantConsciousOnBoard() && man.HasAddress() && man.IsLinkedToController(player)
            && man.IsLinkedToBigCheese(XenonautsConstants.Players.XENONAUT) && man.HasOwner() && man.Owner().Value == player && !man.HasAIStatus()
            && man.HasGCCombatantMeta() && man.GCCombatantMeta().CanMove() && !BigMachines.Machines.HasMark(man) && !BigMachines.RidersModule.Inside.Contains(man);

        private static bool CanStep(Entity man) => man.AvailableTU() >= GroundCombatConstants.TIME_UNIT_CARDINAL_MOVEMENT;
        private static string NameOf(Entity man) => man.Name()?.value ?? "a soldier";

        private void Say(string text) => World.QueueEvent(new ShowToastCommand(text, Constants.DEFAULT_TOAST_LIFETIME));

        // ---- the choice ----

        // From the portraits: true = this click is ours alone.
        internal bool Portrait(Entity man, bool shift)
        {
            if (!On) return false;
            try
            {
                if (!shift) { if (Choosing) End(Why.Selection); return false; }
                return Screen && !XenonautsInputMappings.IsInBlockingMode() && Toggle(man);
            }
            catch (Exception e) { Fault("Portrait", e); return false; }
        }

        // Shift + click on one of ours. False = there is nobody who could lead, so the game selects him as usual.
        internal bool Toggle(Entity man)
        {
            Entity player = Player, leader = Selected(player);
            if (Marching) return true;
            if (!Ours(player) || !Fit(leader, player)) return false;
            if (man == leader)
            {
                if (!Choosing) return true;
                _extras.Remove(leader = _extras.OrderBy(e => e.Address().value.EuclidTileDistanceTo(man.Address().value)).ThenBy(e => e.ID).First());
                _leader = leader;
                player.LinkToSelectedCombatant(leader);
            }
            else if (_extras.Remove(man)) { }
            else if (!Fit(man, player)) { Say($"{NameOf(man)} cannot join a squad move."); return true; }
            else Add(leader, new[] { man });
            Unplan();
            Show(true);
            return true;
        }

        private void Add(Entity leader, IEnumerable<Entity> men)
        {
            if (!Choosing) Object.FindObjectOfType<MovementControlFragment>()?.ResetMovePath(); // the way drawn for him alone
            _leader = leader;
            _extras.UnionWith(men);
        }

        internal void Near()
        {
            Entity player = Player, leader = Selected(player);
            if (Marching || !Ours(player)) return;
            if (!Fit(leader, player)) { Say("The selected soldier cannot lead a squad move."); return; }
            Address at = leader.Address().value;
            var near = (player.Controlling() ?? Enumerable.Empty<Entity>()).Where(e => e != leader && Fit(e, player) && e.Address().value.EuclidTileDistanceTo(at) <= NEAR).ToList();
            if (near.Count == 0) { Say("Nobody within 8 tiles can join."); return; }
            Add(leader, near);
            Unplan();
            Show(true);
        }

        private void Show(bool portraits) => Marks.Choice(_extras, portraits);

        // The choice is over; a man under way finishes his own move, nobody follows him.
        internal void End(Why why)
        {
            _march?.Stop(why);
            _extras.Clear();
            _leader = null;
            Unplan();
            _marks?.Clear();
        }

        private void Unplan()
        {
            _goal = null;
            _order = null;
            _spots = null;
            _targets.Clear();
            _why.Clear();
            _price.Clear();
            _unchecked.Clear();
            _marks?.Unframe();
        }

        // ---- the player's hands ----

        // After the game has found out what lies under the mouse (priority 100) and before its screens look at the click (0).
        [Subscriber(Priority = 50)]
        public void OnInput(InputReport report)
        {
            if (!On || report.Consumed || !(report is MouseCodeStateReport || report is KeyboardCodeStateReport)) return;
            try { if (Handle(report)) report.Consumed = true; }
            catch (Exception e) { Fault("OnInput", e); }
        }

        private bool Handle(InputReport report)
        {
            if (!Screen) return false; // every key belongs to the window on top
            bool mouse = report is MouseCodeStateReport;
            if (Marching)
            {
                if (XenonautsInputMappings.GROUND_COMBAT_INVENTORY.TestAction(report)) { _march.Stop(Why.Player); return false; } // before it opens, so nobody sets out behind it
                if (XenonautsInputMappings.GROUND_COMBAT_HALT_MOVE.TestAction(report) || mouse && XenonautsInputMappings.GROUND_COMBAT_ROTATE_TOWARDS.TestAction(report)) { _march.Stop(Why.Player); return true; }
                if (XenonautsInputMappings.GROUND_COMBAT_SPEED_UP_MOVEMENT.TestAction(report)) return _fast = true; // the same key marks him as done when nobody walks
                // Any other click into the map waits; one on a soldier selects him, and that ends the march.
                return mouse && !Hidden() && XenonautsInputMappings.GROUND_COMBAT_CONFIRM_PICK.TestAction(report) && report.GetFirstReport<GCPickingReport>().GetOrDefault()?.CurrentContext != GCPickingReport.Context.Select;
            }
            Entity player = Player;
            if (!mouse)
            {
                if (SquadKey.Map != null && SquadKey.Map.TestAction(report) && SquadKey.IsFree()) { Near(); return true; }
                if (!Choosing || player.InForceFireMode() || report.KeyCode != KeyCode.Escape || report.KeyState != KeyState.Down || XenonautsInputMappings.IsInBlockingMode()) return false;
                End(Why.Player);
                return true;
            }
            if (Hidden()) return false;
            var pick = report.GetFirstReport<GCPickingReport>().GetOrDefault();
            bool ours = pick != null && pick.Success && pick.CurrentContext == GCPickingReport.Context.Select && pick.PickedEntity != null;
            if (report.Modifiers == Modifiers.Shift)
                return ours && !XenonautsInputMappings.IsInBlockingMode() && !player.InForceFireMode()
                    && XenonautsInputMappings.GROUND_COMBAT_CONFIRM_PICK.TestAction(report, null, allowOverlap: true) && Toggle(pick.PickedEntity);
            if (!Choosing || player.InForceFireMode()) return false;
            if (Planned && XenonautsInputMappings.GROUND_COMBAT_ROTATE_TOWARDS.TestAction(report)) { Unplan(); return true; }
            if (!XenonautsInputMappings.GROUND_COMBAT_CONFIRM_PICK.TestAction(report)) return false;
            if (ours) { End(Why.Selection); return false; }
            if (pick == null || !pick.Success || pick.CurrentContext != GCPickingReport.Context.Move) return false;
            Click(pick.PickedAddress);
            return true;
        }

        private static bool Hidden() => Mouse.current != null && Mouse.current.IsPointerOverGameObject();

        // Like the game's own move: the first click shows, the second on the same tile orders.
        internal void Click(Address tile)
        {
            if (Marching || !Screen || !Ours(Player) || !Choosing) return;
            if (_goal != null && _goal.Value == tile) Go();
            else Lay(tile);
        }

        // ---- the plan ----

        private Entity ById(int id) => Chosen.FirstOrDefault(e => e.ID == id);

        private void Lay(Address goal)
        {
            Unplan();
            Entity player = Player;
            var ground = new SquadGround(World, player);
            Tile middle = SquadGround.TileOf(goal);
            var here = ground.Of(middle, e => true);
            if (!here.OnMap || !here.Discovered || here.Blocked) return; // as the game does with a click on a wall
            var able = new List<Entity>();
            foreach (Entity man in Chosen) if (CanStep(man)) able.Add(man); else _why[man.ID] = "no time units";
            if (able.Count == 0) { Tell(Why.None); Unplan(); return; }
            var men = able.OrderBy(e => e.Address().value.EuclidTileDistanceTo(goal)).Select(e => new Man { Id = e.ID, At = SquadGround.TileOf(e.Address()), Leader = e == _leader, Units = e.AvailableTU() }).ToList();
            _spots = Squad.Spots(middle, men.Count, ground.Open, t => ground.Of(t, able.Contains), ground.CoverAt);
            foreach (var one in Squad.Assign(men, middle, _spots)) _targets[one.Key] = one.Value;
            foreach (var man in men.Where(m => !_targets.ContainsKey(m.Id))) _why[man.Id] = "no room";
            _order = Flow.Order(men, middle, _targets, ground.Open, t => ground.Of(t, able.Contains).Walk, _price);
            _goal = goal;
            foreach (var one in _targets) Marks.Frame(ById(one.Key), ground.At(one.Value), true, one.Key == _leader.ID);
            foreach (int id in _order) _unchecked.Enqueue(id);
            Notes.Planned(this, ground, _targets, _spots);
        }

        // Whose tile is too far for this turn. Looking for a way takes a few milliseconds, so one man per frame.
        private void Look()
        {
            if (_goal == null || _unchecked.Count == 0) return;
            Entity man = ById(_unchecked.Dequeue());
            if (man == null || !_targets.TryGetValue(man.ID, out Tile target)) return;
            var ground = new SquadGround(World, Player);
            var path = ground.PathOf(man, ground.At(target));
            if (path != null && path.Count >= 2 && path.Last().TimeUnitsLeft >= 0) return;
            // Often only the comrades who walk before him are in the way now. A few time units for turning.
            if (!_price.TryGetValue(man.ID, out int price) || price + TURNS > man.AvailableTU()) Marks.Frame(man, ground.At(target), false, man == _leader);
        }

        // ---- the march ----

        private void Go()
        {
            if (_order.Count == 0) { Tell(Why.None); Unplan(); return; }
            _march = new March(_order, SquadGround.Known(Player).Select(e => e.ID).ToList());
            _unchecked.Clear();
            _fast = false;
            _walker = null;
            Notes.Begun(this);
        }

        private bool Busy => World.GetSystem<ActionSystem>().IsBusy || _promise != null && _promise.CurState == PromiseState.Pending
            || _walker != null && World.GetSystem<ActionSystem>().HasPendingActFor<MovementAct>(_walker);

        private void Walk(float seconds)
        {
            Entity player = Player;
            var actions = World.GetSystem<ActionSystem>();
            var view = Now();
            bool turn = Ours(player), busy = Busy;
            if (turn) _march.Sees(SquadGround.Known(player).Select(e => e.ID).ToList());
            if (busy && _walker != null)
            {
                // Only a running act: one the game has put aside ends by itself when it comes back, and is stopped then.
                if (_march.Halt != Why.None && _march.Halt != Why.Selection)
                    World.HandleEvent(new HaltActCommand(a => a is MovementAct m && m.Actor == _walker, true, "squad move stopped", HaltActCommand.Type.Running));
                else if (_fast && actions.GetAverageSpeedMovementAnimations() != GroundCombatConstants.MOVEMENT_ANIMATION_SPEED_UP)
                    actions.SetSpeedMovementAnimations(GroundCombatConstants.MOVEMENT_ANIMATION_SPEED_UP);
            }
            if (!busy && _walker != null)
            {
                if (_walker.IsAlive() && _walker.HasAddress() && _walker.Address().value == _from && _march.Halt == Why.None) _why[_walker.ID] = "no way";
                Notes.Arrived(_walker, SquadGround.Known(player).Count());
                _marks?.Unframe(_walker);
                _walker = null;
                _promise = null;
            }
            var what = _march.Next(seconds, busy || view == View.Reaction, turn, view == View.Covered, out int id);
            if (what == March.Do.Go) Send(ById(id), id);
            else if (what == March.Do.Over)
            {
                var why = _march.Halt;
                _march = null;
                _walker = null;
                _promise = null;
                Tell(why);
                Notes.Ended(why, _targets);
                Unplan();
            }
        }

        private void Send(Entity man, int id)
        {
            Entity player = Player;
            if (man == null || !Fit(man, player) || !_targets.TryGetValue(id, out Tile tile)) { _march.Stays(id); return; }
            var ground = new SquadGround(World, player);
            bool Good(Tile t) => ground.Of(t, e => e == man).Good;
            var kept = new HashSet<Tile>(_march.Waiting.Where(_targets.ContainsKey).Select(w => _targets[w]));
            bool Other()
            {
                if (!(Squad.Instead(tile, _spots, t => Good(t) && !kept.Contains(t)) is Tile other)) return false;
                _targets[id] = tile = other;
                Marks.Frame(man, ground.At(tile), true, man == _leader);
                return true;
            }
            if (!Good(tile) && !Other()) { Stays(man, "no room"); return; } // somebody stopped there, or it burns by now
            Address target = ground.At(tile);
            if (man.Address().value == target) { _march.Stays(id); return; }
            var path = ground.PathOf(man, target);
            // No way, or a long one round a comrade who may be gone later: the others first.
            if ((path == null || path.Count < 2 || _price.TryGetValue(id, out int price) && man.AvailableTU() - path.Last().TimeUnitsLeft > price + DETOUR) && _march.Later(id)) return;
            // Still none: perhaps somebody nobody has seen stands there. "No way" would tell of him, so he goes beside it like with any lost tile.
            for (int n = 0; n < 3 && (path == null || path.Count < 2); n++)
            {
                kept.Add(tile);
                if (!Other()) break;
                target = ground.At(tile);
                if (man.Address().value == target) { _march.Stays(id); return; }
                path = ground.PathOf(man, target);
            }
            if (ground.Reach(man, path, target, out Address end) == Way.None)
            {
                Stays(man, path == null || path.Count < 2 || path.Any(p => p.Action is Xenonauts.GroundCombat.Systems.Actions.FlyingAction) ? "no way" : "no time units");
                return;
            }
            // Word for word the order the game gives for a click (MovementControlFragment.MoveToLastAddressInPath).
            var order = new MoveToActParameters(man, end, adjacent: false, ignoreObstaclesInShroud: true, limitPathToNewSightings: true, avoidHazards: true).CreateActCommand(userInitiated: true, allowQueueing: true);
            _walker = man;
            _from = man.Address().value;
            _march.Sent(id);
            Notes.Sent(man, path, end);
            World.HandleEvent(order);
            _promise = order.Promise;
        }

        private void Stays(Entity man, string why)
        {
            _why[man.ID] = why;
            _march.Stays(man.ID);
            _marks?.Unframe(man);
        }

        // One short message: why it stopped, and who has not moved for which reason.
        private void Tell(Why why)
        {
            var parts = new List<string>();
            string stop = why == Why.NewAlien ? "alien in sight" : why == Why.ShotAt ? "under fire" : why == Why.Hurt ? "a soldier is hurt" : why == Why.Panic ? "a soldier lost control"
                : why == Why.Stuck || why == Why.Fault ? "something went wrong" : null;
            if (stop != null) parts.Add($"Squad move stopped: {stop}.");
            foreach (var group in _why.GroupBy(w => w.Value))
            {
                var names = group.Select(w => ById(w.Key)).Where(e => e != null).Select(NameOf).ToList();
                if (names.Count == 0) continue;
                string rest = names.Count > 4 ? $" and {names.Count - 3} more" : "";
                parts.Add($"Not moved, {group.Key}: {string.Join(", ", names.Take(rest == "" ? 4 : 3))}{rest}.");
            }
            Notes.Said = string.Join(" ", parts);
            if (parts.Count > 0) Say(Notes.Said);
        }

        // ---- every frame, and what stops them ----

        [Subscriber]
        public void OnFrame(DeltaTimeEvent e)
        {
            if (!Choosing && !Marching) return;
            if (!On) { Drop(); return; }
            try
            {
                Entity player = Player;
                if (Choosing)
                {
                    if (!Ours(player)) End(Why.TurnOver);
                    else if (Selected(player) != _leader) End(Why.Selection); // Tab, a number, a portrait: whoever changed it, it was not us
                    else if (!Fit(_leader, player)) End(Why.Hurt);
                    else
                    {
                        if (_extras.RemoveWhere(m => !Fit(m, player)) > 0 && !Marching) Unplan();
                        if (!Marching && Planned && Now() == View.Covered) Unplan(); // behind a menu or the inventory the prices change; the choice stays, one click plans again
                        if (!Choosing) End(Why.None);
                        else
                        {
                            _portraits -= e.dT;
                            Show(_portraits <= 0);
                            if (_portraits <= 0) _portraits = 0.25f;
                            if (!Marching) Look();
                        }
                    }
                }
                if (Marching) Walk(e.dT);
            }
            catch (Exception x) { Fault("OnFrame", x); }
        }

        private void Halt(Entity target, Why why)
        {
            if (Marching && target != null && target.IsMemberOfCombatants() && target.IsLinkedToBigCheese(XenonautsConstants.Players.XENONAUT)) _march.Stop(why);
        }

        private void Watch(string site, Action look)
        {
            if (!On || !Marching) return;
            try { look(); }
            catch (Exception e) { Fault(site, e); }
        }

        [Subscriber] public void OnOverwatch(OverwatchStartReport r) => Watch("OnOverwatch", () => Halt(r.Target, Why.ShotAt));
        [Subscriber] public void OnShots(ShotSequenceStartReport r) => Watch("OnShots", () => Attacked(r.Conflict));
        [Subscriber] public void OnBlow(MeleeStartedEvent r) => Watch("OnBlow", () => Attacked(r.Conflict));
        [Subscriber] public void OnDeath(CombatantDeathReport r) => Watch("OnDeath", () => Halt(r.Actor, Why.Hurt));
        [Subscriber] public void OnBreak(InstantMoraleBreakReport r) => Watch("OnBreak", () => Halt(r.Target, Why.Panic));
        [Subscriber] public void OnMind(MindControlReport r) => Watch("OnMind", () => Halt(r.Target, Why.Panic));

        [Subscriber]
        public void OnHurt(StatChangeReport r) => Watch("OnHurt", () =>
        {
            if (r.Stat == StatChangeReport.StatType.HitPoint && r.Amount < 0 || r.Stat == StatChangeReport.StatType.Stun && r.Amount != 0) Halt(r.Target, Why.Hurt);
        });

        [Subscriber]
        public void OnAct(EntityActCommand c) => Watch("OnAct", () =>
        {
            if (c.Parameters is PanicAct.Parameters || c.Parameters is FleeAct.Parameters || c.Parameters is BerserkAct.Parameters) Halt(c.Actor, Why.Panic);
        });

        // From the button; the key is seen in Handle.
        [Subscriber] public void OnInventory(DisplayInventoryOperationRequest r) => Watch("OnInventory", () => _march.Stop(Why.Player));

        // MovementFinishedReport.Interrupted is no reason to stop: the game sets it for an alien anywhere on the way, also behind the place where his time units end.
        // It would tell the player of one nobody has seen. March.Sees asks for the aliens really seen; the game adds them in the step from which they come into view.

        [Subscriber] public void OnArrived(MovementFinishedReport r) => Watch("OnArrived", () => { if (r.Interrupted) Notes.Interrupted(); }); // for the tests only

        // During the player's turn only a reaction shot comes from anybody else.
        private void Attacked(BaseConflict conflict)
        {
            Entity by = conflict?.Attacker;
            if (by != null && by.IsMemberOfCombatants() && Player.IsHostileTo(by)) _march.Stop(Why.ShotAt);
        }

        // ---- when it breaks ----

        // The game plays on as before: this part is off until the next mission, a move under way ends by itself.
        private void Fault(string site, Exception e)
        {
            Overhaul.ErrorOnce("squadmove." + site, e);
            _off = true;
            Drop();
        }

        private void Drop()
        {
            _march = null;
            _walker = null;
            _promise = null;
            try { End(Why.Fault); }
            catch (Exception e) { Overhaul.ErrorOnce("squadmove.Drop", e); _extras.Clear(); }
        }

        // Loading, the end of the mission, back to the menu.
        public override void OnDispose()
        {
            try { _marks?.Destroy(); }
            catch (Exception e) { Overhaul.ErrorOnce("squadmove.OnDispose", e); }
            _marks = null;
            base.OnDispose();
        }

        internal void StopMarch() => _march?.Stop(Why.Player);
        internal void Hurry() => _fast = true;
        internal bool Broken => _off;
    }
}
