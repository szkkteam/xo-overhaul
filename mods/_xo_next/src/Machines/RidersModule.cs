using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Components;
using Xenonauts.Common.Components.Combatant;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.FSM.Systems;
using HarmonyLib;
using Common.Mechanics.Factions;
using UnityEngine;
using GroundCombat.Systems;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Animation.Acts;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.UI;

namespace XoOverhaul.BigMachines
{
    // Soldiers inside a machine. The way the game treats a carried body: off the board, hidden, but with an address, which
    // follows the machine. Who sits where is written on `History`, which the game saves.
    // A carried body is never conscious, a rider is. The game asks every conscious unit of a player for its field of view
    // whenever anything changes on the map, so he keeps that component, emptied; taking it away crashes SightSystem.
    // Keep() can be run at any time and puts a rider back into that state, so loading a game needs nothing special.
    internal sealed class RidersModule : Part
    {
        public override string Name => "riders";
        private const string ID = "xobig.id", IN = "xobig.in", RESTED = "xobig.rested";

        internal static readonly HashSet<Entity> Inside = new HashSet<Entity>();
        private static readonly System.Reflection.MethodInfo MergeView = AccessTools.DeclaredMethod(typeof(SightSystem), "MergePlayerFOV");
        private static readonly System.Reflection.MethodInfo Unqueue = AccessTools.DeclaredMethod(typeof(SightSystem), "RemoveActorFromFOVRecomputeQueue");
        private static readonly System.Reflection.MethodInfo Asked = AccessTools.PropertySetter(typeof(DisplayInventoryOperationRequest), "Actor");
        private float _boardCost, _damage, _tuAfter;
        private bool _loaded; // the riders of a loaded game have not been asked for data yet

        protected override string Start(Harmony h)
        {
            HarmonyMethod Hook(string name) => new HarmonyMethod(typeof(RidersModule), name);
            h.Patch(Method(typeof(GlobalEntity), "LinkToSelectedCombatant"), prefix: Hook(nameof(SelectPrefix)));
            h.Patch(Method(typeof(GroundCombatUIStateSystem), "ShowInventoryUI"), prefix: Hook(nameof(InventoryPrefix)));
            h.Patch(Method(typeof(GroundCombatEntityExtensions), "GetRelatedCombatantsFor"), postfix: Hook(nameof(EnemiesPostfix)));
            h.Patch(Method(typeof(GCToStrategyMissionReturnParameters), "HandleAutoExtract"), prefix: Hook(nameof(MissionEndPrefix)));
            h.Patch(Method(typeof(SimpleCombatMissionGCObjective), "PerformTeleportsAndExplosions"), prefix: Hook(nameof(TeleportPrefix)));
            h.Patch(Method(typeof(ExtractionAct), "OnSucceeded"), prefix: Hook(nameof(ExtractedPrefix)));
            h.Patch(Method(typeof(CaptureResourcesPlayerGCObjective), "TransferCollectedItemsFromInventoryToMissionEntityOnEnteringExtractionZone"), prefix: Hook(nameof(DeliverPrefix)));
            h.Patch(Method(typeof(MoraleSystem.MoraleCheckSystem), "PerformMoraleCheckOnUnit"), prefix: Hook(nameof(MoralePrefix)));
            // He sees nothing, and nothing around the machine touches him.
            h.Patch(Method(typeof(SightSystem), "CalculateIsAddressVisibleFor", new[] { typeof(Entity), typeof(Address), typeof(Direction), typeof(float), typeof(float), typeof(Address) }), prefix: Hook(nameof(SeesPrefix)));
            h.Patch(Method(typeof(SightSystem), "QueueRecomputeIfUnitFOVIsDirty"), prefix: Hook(nameof(ViewPrefix)));
            h.Patch(Method(typeof(MovementEnvironmentEffectTrigger), "CheckPositionWithinArea"), prefix: Hook(nameof(HazardPrefix)));
            h.Patch(Method(typeof(FirearmConflict), "SuppressionDamageBasedOnFlyby"), prefix: Hook(nameof(FlybyPrefix)));
            if (MergeView == null || Unqueue == null) throw new MissingMethodException("SightSystem", "MergePlayerFOV or RemoveActorFromFOVRecomputeQueue");
            if (Asked == null) throw new MissingMethodException("DisplayInventoryOperationRequest", "set_Actor");
            _boardCost = MachinesModule.Config.Number("boardTimeUnits", 10);
            _damage = MachinesModule.Config.Number("wreckDamage", 25);
            _tuAfter = MachinesModule.Config.Number("timeUnitsAfterLeaving", 0.5f);
            return "seats: " + string.Join(", ", MachinesModule.Config.Hulls.Select(x => $"{x.Id} {x.Seats}"));
        }

