using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Components;
using Common.Mechanics.Factions;
using Common;
using Strategy.Systems;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.Utils;

namespace XoOverhaul.Soldiers
{
    // What medals and mutations share: notes on the History component (string -> float), which is saved with the soldier,
    // copied into a mission and copied back, and points added to the six stats.
    internal static class SoldierStore
    {
        public static int Read(HistoryComponent history, string key) =>
            history != null && history.ContainsKey(key) ? (int)Math.Round(history[key]) : 0;

        public static string Points(int points, Stat stat) => (points < 0 ? "" : "+") + points + " " + stat.Label;

        // Only from the landed team's "start" until the results are in the soldiers. Results overwrite stats and History but
        // NOT Time Units, so nothing may be added or taken in between. A site that waits on the map is a mission of another
        // class and does not count; the fight works on copies made at its start, so whatever a soldier got at home before
        // comes back with him.
        internal static bool HasOpenGroundMission(World world) =>
            world.GetSystem<MissionSystem>().GetMissions().Any(m =>
                m.Mission().Is<GroundCombatMission>() && !m.IsMemberOfMarkedForCleanup() && !m.IsMemberOfMarkedForDeletion());

        internal static bool IsLivingSoldier(Entity actor)
        {
            var hp = actor.Get<HitPoints>();
            return hp != null && !hp.AtMinimum()
                && actor.IsSoldier() // combat rating above 0: no scientists or engineers
                && actor.Get<HistoryComponent>()?.IsMia() != true // level-ups come before the soldier leaves the mission
                && !actor.HasRecoverable() // rescued people on their way home
                && ActorAssignmentSystem.IsActorActive(actor)
                && actor.IsLinkedToBigCheese(XenonautsConstants.Players.XENONAUT);
        }

        // Writes `history` and the changed stats into the soldier. What he really got is noted under Key + stat; without a
        // Key nothing is noted (points taken back).
        internal static void AddPoints(Entity actor, HistoryComponent history, IEnumerable<(string Key, Stat Stat, int Points)> points)
        {
            var changed = new Dictionary<Stat, RangeComponent>();
            var gained = new Dictionary<Stat, int>();
            foreach (var (key, stat, value) in points)
            {
                if (!changed.TryGetValue(stat, out var range))
                {
                    range = Copy(actor.Get(stat.Component) as RangeComponent) ?? throw new InvalidOperationException($"soldier has no {stat.Component.Name}");
                    changed[stat] = range;
                    gained[stat] = 0;
                }
                float before = range.Value; // a lower maximum may pull it down by itself
                if (stat.RaisesMaximum) range.Maximum += value;
                range.Value = Math.Min(before + value, range.Maximum);
                int got = (int)Math.Round(range.Value - before);
                gained[stat] += got;
                if (key != null) history.Set(key + stat.Key, got);
            }

            // Bookkeeping first: if writing a stat ever fails, points are missing instead of being granted every hour.
            actor.Add(history);
            foreach (var pair in changed)
            {
                actor.Add(pair.Value);
                if (!(pair.Value is UnmodifiedHitPoints)) continue;
                var hp = Copy(actor.Get<HitPoints>());
                float health = hp.Value;
                // Taking points back hurts nobody. A wounded soldier has a lowered maximum (GroundCombatMission.RecoveryPhase),
                // so his Health only comes down to what a healthy man of his would have.
                hp.Maximum = gained[pair.Key] > 0 ? hp.Maximum + gained[pair.Key] : Math.Max(1, Math.Min(hp.Maximum, pair.Value.Value));
                hp.Value = Math.Min(hp.Maximum, gained[pair.Key] > 0 ? health + gained[pair.Key] : health);
                actor.Add(hp);
            }
        }

        internal static T Copy<T>(T component) where T : class, IComponent => (T)((ICloneable)component)?.Clone();
    }
}
