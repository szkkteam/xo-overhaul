using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Systems;
using Artitas.Utils;
using Common.Boards;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using Common.Mechanics.Factions;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Enemies
{
    // Behaviour of our own enemy units. No hooks, only a system in the ground combat world.
    internal sealed class EnemiesModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;
        public string Start(string modPath, Harmony harmony) => "swarm drones detonate next to their enemies";
        public void Stop() { }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<KamikazeSystem>();
        }
    }

    // A swarm drone that ends its side's turn next to an enemy it can see destroys itself. The explosion is the
    // drone's own death effect (EnvironmentEffect in its template); a drone without one never does this.
    // Fairness rule: one blast never kills a healthy soldier, two do. So nobody is hit by more than one blast of this
    // kind per turn, counting the drones that a blast sets off in a chain.
    public class KamikazeSystem : EventSystem
    {
        private const string RANK = "drone"; // vanilla cyberdrones have the species drone too, but other ranks
        private const float MARGIN = 0.5f;   // tiles; blasts spread by cells, not by an exact circle

        private Family _combatants;

        public override void OnInitialize()
        {
            base.OnInitialize();
            _combatants = World.RegisterFamily(Matcher.All<BodyIdentifierComponent, LifeStatusComponent, ControllerLink, AddressComponent>());
        }

        // The step in which the game applies bleeding, right after it.
        [Subscriber(Priority = int.MaxValue - 1)]
        public void OnTurnEnd(PhaseStepReport<GCPhases.TurnEnd, Steps.Main> report)
        {
            try
            {
                Entity owner = report.GetParameter0<GCTurnParameters>().TurnOwner;
                var alive = _combatants.Where(c => c.IsCombatantConsciousOnBoard()).ToList();
                var drones = alive.Where(IsSwarmDrone).ToList();
                var spent = new HashSet<Entity>();
                var hurt = new HashSet<Entity>();
                Entity player = World.GetPlayer(XenonautsConstants.Players.XENONAUT);
                foreach (Entity unit in drones)
                {
                    Entity drone = unit;
                    if (spent.Contains(drone) || !drone.IsLinkedToController(owner) || BlastRange(drone) <= 0 || AndronxSystem.IsDown(drone) || !HasEnemyBeside(drone)) continue;
                    var chain = Chain(drone, drones);
                    var hits = alive.Where(c => c.IsHostileTo(drone)).Select(c => new { Victim = c, Blasts = chain.Count(d => InBlast(d, c)) }).Where(h => h.Blasts > 0).ToList();
                    if (hits.Any(h => h.Blasts > 1 || hurt.Contains(h.Victim))) continue;
                    spent.UnionWith(chain);
                    hurt.UnionWith(hits.Select(h => h.Victim));
                    if (!ShowAndDetonate(report, player, owner, drone)) report.AddPromise(() => Detonate(drone));
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("enemies.OnTurnEnd", e); }
        }

        // As bleeding does it: the camera moves to a unit the player can see, and waits after the blast. False = not queued.
        private bool ShowAndDetonate(IPhaseReport report, Entity player, Entity owner, Entity drone)
        {
            try
            {
                var camera = World.GetSystem<CameraPanQueueSystem>();
                if (camera == null || player == null || !owner.Equals(player) && !player.FieldOfView().Overlaps(drone.Address())) return false;
                camera.SetGroup(CameraPanQueueSystem.CAMERA_GROUP_TURN_END_ID, CameraPanQueueSystem.CAMERA_GROUP_TURN_END_PAN_DURATION, CameraPanQueueSystem.CAMERA_GROUP_TURN_END_PAUSE_DURATION);
                camera.AddCameraPan(report, CameraPanQueueSystem.CAMERA_GROUP_TURN_END_ID, drone, () => Detonate(drone), () => !drone.IsCombatantConsciousOnBoard());
                return true;
            }
            catch (Exception e) { Overhaul.ErrorOnce("enemies.ShowAndDetonate", e); return false; }
        }

        private static void Detonate(Entity drone)
        {
            try { if (drone.IsCombatantConsciousOnBoard()) drone.HitPointsToMinimum(); }
            catch (Exception e) { Overhaul.ErrorOnce("enemies.Detonate", e); }
        }

        // The drone and every other drone its blast would set off, directly or through others.
        private static HashSet<Entity> Chain(Entity first, List<Entity> drones)
        {
            var chain = new HashSet<Entity> { first };
            var open = new Queue<Entity>(chain);
            while (open.Count > 0)
            {
                Entity next = open.Dequeue();
                foreach (Entity other in drones)
                    if (!chain.Contains(other) && InBlast(next, other)) { chain.Add(other); open.Enqueue(other); }
            }
            return chain;
        }

        private static bool IsSwarmDrone(Entity unit) =>
            unit.Get<Rank>()?.value == RANK && unit.BodyIdentifier().species?.Is(Species.Drone()) == true;

        private static float BlastRange(Entity drone) =>
            (drone.EnvironmentEffect() ?? Enumerable.Empty<IEnvironmentEffect>()).OfType<EnvironmentEffect>().SelectMany(e => e.Handler)
                .OfType<DamageEnvironmentEffect>().Select(h => (h.Damage as ExplosionDamage)?.explosionRange ?? 0).DefaultIfEmpty(0).Max();

        private static bool InBlast(Entity drone, Entity other)
        {
            Address at = drone.Address().value;
            return Cells(other).Any(c => c.floor == at.floor && c.EuclidTileDistanceTo(at) <= BlastRange(drone) + MARGIN);
        }

        private static bool HasEnemyBeside(Entity drone)
        {
            Address at = drone.Address().value;
            return drone.VisibleEnemies().Any(e => Cells(e).Any(c => at.IsTileAdjacent(c)));
        }

        private static IEnumerable<Address> Cells(Entity unit) =>
            unit.HasFootprint() ? (IEnumerable<Address>)unit.Footprint() : new[] { unit.Address().value };
    }
}