        public override void OnMission(World world) { Inside.Clear(); _loaded = false; }

        internal int SeatsOf(Entity machine) => MachinesModule.Config.HullOf(machine).Seats;
        internal float BoardCost => _boardCost;

        private static float Note(Entity e, string key) => e.HasHistory() && e.History().Has(key) ? e.History().Get(key, 0f) : 0;

        private static void Write(Entity e, string key, float value)
        {
            var history = e.HasHistory() ? e.History() : new HistoryComponent();
            if (value == 0) history.value.Remove(key); else history.Set(key, value);
            if (!e.HasHistory()) e.Add(history);
        }

        internal static List<Entity> RidersOf(Entity machine)
        {
            float id = Note(machine, ID);
            return id == 0 ? new List<Entity>() : Machines.Combatants().Where(c => Note(c, IN) == id).ToList();
        }

        private static Entity MachineOf(Entity rider)
        {
            float id = Note(rider, IN);
            return id == 0 ? null : Machines.Live.FirstOrDefault(m => Note(m, ID) == id);
        }

        internal static bool IsRider(Entity e) => Note(e, IN) != 0;

        // ---- in and out ----

        // Null = he may get in, otherwise the reason why not.
        internal string Refusal(Entity soldier, Entity machine)
        {
            if (!Live) return "the part 'riders' is off";
            if (machine == null) return "there is no big machine";
            if (soldier == null || Machines.HasMark(soldier) || !soldier.HasBodyIdentifier() || soldier.BodyIdentifier().species.Is(Species.Mechanical())) return "only soldiers can ride";
            string who = Machines.NameOf(soldier);
            if (IsRider(soldier)) return who + " is already inside";
            if (!soldier.IsMemberOfOnBoard() || !soldier.IsCombatantConscious() || !soldier.HasController() || !soldier.Controller().Value.Equals(Machines.Player)) return who + " is not one of your standing soldiers";
            if (soldier.HasBleedDamage() && soldier.BleedDamage().Value > 0) return who + " is bleeding, treat him first";
            if (Machines.TilesFrom(machine.Address().value, soldier.Address().value) != 1) return who + " must stand right beside the machine";
            if (Machines.WallBetween(machine.Address().value, soldier.Address().value)) return "something stands between " + who + " and the machine";
            int seats = SeatsOf(machine);
            if (seats == 0) return "it has no seats";
            if (RidersOf(machine).Count >= seats) return $"all {seats} seats are taken";
            if (soldier.TimeUnits().Value < _boardCost) return $"{who} needs {_boardCost} Time Units";
            var acts = soldier.World.GetSystem<ActionSystem>();
            if (acts.HasPendingActFor<Act>(soldier) || acts.HasPendingActFor<Act>(machine)) return "somebody is still busy";
            return null;
        }

        // Null = he is inside, otherwise the reason why not.
        internal string Board(Entity soldier, Entity machine)
        {
            string problem = Refusal(soldier, machine);
            if (problem != null) return problem;
            string who = Machines.NameOf(soldier);
            try
            {
                float id = Note(machine, ID);
                if (id == 0) { id = 1 + Machines.Combatants().Select(c => Math.Max(Note(c, ID), Note(c, IN))).DefaultIfEmpty(0).Max(); Write(machine, ID, id); }
                var view = PuppetModule.Of(machine);
                if (view != null && soldier.HasTransformation()) view.OpenDoor(view.DoorFor(soldier.Transformation().position), 2.2f);
                Write(soldier, IN, id);
                Write(soldier, RESTED, 0);
                // First: the screen must not show somebody who is no longer on the map.
                if (Machines.Player.HasSelectedCombatant() && soldier.Equals(Machines.Player.SelectedCombatant().Value)) Machines.Player.LinkToSelectedCombatant(machine);
                Keep(soldier, machine);
                Deliver(soldier, machine, machine.Address().value);
                Say($"{who} is inside, {RidersOf(machine).Count} of {SeatsOf(machine)} seats taken");
                return null;
            }
            catch (Exception e) { Fail("board", e); return "failed: " + e.Message; }
        }

