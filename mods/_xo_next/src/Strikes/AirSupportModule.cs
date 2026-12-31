using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Util;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.Strikes
{
    // Once xo_fs_airstrike is finished, a fighter of ours on patrol over the site gives the squad one airstrike marker when the mission starts: bombs if one of them carries
    // them, else guns. If there is none of ours, but hunters of theirs, whoever in the crew carries a lance beacon gets a second one.
    // The marker is an item like any other; the direction of a strafing run is a note on its mark, which lives for one round.
    internal sealed class AirSupportModule : IModule
    {
        private const string PROJECT = "projects/research/xo_fs_airstrike";
        internal static readonly float REACH = 2 * StrategyConstants.THREAT_RANGE; // the game ends a flight up to THREAT_RANGE before its target
        internal static float Near = REACH; // changed by tests only
        private const float ALIEN_NEAR = 48; // as far as their hunters look
        private const int TILES = 9;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            Strike.Load(modPath);
            harmony.Patch(Tools.Method(typeof(StrategyToGCMissionStartParameters), "Create"), postfix: new HarmonyMethod(typeof(AirSupportModule), nameof(HandOut)));
            ZoneHooks.LineOf = Line;
            return $"1/1 hook, {Strike.Planes.Count} aircraft types with a strike";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<AirSupportSystem>();
        }

        public void Stop() => ZoneHooks.LineOf = null;

        public static void HandOut(Entity activity, StrategyToGCMissionStartParameters __result)
        {
            try
            {
                var creator = activity.ActivityController()?.Value?.MissionCreator()?.Value;
                if (creator == null || (bool)creator.HasPreviousMission()) return; // a later stage: the marker came with the first
                var site = (creator.Mission().value as IMissionWithPositionContext)?.GetPosition() ?? Optional<Vector3>.None;
                if (!site.IsSet || Sky.IsClosed(__result.gcStateConfig)) return;
                World world = activity.World;
                var ours = Around(world.GetSystem<XenonautSquadronSystem>().GetSquadrons(), site.Value, Near)
                    .SelectMany(s => s.SquadronMembers()).Where(m => m.DropshipIdentifier().Is(DropshipIdentifier.None()))
                    .Select(m => Strike.Planes.TryGetValue(m.XenonautAircraftType()?.value ?? "", out var kind) ? kind : null).Where(k => k != null).ToList();
                if (ours.Count > 0)
                {
                    // Without the research they only keep the hunters away.
                    if (Tools.IsFinished(world, PROJECT)) Give(__result, ours.Contains("bombs") ? Strike.BOMBS : Strike.GUNS);
                    return;
                }
                if (Around(world.GetSystem<AlienSquadronSystem>().GetSquadrons(), site.Value, ALIEN_NEAR).Any(s => s.SquadronMembers().All(IsHunter))) SecondBeacon(__result);
            }
            catch (Exception e) { Overhaul.ErrorOnce("airsupport.HandOut", e); }
        }

        private static IEnumerable<Entity> Around(IEnumerable<Entity> squadrons, Vector3 site, float range) => squadrons.Where(s => s.IsAlive() && s.HasPosition() && s.HasSquadronMembers()
            && s.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Airborne) && GeoscapeNavigationSystem.DistanceToTarget(s.Position().value, site).magnitude <= range).ToList();

        private static bool IsHunter(Entity ufo) => new[] { "Fighter", "Interceptor", "Defender" }.Contains(ufo.UFOType()?.value);

        private static void Give(StrategyToGCMissionStartParameters mission, string id)
        {
            var asset = AssetReference.Asset<Template>("item/weapon/" + id, GameScreens.GroundCombat);
            if (!asset.Exists()) { Overhaul.Log.Error($"[xo] airsupport: there is no item {id}, no marker"); return; }
            // On the belt, where the buttons for throwing are made; to the one with the most room there.
            int Belt(CombatantConfig c) => c.Items.Count(i => CombatantSlots.Belt().Equals(i.slot));
            var soldier = Actors(mission, XenonautsConstants.Players.XENONAUT).Where(c => Species.Human().Equals(c.Combatant.Get().Get<BodyIdentifierComponent>()?.species)).OrderBy(Belt).FirstOrDefault();
            if (soldier == null) return;
            var item = ((IReference<Template>)asset).Wrap();
            item.Exclude(typeof(RecoveredItemsComponent)); // if he does not throw it, it does not end up in the stores
            soldier.Items.Add(new ItemConfig { itemTemplate = item.AsReference(), slot = CombatantSlots.Belt() });
            Overhaul.Log.Error($"[xo] airsupport: a fighter is on station, one {id} for the squad");
        }

        private static void SecondBeacon(StrategyToGCMissionStartParameters mission)
        {
            foreach (var alien in Actors(mission, XenonautsConstants.Players.ALIEN))
            {
                var beacon = alien.Items.FirstOrDefault(i => Strike.Same(Strike.FileOf(i.itemTemplate), Strike.BEACON));
                if (beacon == null) continue;
                alien.Items.Add(new ItemConfig { itemTemplate = beacon.itemTemplate, slot = beacon.slot });
                Overhaul.Log.Error("[xo] airsupport: alien hunters over the site and none of ours, one more lance beacon for the crew");
                return;
            }
        }

        private static IEnumerable<CombatantConfig> Actors(StrategyToGCMissionStartParameters mission, XenonautsConstants.Players side) =>
            mission.players.Where(p => p.name.Equals(side)).SelectMany(p => p.actors).Where(a => a?.Items != null && a.Combatant != null).ToList();

        // Nine tiles in the direction of the throw with the marker in the middle. It begins three tiles from the thrower at the nearest (or at
        // the marker, if that is nearer), and what is missing there is added at the far end. A tile under a roof is left out.
        internal static List<Address> Line(Board board, Address from, Address marker)
        {
            int di = (marker.i - from.i) / 2, dj = (marker.j - from.j) / 2, steps = Math.Max(Math.Abs(di), Math.Abs(dj));
            if (steps == 0) { dj = 1; steps = 1; }
            int first = Math.Max(-(TILES / 2), Math.Min(0, 3 - steps));
            return Enumerable.Range(first, TILES)
                .Select(k => new Address(marker.floor, marker.i + 2 * Mathf.RoundToInt((float)k * di / steps), marker.j + 2 * Mathf.RoundToInt((float)k * dj / steps), board.BoardParam))
                .Where(a => a.isValid && a.addressType == AddressType.Centre && ZoneHooks.OnMap(board, a) && !UnderRoof(board, a)).ToList();
        }

        private static bool UnderRoof(Board board, Address a)
        {
            for (int floor = a.floor + 1; floor < board.BoardParam.floors; floor++)
                if (board.IsAnySet(new Address(floor, a.i, a.j, board.BoardParam), Layer.Floor)) return true;
            return false;
        }
    }

    // Says at the start of the mission who carries the marker.
    public class AirSupportSystem : EventSystem
    {
        [Subscriber]
        public void OnMissionBegin(PhaseStepReport<GCPhases.GameBegin, Steps.End> report)
        {
            try
            {
                if (Sky.Closed(World) != null) return;
                foreach (Entity soldier in World.FindGroup<CombatantsGroup>().Where(c => Tools.IsOurs(c) && c.HasInventorySlots()).ToList())
                    foreach (string id in soldier.InventorySlots().GetInventory().Select(i => Strike.FileOf(i)).Where(f => Strike.Same(f, Strike.GUNS) || Strike.Same(f, Strike.BOMBS)).ToList())
                        Tools.Toast(World, $"Air support is on station: {soldier.Name().value} carries the {Strike.OfItem(id).Name}.");
            }
            catch (Exception e) { Overhaul.ErrorOnce("airsupport.OnMissionBegin", e); }
        }
    }
}
