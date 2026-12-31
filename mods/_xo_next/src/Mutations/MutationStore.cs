using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common;
using Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Mutations
{
    // What a soldier carries, on his History (SoldierStore):
    //   xo.mut.<id>             1
    //   xo.mutgot.<id>.<key>    points really added or lost, with the rejection (not for MutationConfig.PerMission)
    internal static class MutationStore
    {
        private const string HAS = "xo.mut.", GOT = "xo.mutgot.";

        // A drawback never pushes a value below this.
        private static readonly Dictionary<string, float> Least = new Dictionary<string, float> { ["timeUnits"] = 30, ["hitPoints"] = 20 };
        private const float LEAST = 5;

        public static bool Has(HistoryComponent history, Mutation m) => history != null && history.ContainsKey(HAS + m.Id);

        public static int Count(HistoryComponent history) => history?.value.Keys.Count(k => k.StartsWith(HAS, StringComparison.Ordinal)) ?? 0;

        // All points of mutations in one of the six stats.
        public static int Points(HistoryComponent history, Stat stat) =>
            history == null ? 0 : (int)Math.Round(history.value.Where(p => p.Key.StartsWith(GOT, StringComparison.Ordinal) && p.Key.EndsWith("." + stat.Key, StringComparison.Ordinal)).Sum(p => p.Value));

        // Of all his mutations together.
        public static int PerMission(MutationConfig config, HistoryComponent history, string key) =>
            config.Mutations.Where(m => m.Effect.ContainsKey(key) && Has(history, m)).Sum(m => m.Effect[key]);

        // What this soldier got from it.
        public static string Effect(HistoryComponent history, Mutation m) =>
            MutationConfig.Text(MutationConfig.Labels.Keys
                .Select(k => new KeyValuePair<string, int>(k, MutationConfig.PerMission.Contains(k)
                    ? (m.Effect.TryGetValue(k, out int v) ? v : 0) : SoldierStore.Read(history, GOT + m.Id + "." + k)))
                .Where(p => p.Value != 0).OrderByDescending(p => p.Value));

        // What the next injection would cost this soldier.
        public static Dictionary<string, int> Drawback(MutationConfig config, Entity actor, Mutation m)
        {
            var history = actor.Get<HistoryComponent>();
            if (!config.Drawbacks) return new Dictionary<string, int>();
            var all = new Dictionary<string, int>(m.Drawback);
            if (all.TryGetValue(MutationConfig.HEALTH_PERCENT, out int percent))
            {
                all.Remove(MutationConfig.HEALTH_PERCENT);
                all.TryGetValue("hitPoints", out int health);
                all["hitPoints"] = health + (int)Math.Round(actor.Get<UnmodifiedHitPoints>().Value * percent / 100f);
            }
            if (IsRejected(config, history))
            {
                all.TryGetValue("bravery", out int bravery);
                all["bravery"] = bravery + config.RejectionBravery;
            }
            return all;
        }

        public static bool IsRejected(MutationConfig config, HistoryComponent history) =>
            config.Drawbacks && config.RejectionBravery != 0 && Count(history) + 1 >= config.RejectionFrom;

        // Everything is worked out before anything is written; consume() takes the serum in between and may throw.
        public static void Inject(Entity actor, MutationConfig config, Mutation m, float healthAfter, Action consume)
        {
            var history = Copy(actor.Get<HistoryComponent>());
            var points = Drawback(config, actor, m);
            foreach (var p in m.Effect) points[p.Key] = p.Value + (points.TryGetValue(p.Key, out int lost) ? lost : 0);
            history.Set(HAS + m.Id, 1);

            var changed = new List<IComponent>();
            float health = 0;
            foreach (var p in points)
            {
                if (MutationConfig.PerMission.Contains(p.Key)) continue;
                float got;
                if (p.Key == MutationConfig.KINETIC)
                {
                    var all = Copy(actor.Get<ResistancesComponent>());
                    var type = DataLoadedEnums.DamageType.Kinetic();
                    var old = all.value.TryGetValue(type, out var r) && r != null ? r : new XRange(0, 0, 100);
                    float value = Math.Max(old.Minimum, Math.Min(old.Value + p.Value, 100));
                    got = value - old.Value;
                    all.value[type] = new XRange(old.Minimum, value, Math.Max(old.Maximum, value));
                    changed.Add(all);
                }
                else if (p.Key == MutationConfig.DEFENCE)
                {
                    // Soldiers come with 0 of 0, so the maximum goes up as well.
                    var defence = Copy(actor.Get<Defence>()) ?? new Defence(0, 0, 0);
                    float before = defence.Value;
                    defence.Maximum = Math.Max(defence.Maximum, before + p.Value);
                    defence.Value = before + p.Value;
                    got = defence.Value - before;
                    changed.Add(defence);
                }
                else
                {
                    var stat = Stat.ByKey(p.Key);
                    var range = Copy(actor.Get(stat.Component) as RangeComponent) ?? throw new InvalidOperationException($"soldier has no {stat.Component.Name}");
                    float before = range.Value;
                    if (stat.RaisesMaximum && p.Value > 0) range.Maximum += p.Value;
                    float least = Math.Min(before, Least.TryGetValue(p.Key, out float l) ? l : LEAST);
                    float after = Math.Max(least, Math.Min(before + p.Value, range.Maximum));
                    got = after - before;
                    range.Value = after;
                    if (stat.RaisesMaximum && got < 0) range.Maximum += got;
                    if (range is UnmodifiedHitPoints) health = got;
                    changed.Add(range);
                }
                history.Set(GOT + m.Id + "." + p.Key, (float)Math.Round(got));
            }

            // Wounded means: current health below half of UnmodifiedHitPoints.Value, which is always the full amount.
            var hp = Copy(actor.Get<HitPoints>());
            var full = changed.OfType<UnmodifiedHitPoints>().FirstOrDefault() ?? actor.Get<UnmodifiedHitPoints>();
            float weak = Math.Max(1, (float)Share(full.Value, healthAfter));
            hp.Value = Math.Min(hp.Value, weak); // before the maximum, which may go down
            hp.Maximum += health;
            changed.Add(hp); // last: the infirmary looks at both

            consume();
            actor.Add(history); // first: if a write below fails, points are missing instead of being given twice
            foreach (var component in changed) actor.Add(component);
        }

        // The whole points of a share of the full health. 70/100f is slightly less than 0.7: without the rounding 70 % of 50 would be 34.
        internal static double Share(float full, float part) => Math.Floor(Math.Round((double)full * part, 3));

        private static T Copy<T>(T component) where T : class, IComponent => (T)((ICloneable)component)?.Clone();
    }
}