        // Puts a rider into the state "inside". Changes only what is not so yet.
        private static bool Keep(Entity rider, Entity machine)
        {
            Inside.Add(rider);
            bool changed = false;
            // Emptied before he leaves the board: leaving adds up the views of the whole squad once more.
            if (Blind(rider)) changed = true;
            // As in ExtractionAct. Any other state is turned into "visible" as soon as he gets his address back.
            if (!rider.HasSightingState() || !rider.SightingState().IsHidden()) { rider.AddSightingState(SightingStateComponent.Status.Hidden); changed = true; }
            // The board takes address, direction and footprint from him, in this order and before anybody looks round again.
            if (rider.IsMemberOfOnBoard()) { rider.LeaveOnBoard(); changed = true; }
            // Address and direction together would make the board give him a footprint again.
            if (rider.HasDirection()) { rider.RemoveDirection(); changed = true; }
            Address at = machine.Address().value;
            if (!rider.HasAddress() || !rider.Address().value.Equals(at)) rider.AddAddress(at);
            MarkExtractable(rider, at);
            // Much of the game walks over the footprint of a combatant without asking whether it has one.
            if (!rider.HasFootprint() || rider.Footprint().value.Count > 0) { rider.AddFootprint(false, false, new Bounds(), new HashSet<Address>()); changed = true; }
            var body = Body(rider);
            if (body != null && body.IsVisible) { body.Hide(); changed = true; }
            // Done for this turn, or "next soldier" would find him, land on the machine and never get past it.
            if (rider.HasTurnStatus() && !rider.TurnStatus().IsFinished()) rider.AddTurnStatus(TurnStatusComponent.Type.Finished);
            if (rider.HasTimeUnits() && rider.TimeUnits().Value > 0) rider.TimeUnitsToMinimum();
            if (changed) RefreshView(rider.World);
            return changed;
        }

        // The game marks who may leave the map one by one, but only when a walk of his own ends (AbortMissionGCObjective). Whoever
        // has the mark counts as safe wherever he is. Here the same rule for the tile he is on now; in most missions it is not used.
        private static void MarkExtractable(Entity rider, Address at)
        {
            if (!Machines.Player.HasObjectives() || !Machines.Player.Objectives().Any(o => o is AbortMissionGCObjective abort && abort.AllowIndividualManualExtract)) return;
            bool safe = Machines.Board.IsAnySet(at, GameLogic.IndividualExtraction);
            var meta = rider.GCCombatantMeta();
            if (meta.Has(GCCombatantMetaComponent.Type.Extractable) != safe) rider.AddGCCombatantMeta(safe ? meta.value | GCCombatantMetaComponent.Type.Extractable : meta.value & ~GCCombatantMetaComponent.Type.Extractable);
        }

        // Empties what he sees without telling anybody. True = he saw something, or the game had a new view for him in work.
        private static bool Blind(Entity rider)
        {
            bool changed = false;
            var view = rider.FieldOfView();
            if (view != null && (view.IsDirty || Sees(rider)))
            {
                Unqueue.Invoke(rider.World.GetSystem<SightSystem>(), new object[] { rider });
                view.Clear();
                view.IsDirty = false;
                changed = true;
            }
            var night = rider.FieldOfNightVision();
            if (night != null && (night.IsDirty || Array.Exists(night.array, x => x != 0)))
            {
                night.Clear();
                night.IsDirty = false;
                changed = true;
            }
            return changed;
        }

        internal static bool Sees(Entity e) => e.HasFieldOfView() && Array.IndexOf(e.FieldOfView().array, true) >= 0;

