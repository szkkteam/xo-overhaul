using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Components;
using Xenonauts.Common.Components.Combatant;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    // Soldiers of saves up to version 2.3.0: the points of their tracks go, and medals and awards give what they give today.
    // Those of 2.4.0: the abilities are others now, so whoever has chosen may choose again, once.
    // Every note is changed together with the points, so a second run finds nothing to do.
    internal static class Upkeep
    {
        // xo.track, xo.ver, xo.skill.<id>, xo.got.<id>.<stat> = points really added for a skill
        private const string VER = "xo.ver", TRACK = "xo.track", SKILL = "xo.skill.", GOT = "xo.got.";
        private const int OLD = 1;

        // True: he may choose again.
        public static bool Run(MedalConfig config, Entity soldier)
        {
            var now = soldier.Get<HistoryComponent>();
            if (now == null) return false;
            var history = SoldierStore.Copy(now);
            var points = new List<(string Key, Stat Stat, int Points)>();

            // Takes the points noted under this and forgets the notes.
            void TakeBack(string prefix)
            {
                foreach (var note in history.value.Where(p => p.Key.StartsWith(prefix, StringComparison.Ordinal)).ToList())
                {
                    points.Add((null, Stat.ByKey(note.Key.Substring(note.Key.LastIndexOf('.') + 1)), -(int)Math.Round(note.Value)));
                    history.value.Remove(note.Key);
                }
            }

            // The points of a medal were not noted. Whoever stands at the most a stat can be may have got fewer or none: he keeps them.
            bool AtMost(Stat stat) => !stat.RaisesMaximum && soldier.Get(stat.Component) is RangeComponent r && r.Value >= r.Maximum;

            TakeBack(GOT);
            var notes = history.value.Keys.Where(k => k == VER || k == TRACK || k.StartsWith(SKILL, StringComparison.Ordinal)).ToList();
            foreach (var note in notes) history.value.Remove(note);

            var medals = config.Medals.Values.Where(m => SoldierStore.Read(history, MedalStore.THEMED + m.Id) == OLD).ToList();
            foreach (var medal in medals)
            {
                points.AddRange(medal.Was.Where(s => !AtMost(s.Key)).Select(s => ((string)null, s.Key, -s.Value)).Concat(medal.Stats.Select(s => ((string)null, s.Key, s.Value))));
                history.Set(MedalStore.THEMED + medal.Id, MedalStore.NOW);
            }

            var awards = config.Awards.Values.Where(a => SoldierStore.Read(history, MedalStore.AWARD + a.Id) == OLD).ToList();
            foreach (var award in awards)
            {
                TakeBack(MedalStore.GOT + award.Id + ".");
                points.AddRange(award.Stats.Select(s => (MedalStore.GOT + award.Id + ".", s.Key, s.Value)));
                history.Set(MedalStore.AWARD + award.Id, MedalStore.NOW);
            }

            var picks = history.value.Where(p => p.Key.StartsWith(MedalStore.PICK, StringComparison.Ordinal) && (int)Math.Round(p.Value) == OLD).Select(p => p.Key).ToList();
            foreach (var pick in picks) history.value.Remove(pick);

            if (points.Count + notes.Count + medals.Count + awards.Count + picks.Count == 0) return false;
            SoldierStore.AddPoints(soldier, history, points);
            Overhaul.Log.Warn($"[xo] medals: {soldier.Get<NameComponent>()?.value} brought up to date: {string.Join(", ", points.GroupBy(p => p.Stat).Select(g => SoldierStore.Points(g.Sum(p => p.Points), g.Key)))}{(picks.Count > 0 ? $" {picks.Count} abilities to choose again" : "")}");
            return picks.Count > 0;
        }
    }
}
