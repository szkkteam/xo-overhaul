using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Mechanics.Factions;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.Utils;

namespace XoOverhaul.BigWings
{
    /// <summary>
    /// Every formation of a map has three places (odd) or two (even), and one aircraft too many throws. The battle, its redeployment and
    /// the auto-resolve all start here, so the missing places are added here, only as many as this squadron needs: the game picks at random
    /// among free places, so a squadron that fits stays exactly where it was.
    /// No switch: alien wings of four and five come with our data, and a save may hold a squadron of five.
    /// </summary>
    internal static class Points
    {
        internal const float APART = 1.75f; // closest two places of the vanilla maps stand to each other: 2
        private static World _strategy;

        internal static void Hook(Harmony h)
        {
            var t = typeof(StrategyToACMissionStartParameters);
            h.Patch(WingsModule.Need(t, "CreateFormationsAndSpawnPointsForPlayer"), postfix: new HarmonyMethod(typeof(Points), nameof(FormationsPostfix)));
            h.Patch(WingsModule.Need(t, "StrategyToAC"), prefix: new HarmonyMethod(typeof(Points), nameof(StartPrefix)), finalizer: new HarmonyMethod(typeof(Points), nameof(StartFinalizer)));
        }

        private static void StartPrefix(World strategyWorld) { _strategy = strategyWorld; }
        private static void StartFinalizer() { _strategy = null; }

        private static void FormationsPostfix(World world, XenonautsConstants.Players player, List<Entity> __result)
        {
            if (_strategy == null) return;
            try
            {
                Entity mission = _strategy.GetSystem<AirCombatDriverSystem>().Parameters.Activity.ActivityController();
                int size = mission.GetPlayerAirForces(player).Count(a => a.HasSquadron());
                foreach (Entity formation in __result) if (formation.HasSpawnPoints()) Fill(world, formation, size);
            }
            catch (Exception e) { Overhaul.ErrorOnce("BigWings.Points", e); }
        }

        private static void Fill(World world, Entity formation, int size)
        {
            var have = formation.SpawnPoints().ToList();
            if (have.Count >= size) return;
            Entity lead = have.FirstOrDefault(p => p.ACSpawnPoint().supportedMembers == ACSpawnPointComponent.Member.SquadronLeader) ?? have[0];
            var rest = have.Where(p => p != lead).ToList();
            var from = lead.Transformation();
            foreach (Vector3 at in Extend(from.position, from.rotation * Vector3.right, rest.Select(p => p.Transformation().position).ToList(), size - have.Count))
                Template.CreateSpawnPoint(ACSpawnPointComponent.Member.AnySquadronEscort, at, from.rotation, from.localScale).Create(world).LinkToFormation(formation);
        }

        /// <summary>Places behind the escorts, seen from the leader, so that a line stays a line and a V stays a V. With one escort the other side is used too.</summary>
        internal static List<Vector3> Extend(Vector3 lead, Vector3 right, List<Vector3> escorts, int more)
        {
            var arms = new List<(Vector3 At, Vector3 Dir, float Step)>();
            foreach (var e in escorts) { Vector3 d = e - lead; d.y = 0; if (d.sqrMagnitude > 0.01f) arms.Add((e, d.normalized, Mathf.Clamp(d.magnitude, 2f, 3f))); }
            if (arms.Count == 0) arms.Add((lead, right, 2.5f));
            if (arms.Count == 1) arms.Add((lead, -arms[0].Dir, arms[0].Step));
            var taken = new List<Vector3>(escorts) { lead }; var made = new List<Vector3>();
            for (int i = 0; made.Count < more; i++)
            {
                var arm = arms[i % arms.Count]; Vector3 at = arm.At;
                do at += arm.Dir * arm.Step; while (taken.Any(t => (t - at).sqrMagnitude < APART * APART));
                taken.Add(at); made.Add(at);
            }
            return made;
        }
    }
}