        private static AActorDataBehaviour Body(Entity e) => e.HasGameObject() && e.GameObject().value != null ? e.GameObject().value.GetComponent<AActorDataBehaviour>() : null;

        // What a rider saw last must not stay lit.
        private static void RefreshView(World world)
        {
            MergeView.Invoke(world.GetSystem<SightSystem>(), new object[] { Machines.Player });
            if (Machines.Player.HasFieldOfNightVision()) world.GetSystem<LightSystem>().UpdatePlayerFONV(Machines.Player);
        }

        internal string LeaveAll(Entity machine, float damage, string why)
        {
            var riders = RidersOf(machine);
            if (riders.Count == 0) return "nobody is inside";
            PuppetModule.Of(machine)?.OpenDoor("ramp", 3);
            int left = riders.Count(r => Leave(r, machine.Address().value, machine, damage, _tuAfter, false));
            Say($"{left} of {riders.Count} riders out, {why}");
            return left == riders.Count ? null : $"no free tile right beside it for {riders.Count - left} of them";
        }

        // For the player: one rider, or all (null). Null = done, otherwise what went wrong.
        internal string LeaveByOrder(Entity machine, Entity rider)
        {
            if (!Live) return "the part 'riders' is off";
            if (machine.World.GetSystem<ActionSystem>().HasPendingActFor<Act>(machine)) return $"{Machines.NameOf(machine)} is still busy";
            try
            {
                if (rider == null) return LeaveAll(machine, 0, "by order");
                if (!RidersOf(machine).Contains(rider)) return $"{Machines.NameOf(rider)} is not inside";
                if (!Leave(rider, machine.Address().value, machine, 0, _tuAfter, false)) return $"no free tile right beside it for {Machines.NameOf(rider)}";
                PuppetModule.Of(machine)?.OpenDoor("ramp", 3);
                Say($"{Machines.NameOf(rider)} is out, {RidersOf(machine).Count} of {SeatsOf(machine)} seats taken");
                return null;
            }
            catch (Exception e) { Fail("leave", e); return "failed: " + e.Message; }
        }

        // Works without the part itself, see Rescue. By order he steps out right beside the machine and through no wall. Only who
        // must get out (anywhere: wreck, Rescue) is also put down farther away.
        private static bool Leave(Entity rider, Address middle, Entity machine, float damage, float timeUnits, bool anywhere)
        {
            var board = Machines.Board;
            Vector3 back = machine != null && machine.HasDirection() ? -machine.Direction().value.ToWorldSpace() : Vector3.zero;
            // Tiles right beside it that he can step onto come first, then (only if he must) the nearest others.
            Address? spot = Machines.Around(middle, anywhere ? 6 : 2).Where(a => machine == null || !Machines.InSquare(middle, a)).Where(a => Machines.TileIsFree(board, a))
                .Select(a => (At: a, Open: Machines.TilesFrom(middle, a) == 0 || Machines.IsBeside(middle, a))).Where(s => s.Open || anywhere)
                .OrderBy(s => s.Open ? 0 : 1).ThenBy(s => Machines.TilesFrom(middle, s.At)).ThenBy(s => -Vector3.Dot((s.At.position - middle.position).normalized, back.normalized))
                .Select(s => (Address?)s.At).FirstOrDefault();
            if (spot == null) return false;
            PutDown(rider, spot.Value, middle, damage, timeUnits);
            Deliver(rider, rider, middle);
            return true;
        }

        // A data raid takes the data from whoever has just ended a walk in the extraction zone, and getting in or out is no walk. So we
        // report one, but only for somebody who carries data: of himself when he is out, of the machine when he is in (see DeliverPrefix).
        // True = reported.
        private static bool Deliver(Entity soldier, Entity walker, Address from)
        {
            try
            {
                if (!Machines.Player.HasObjectives() || !Machines.Player.Objectives().Any(o => o is CaptureResourcesPlayerGCObjective)) return false;
                if (!soldier.HasInventorySlots() || !soldier.InventorySlots().GetInventory().Any(i => i.IsMemberOfMissionTarget())) return false;
                soldier.World.QueueEvent(new MovementFinishedReport(walker, walker.Address().value, from));
                return true;
            }
            catch (Exception e) { Overhaul.ErrorOnce("machines.deliver", e); return false; }
        }

        // A save may hold a machine that stands in the zone with data aboard. One report for each machine, it asks all its riders.
        private static void DeliverLoaded()
        {
            foreach (Entity machine in Machines.Live.Where(m => m.HasAddress()).ToList())
                foreach (Entity rider in RidersOf(machine))
                    if (Deliver(rider, machine, machine.Address().value)) break;
        }

        // He is on the board again, on this tile. Nothing asks whether it is free.
        private static void PutDown(Entity rider, Address at, Address middle, float damage, float timeUnits)
        {
            var board = Machines.Board;
            Vector3 look = at.position - middle.position; look.y = 0;
            Direction direction = look.sqrMagnitude > 0.01f ? Direction.Construct(look.normalized) : Direction.North;
            Inside.Remove(rider);
            Write(rider, IN, 0);
            bool rested = Note(rider, RESTED) != 0;
            Write(rider, RESTED, 0);
            // The board makes address, direction and footprint from the transformation once he is on it again.
            if (rider.HasFootprint()) rider.RemoveFootprint();
            if (rider.HasAddress()) rider.RemoveAddress();
            rider.AddTransformation(at.position + board.GetTotalMaxOffsetVector3(at), direction.ToRotationAroundUp(), rider.HasTransformation() ? rider.Transformation().localScale : Vector3.one);
            // Out of date, so the game works out both views anew once he stands there.
            if (!rider.HasFieldOfView()) rider.AddFieldOfView(board.BoardParam);
            rider.FieldOfView().IsDirty = true;
            if (rider.HasFieldOfNightVision()) rider.FieldOfNightVision().IsDirty = true;
            rider.JoinOnBoard();
            if (!rider.HasAddress()) rider.AddAddress(at);
            if (!rider.HasDirection()) rider.AddDirection(direction);
            rider.AddSightingState(SightingStateComponent.Status.Visible);
            Body(rider)?.Show();
            if (rider.HasTurnStatus()) rider.AddTurnStatus(rested ? TurnStatusComponent.Type.Unused : TurnStatusComponent.Type.Used);
            if (rested && rider.HasTimeUnits()) rider.AddTimeUnits(rider.TimeUnits().Minimum, Mathf.Round(rider.TimeUnits().Maximum * timeUnits), rider.TimeUnits().Maximum);
            if (damage > 0 && rider.HasHitPoints())
            {
                float loss = Mathf.Min(damage, rider.HitPoints().Value - 1);
                if (loss > 0) rider.DeltaHitPoints(-loss);
            }
            MarkExtractable(rider, at);
        }

        // ---- the course of a mission ----

        public override void Tick(World world)
        {
            var riders = Machines.Combatants().Where(IsRider).ToList();
            Inside.Clear();
            foreach (Entity rider in riders)
            {
                Entity machine = MachineOf(rider);
                if (machine != null) { if (Keep(rider, machine)) SayOnce("repair" + world.GetHashCode(), $"{Machines.NameOf(rider)} was put back inside"); }
                else Orphan(rider);
            }
            // Not while the game still loads: a mission that is won ends at once only in the player's turn.
            if (!_loaded || !Machines.Ready) return;
            var course = world.GetSystem<GroundCombatLogicSystem>();
            if (!course.IsInPhase(GCPhases.TURN_CONTROL) || !course.IsInStep(Steps.MAIN)) return;
            _loaded = false;
            try { DeliverLoaded(); }
            catch (Exception e) { Overhaul.ErrorOnce("machines.deliverLoaded", e); }
        }

        // His machine is gone. Tried again until there is a tile.
        private void Orphan(Entity rider)
        {
            Inside.Add(rider);
            if (!rider.HasAddress()) { SayOnce("noaddress", $"{Machines.NameOf(rider)} has no address and cannot be put down"); return; }
            if (Leave(rider, rider.Address().value, null, _damage, _tuAfter, true))
            {
                Say($"{Machines.NameOf(rider)} got out of the wreck with {rider.HitPoints().Value:0} hit points");
                Machines.Toast($"{Machines.NameOf(rider)} climbs out of the wreck.");
            }
            else SayOnce("notile" + Machines.NameOf(rider), $"no free tile for {Machines.NameOf(rider)} near the wreck, tried again");
        }

        internal void Follow(Entity machine)
        {
            if (!Live || !Machines.IsBig(machine) || Inside.Count == 0) return;
            try { foreach (Entity rider in RidersOf(machine)) Keep(rider, machine); }
            catch (Exception e) { Fail("follow", e); }
        }

        internal void NewTurn()
        {
            if (!Live) return;
            try
            {
                foreach (Entity rider in Machines.Combatants().Where(IsRider))
                {
                    Write(rider, RESTED, 1);
                    Entity machine = MachineOf(rider);
                    if (machine != null) Keep(rider, machine);
                }
            }
            catch (Exception e) { Fail("turn", e); }
        }

        // The set of riders from their notes, nothing else.
        internal static void MarkInside()
        {
            if (!MachinesModule.Riders.Live) return;
            foreach (Entity rider in Machines.Combatants().Where(IsRider)) Inside.Add(rider);
        }

        internal void Loaded()
        {
            if (!Live) return;
            try
            {
                int n = Machines.Combatants().Count(IsRider);
                if (n == 0) return;
                Tick(Machines.World);
                _loaded = true;
                Say($"game loaded, {n} riders are back in their seats");
            }
            catch (Exception e) { Fail("load", e); }
        }

        // Notes of an earlier mission: a history goes home with its soldier and comes back. Not after a load.
        internal static void ForgetMission()
        {
            foreach (Entity e in Machines.Combatants().Where(c => c.HasHistory())) foreach (string key in new[] { ID, IN, RESTED }) e.History().value.Remove(key);
        }

        // While this part, 'size' or 'hud' is off or has failed: nobody stays locked in, also in a mission loaded later. Tried again until there is a tile.
        internal static void Rescue()
        {
            foreach (Entity rider in Machines.Combatants().Where(IsRider).ToList())
            {
                if (!rider.HasAddress()) { Overhaul.ErrorOnce("machines.noaddress", new InvalidOperationException(Machines.NameOf(rider) + " has no address and cannot be put down")); continue; }
                if (Leave(rider, rider.Address().value, MachineOf(rider), 0, 1, true)) Overhaul.Log.Error($"[xobig] part of the module is off, {Machines.NameOf(rider)} got out");
            }
        }

        // Nobody may stay locked in because this part has failed. Whoever finds no tile now is tried again by Rescue.
        protected override void OnFail(World world)
        {
            if (world == null) return;
            Rescue();
            Inside.Clear();
        }

        // ---- hooks ----

        private static bool Sits(Entity e) => Inside.Count > 0 && e != null && MachinesModule.Riders.Live && Inside.Contains(e);

        public static bool SeesPrefix(Entity combatant, ref bool __result)
        {
            if (!Sits(combatant)) return true;
            __result = false;
            return false;
        }

        public static bool ViewPrefix(Entity unit, ref bool __result)
        {
            if (!Sits(unit)) return true;
            __result = false;
            return false;
        }

        // Fire and gas ask for the address, and his is the middle of the machine.
        public static bool HazardPrefix(Entity actor, ref bool __result)
        {
            if (!Sits(actor)) return true;
            __result = false;
            return false;
        }

        public static bool FlybyPrefix(Entity collateralTarget, ref float __result)
        {
            if (!Sits(collateralTarget)) return true;
            __result = 0;
            return false;
        }

        // Selecting a rider (portrait, number key, next soldier) selects his machine.
        public static void SelectPrefix(ref Entity selectedCombatant)
        {
            if (Inside.Count == 0 || selectedCombatant == null || !Inside.Contains(selectedCombatant) || !MachinesModule.Riders.Live) return;
            try { selectedCombatant = MachineOf(selectedCombatant) ?? selectedCombatant; }
            catch (Exception e) { MachinesModule.Riders.Fail("select", e); }
        }

        // The number key with the inventory open asks for his own inventory before it selects him.
        public static void InventoryPrefix(DisplayInventoryOperationRequest c)
        {
            if (Inside.Count == 0 || !MachinesModule.Riders.Live || !c.Actor.IsSet || !Inside.Contains(c.Actor.Value)) return;
            try { if (MachineOf(c.Actor.Value) is Entity machine) Asked.Invoke(c, new object[] { (Artitas.Utils.Optional<Entity>)machine }); }
            catch (Exception e) { MachinesModule.Riders.Fail("inventory", e); }
        }

        // Nobody panics in his seat: the act would run on somebody who is not on the map.
        public static bool MoralePrefix(Entity target) => Inside.Count == 0 || !MachinesModule.Riders.Live || !Inside.Contains(target);

        // The other side does not know who sits inside.
        public static void EnemiesPostfix(AlignmentComponent.Alignment alignment, ref IEnumerable<Entity> __result)
        {
            if (Inside.Count == 0 || alignment != AlignmentComponent.Alignment.Hostile || __result == null || !MachinesModule.Riders.Live) return;
            __result = __result.Where(e => !Inside.Contains(e));
        }

        // Data raids: when the machine stops in the extraction zone, first what its riders carry, then the machine itself, whose turn
        // also asks whether that is enough. The game checks the zone; a rider has the address of his machine.
        public static void DeliverPrefix(CaptureResourcesPlayerGCObjective __instance, MovementFinishedReport @event)
        {
            if (!MachinesModule.Riders.Live || !Machines.IsBig(@event.Actor)) return;
            try
            {
                foreach (Entity rider in RidersOf(@event.Actor))
                    __instance.TransferCollectedItemsFromInventoryToMissionEntityOnEnteringExtractionZone(new MovementFinishedReport(rider, @event.EndAddress, @event.StartAddress));
            }
            catch (Exception e) { Overhaul.ErrorOnce("machines.deliver.all", e); }
        }

        public static void MissionEndPrefix() => EverybodyOut();
        public static void TeleportPrefix() => EverybodyOut();

        // Before the game asks who stands where the map can be left. Each rider is put down on the middle of his machine, all on
        // one tile: he and what he carries come home or stay behind exactly as it does, and as the abort window has said. Beside it
        // he could stand outside the dropship and be lost. If one fails, he keeps the address of the machine and still counts so.
        private static void EverybodyOut()
        {
            try // the end of the mission waits for this, so nothing may leave it
            {
                if (Machines.World == null || Machines.Board == null || !MachinesModule.Riders.Live) return;
                int n = 0;
                foreach (Entity rider in Machines.Combatants().Where(e => IsRider(e) && e.HasAddress()).ToList())
                {
                    Address at = MachineOf(rider)?.Address()?.value ?? rider.Address().value;
                    try
                    {
                        PutDown(rider, at, at, 0, 1);
                        n++;
                    }
                    catch (Exception e)
                    {
                        Overhaul.ErrorOnce("machines.missionend", e);
                        if (!rider.HasAddress()) rider.AddAddress(at); // without one the game would forget him
                    }
                }
                if (n > 0) MachinesModule.Riders.Say($"the mission ends, {n} riders count as being where their machine is");
            }
            catch (Exception e) { Overhaul.ErrorOnce("machines.missionend.all", e); }
        }

        // The machine leaves the map: the same for everybody inside.
        public static void ExtractedPrefix(ExtractionAct __instance)
        {
            if (!MachinesModule.Riders.Live || !Machines.IsBig(__instance.Actor)) return;
            try
            {
                var riders = RidersOf(__instance.Actor);
                foreach (Entity rider in riders)
                {
                    Inside.Remove(rider);
                    Write(rider, IN, 0);
                    rider.History().MarkAsExtracted();
                    if (rider.HasSelector()) rider.DetachFromSelector();
                    if (rider.HasController()) rider.DetachFromController();
                    rider.World.QueueEvent(new CombatantExtractedReport(rider));
                }
                if (riders.Count > 0) MachinesModule.Riders.Say($"{riders.Count} riders left the map with their machine");
            }
            catch (Exception e) { MachinesModule.Riders.Fail("extraction", e); }
        }
    }
}
